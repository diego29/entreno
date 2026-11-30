package com.entreno.reps;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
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
        else web.loadUrl(startUrl(getIntent()));
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
        }
    }

    private String startUrl(Intent i) {
        Uri d = i != null ? i.getData() : null;
        if (d != null && "https".equals(d.getScheme()) && HOST.equals(d.getHost())) return d.toString();
        return SITE + "/cliente/";
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        Uri d = i.getData();
        if (d != null && "https".equals(d.getScheme()) && HOST.equals(d.getHost())) web.loadUrl(d.toString());
    }

    @Override
    protected void onResume() { super.onResume(); foreground = true; web.onResume(); RestReceiver.dismiss(this); }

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

        @JavascriptInterface
        public void keepScreenOn(final boolean on) {
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }

        @JavascriptInterface
        public String version() { return BuildConfig.VERSION_NAME; }
    }
}
