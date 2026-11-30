package com.entreno.reps;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.provider.Settings;
import androidx.core.app.NotificationManagerCompat;
import com.google.firebase.messaging.FirebaseMessaging;
import android.view.WindowManager;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Reps para Android: abre la app del cliente y le da avisos nativos (fin del descanso) y pantalla encendida. */
public class MainActivity extends Activity {
    static final String SITE = "https://entreno.d13g0manuel.workers.dev";
    static final String HOST = "entreno.d13g0manuel.workers.dev";
    static volatile boolean foreground = false;
    private WebView web;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        RestReceiver.ensureChannel(this);
        takeAuth(getIntent());
        web = new WebView(this);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setUserAgentString(s.getUserAgentString() + " RepsApp/" + BuildConfig.VERSION_NAME);
        CookieManager.getInstance().setAcceptCookie(true);
        web.addJavascriptInterface(new Bridge(), "RepsNative");
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if ("https".equals(u.getScheme()) && HOST.equals(u.getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
                return true;
            }
        });
        if (state != null) web.restoreState(state);
        else startWithToken();
        // Primera vez: pide notificaciones (Android 13+) y luego que no se retrasen por ahorro de batería. Solo una vez; después avisa la página.
        if (!getSharedPreferences("reps", MODE_PRIVATE).getBoolean("setup", false)) {
            getSharedPreferences("reps", MODE_PRIVATE).edit().putBoolean("setup", true).apply();
            if (needsNotifPermission()) requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
            else askBattery();
        }
    }

    private boolean needsNotifPermission() {
        return Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED;
    }

    private boolean batteryOptimized() {
        if (Build.VERSION.SDK_INT < 23) return false;
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        return pm != null && !pm.isIgnoringBatteryOptimizations(getPackageName());
    }

    private void askBattery() {
        if (!batteryOptimized()) return;
        try {
            startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName())));
        } catch (Exception e) {
            try { startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)); } catch (Exception ignored) { }
        }
    }

    private void openNotifSettings() {
        try {
            Intent i = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName());
            startActivity(i);
        } catch (Exception e) {
            try { startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()))); } catch (Exception ignored) { }
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
        if (code == 1 && !needsNotifPermission()) askBattery();
        if (web != null) web.evaluateJavascript("try{render()}catch(e){}", null);
    }

    private boolean loaded = false;

    /** Avisos nativos (Firebase directo a la app): consigue el token y se lo pasa a la página en ?fcm=... (espera máximo 4 s la primera vez). */
    private void startWithToken() {
        final boolean have = !PushService.token(this).isEmpty();
        if (have) loadStart();
        try {
            FirebaseMessaging.getInstance().getToken()
                .addOnSuccessListener(t -> { PushService.saveToken(this, t); if (!have) loadStart(); })
                .addOnFailureListener(e -> { PushService.saveError(this, String.valueOf(e.getMessage())); if (!have) loadStart(); });
        } catch (Exception e) { PushService.saveError(this, String.valueOf(e.getMessage())); if (!have) loadStart(); }
        if (!have) new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(this::loadStart, 4000);
    }

    private void loadStart() {
        if (loaded || isFinishing()) return;
        loaded = true;
        web.loadUrl(withNative(startUrl(getIntent())));
    }

    private String withNative(String url) {
        Uri.Builder b = Uri.parse(url).buildUpon().appendQueryParameter("apk", "reps-" + BuildConfig.VERSION_NAME);
        String tok = PushService.token(this);
        if (!tok.isEmpty()) b.appendQueryParameter("fcm", tok);
        else b.appendQueryParameter("fcmerr", PushService.error(this));
        return b.build().toString();
    }

    private String startUrl(Intent i) {
        Uri d = i != null ? i.getData() : null;
        if (d != null && "https".equals(d.getScheme()) && HOST.equals(d.getHost())) return d.toString();
        return SITE + "/cliente/";
    }

    /** Token de Google que manda la página /entrar/ (abierta en Chrome) al regresar: repsauth://login con el extra "t". */
    private volatile String pendingLogin = "";

    private boolean takeAuth(Intent i) {
        Uri d = i != null ? i.getData() : null;
        if (d == null || !"repsauth".equals(d.getScheme())) return false;
        String t = i.getStringExtra("t");
        if (t != null && !t.isEmpty()) pendingLogin = t;
        return true;
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        if (takeAuth(i)) {
            if (loaded) web.evaluateJavascript("window.__repsLoginPending&&window.__repsLoginPending()", null);
            else loadStart();
            return;
        }
        Uri d = i.getData();
        // Solo recarga si es un link personal (con ?id=...); un aviso que abre /cliente/ deja la app donde estaba
        if (d != null && "https".equals(d.getScheme()) && HOST.equals(d.getHost()) && d.getQuery() != null && d.getQuery().contains("id=")) web.loadUrl(withNative(d.toString()));
        else if (!loaded) loadStart();
    }

    @Override
    protected void onResume() { super.onResume(); foreground = true; web.onResume(); }

    @Override
    protected void onPause() { foreground = false; web.onPause(); CookieManager.getInstance().flush(); super.onPause(); }

    @Override
    protected void onSaveInstanceState(Bundle out) { super.onSaveInstanceState(out); web.saveState(out); }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    /** Lo que la página puede pedirle a Android (window.RepsNative). */
    class Bridge {
        @JavascriptInterface
        public void scheduleRest(double atMs, String title, String body) {
            RestReceiver.schedule(MainActivity.this, (long) atMs, title, body);
        }

        @JavascriptInterface
        public void cancelRest() { RestReceiver.cancel(MainActivity.this); }

        /** Abre Chrome (fuera de la app) para entrar con Google: Google no permite iniciar sesión dentro de un WebView. */
        @JavascriptInterface
        public void openLogin(String url) {
            Uri u = Uri.parse(url);
            if (!"https".equals(u.getScheme()) || !HOST.equals(u.getHost())) return;
            runOnUiThread(() -> {
                Intent v = new Intent(Intent.ACTION_VIEW, u);
                v.addCategory(Intent.CATEGORY_BROWSABLE);
                try { v.setPackage("com.android.chrome"); startActivity(v); }
                catch (Exception e) { try { v.setPackage(null); startActivity(v); } catch (Exception ignored) { } }
            });
        }

        /** La página recoge (una sola vez) el token que llegó de Chrome. */
        @JavascriptInterface
        public String takeLogin() { String t = pendingLogin; pendingLogin = ""; return t; }

        @JavascriptInterface
        public void keepScreenOn(final boolean on) {
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }

        @JavascriptInterface
        public String version() { return BuildConfig.VERSION_NAME; }

        @JavascriptInterface
        public String token() { return PushService.token(MainActivity.this); }

        @JavascriptInterface
        public String tokenError() { return PushService.error(MainActivity.this); }

        /** Aviso de prueba, mostrado por Android en este momento. */
        @JavascriptInterface
        public void testNotif(String title, String body) { PushService.show(MainActivity.this, title, body, null, "prueba-local"); }

        /** "ok", "off" (sin permiso o con el canal apagado) o "battery" (el ahorro de batería puede retrasarlo). */
        @JavascriptInterface
        public String notifStatus() {
            if (needsNotifPermission() || !NotificationManagerCompat.from(MainActivity.this).areNotificationsEnabled() || !RestReceiver.channelOn(MainActivity.this)) return "off";
            if (batteryOptimized()) return "battery";
            return "ok";
        }

        /** Arregla lo que falte, con el menor número de pasos posible. */
        @JavascriptInterface
        public void fixNotifs() {
            runOnUiThread(() -> {
                if (needsNotifPermission() && shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS)) requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
                else if (needsNotifPermission() || !NotificationManagerCompat.from(MainActivity.this).areNotificationsEnabled() || !RestReceiver.channelOn(MainActivity.this)) openNotifSettings();
                else askBattery();
            });
        }
    }
}
