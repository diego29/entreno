package com.entreno.reps;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;

import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

import java.util.Map;

/** Avisos de tu entrenador (Firebase Cloud Messaging directo a la app de Android, sin Chrome). */
public class PushService extends FirebaseMessagingService {
    static final String CHANNEL = "avisos";

    static void ensureChannel(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        if (nm == null || nm.getNotificationChannel(CHANNEL) != null) return;
        NotificationChannel ch = new NotificationChannel(CHANNEL, "Avisos de tu entrenador", NotificationManager.IMPORTANCE_HIGH);
        ch.setDescription("Notas de tu entrenador y cuando inicia tu entreno");
        ch.enableVibration(true);
        nm.createNotificationChannel(ch);
    }

    static void saveToken(Context c, String t) {
        if (t != null) c.getSharedPreferences("push", MODE_PRIVATE).edit().putString("token", t).putString("error", "").apply();
    }

    static void saveError(Context c, String e) {
        c.getSharedPreferences("push", MODE_PRIVATE).edit().putString("error", e == null ? "" : e.substring(0, Math.min(120, e.length()))).apply();
    }

    static String error(Context c) {
        String e = c.getSharedPreferences("push", MODE_PRIVATE).getString("error", "");
        return e.isEmpty() ? "sin token todavía" : e;
    }

    static String token(Context c) {
        return c.getSharedPreferences("push", MODE_PRIVATE).getString("token", "");
    }

    @Override
    public void onNewToken(String t) { saveToken(this, t); }

    @Override
    public void onMessageReceived(RemoteMessage m) {
        Map<String, String> d = m.getData();
        String title = d.get("title"), body = d.get("body"), url = d.get("url"), tag = d.get("tag");
        RemoteMessage.Notification n = m.getNotification();
        if (n != null) {
            if (title == null) title = n.getTitle();
            if (body == null) body = n.getBody();
        }
        if (title == null && body == null) return;
        show(this, title, body, url, tag);
    }

    static void show(Context c, String title, String body, String url, String tag) {
        ensureChannel(c);
        String site = MainActivity.SITE + "/";
        String target = url == null || url.isEmpty() ? site + "cliente/" : url.startsWith("http") ? url : site + url.replaceFirst("^/+", "");
        Intent i = new Intent(c, MainActivity.class);
        i.setAction(Intent.ACTION_VIEW);
        i.setData(Uri.parse(target));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        int id = tag != null ? tag.hashCode() : (int) (System.currentTimeMillis() & 0x7fffffff);
        PendingIntent pi = PendingIntent.getActivity(c, id, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        NotificationCompat.Builder b = new NotificationCompat.Builder(c, CHANNEL)
                .setSmallIcon(R.drawable.ic_stat_reps)
                .setColor(0xFFD63A2B)
                .setContentTitle(title == null ? "Reps" : title)
                .setContentText(body == null ? "" : body)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(body == null ? "" : body))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setCategory(NotificationCompat.CATEGORY_MESSAGE)
                .setDefaults(NotificationCompat.DEFAULT_ALL)
                .setAutoCancel(true)
                .setContentIntent(pi);
        try { NotificationManagerCompat.from(c).notify(id, b.build()); } catch (SecurityException ignored) { }
    }
}
