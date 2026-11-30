package com.entreno.reps;

import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.RingtoneManager;
import android.os.Build;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;

/** Programa y muestra el aviso de "se acabó el descanso" (con el cel bloqueado o la app en segundo plano). */
public class RestReceiver extends BroadcastReceiver {
    static final String CHANNEL = "descanso";
    static final int ID = 4201;
    static final long[] VIBRA = {0, 450, 200, 450, 200, 700};

    static void ensureChannel(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        if (nm == null || nm.getNotificationChannel(CHANNEL) != null) return;
        NotificationChannel ch = new NotificationChannel(CHANNEL, "Fin del descanso", NotificationManager.IMPORTANCE_HIGH);
        ch.setDescription("Te avisa cuando termina el descanso entre series");
        ch.enableVibration(true);
        ch.setVibrationPattern(VIBRA);
        ch.setSound(RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION),
                new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION_EVENT).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
        nm.createNotificationChannel(ch);
    }

    static boolean channelOn(Context c) {
        if (Build.VERSION.SDK_INT < 26) return true;
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        NotificationChannel ch = nm == null ? null : nm.getNotificationChannel(CHANNEL);
        return ch == null || ch.getImportance() != NotificationManager.IMPORTANCE_NONE;
    }

    private static PendingIntent pending(Context c, String title, String body) {
        Intent i = new Intent(c, RestReceiver.class);
        if (title != null) i.putExtra("title", title);
        if (body != null) i.putExtra("body", body);
        return PendingIntent.getBroadcast(c, ID, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    static void schedule(Context c, long at, String title, String body) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        PendingIntent p = pending(c, title, body);
        am.cancel(p);
        if (at <= System.currentTimeMillis() + 500) return;
        try {
            if (Build.VERSION.SDK_INT >= 31 && !am.canScheduleExactAlarms()) { am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p); return; }
            // Como alarma de reloj: Android y las capas de Xiaomi/Samsung/Oppo no la retrasan para ahorrar batería
            Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
            PendingIntent show = PendingIntent.getActivity(c, ID + 1, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
            am.setAlarmClock(new AlarmManager.AlarmClockInfo(at, show), p);
        } catch (SecurityException e) {
            am.set(AlarmManager.RTC_WAKEUP, at, p);
        }
    }

    static void cancel(Context c) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am != null) am.cancel(pending(c, null, null));
        dismiss(c);
    }

    static void dismiss(Context c) { NotificationManagerCompat.from(c).cancel(ID); }

    @Override
    public void onReceive(Context c, Intent i) {
        // v1.1: el aviso sale siempre (también con la app abierta); se quita solo al parar la alarma en Reps
        ensureChannel(c);
        String title = i.getStringExtra("title"), body = i.getStringExtra("body");
        Intent open = new Intent(c, MainActivity.class);
        open.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent po = PendingIntent.getActivity(c, ID, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        NotificationCompat.Builder b = new NotificationCompat.Builder(c, CHANNEL)
                .setSmallIcon(R.drawable.ic_stat_reps)
                .setColor(0xFFD63A2B)
                .setContentTitle(title == null ? "¡Se acabó el descanso!" : title)
                .setContentText(body == null ? "Toca para seguir con tu rutina" : body)
                .setPriority(NotificationCompat.PRIORITY_MAX)
                .setCategory(NotificationCompat.CATEGORY_ALARM)
                .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
                .setVibrate(VIBRA)
                .setSound(RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION))
                .setAutoCancel(true)
                .setTimeoutAfter(10 * 60 * 1000)
                .setContentIntent(po);
        try { NotificationManagerCompat.from(c).notify(ID, b.build()); } catch (SecurityException ignored) { }
    }
}
