package com.entreno.reps;

import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.view.View;
import android.provider.Settings;

/** Draws the original launcher icon with a single glass/energy pass. */
final class LaunchGlass extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Drawable icon;
    private final int background;
    private final boolean motion;
    private long start = SystemClock.uptimeMillis();
    private float matchedX = -1, matchedY = -1, matchedSize = 0;

    LaunchGlass(Context context) {
        super(context);
        icon = context.getDrawable(R.mipmap.ic_launcher);
        background = context.getColor(R.color.fondo);
        motion = Settings.Global.getFloat(context.getContentResolver(), Settings.Global.ANIMATOR_DURATION_SCALE, 1f) != 0f;
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    void matchSystemIcon(View source) {
        if (source == null || source.getWidth() == 0) return;
        int[] a = new int[2], b = new int[2];
        source.getLocationOnScreen(a); getLocationOnScreen(b);
        matchedX = a[0] - b[0] + source.getWidth()/2f;
        matchedY = a[1] - b[1] + source.getHeight()/2f;
        // Android's splash icon view includes transparent adaptive-icon padding.
        matchedSize = Math.min(source.getWidth(), source.getHeight()) * .80f;
        start = SystemClock.uptimeMillis();
        invalidate();
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        canvas.drawColor(background);
        float density = getResources().getDisplayMetrics().density;
        float x = matchedX >= 0 ? matchedX : getWidth()/2f;
        float y = matchedY >= 0 ? matchedY : getHeight()/2f;
        float size = matchedSize > 0 ? matchedSize : 144*density;
        float t = motion ? Math.min(1f,(SystemClock.uptimeMillis()-start)/1200f) : 1f;
        float energy = (float)Math.sin(Math.PI*t);
        if (energy > .001f) {
            paint.setShader(new RadialGradient(x,y,size*1.35f,new int[]{0x66FF654F,0x00FF654F},null,Shader.TileMode.CLAMP));
            paint.setAlpha((int)(255*energy)); canvas.drawCircle(x,y,size*1.35f,paint);
            paint.setShader(null); paint.setAlpha(255);
            float w = size*(.5f+t*.85f);
            paint.setStyle(Paint.Style.STROKE); paint.setStrokeWidth(density);
            paint.setColor(Color.argb((int)(90*energy),255,137,118));
            canvas.drawRoundRect(x-w,y-w,x+w,y+w,w*.48f,w*.48f,paint);
            paint.setStyle(Paint.Style.FILL);
        }
        float half = size*.5f*(1f+.025f*energy);
        RectF rect = new RectF(x-half,y-half,x+half,y+half);
        // Clip both the original artwork and the glass reflection to the same silhouette.
        canvas.save();
        Path silhouette = new Path();
        silhouette.addRoundRect(rect, half*.48f, half*.48f, Path.Direction.CW);
        canvas.clipPath(silhouette);
        if (icon != null) {
            icon.setBounds(Math.round(rect.left),Math.round(rect.top),Math.round(rect.right),Math.round(rect.bottom));
            icon.draw(canvas);
        }
        if (energy > .001f) {

            float p = rect.left-size*.65f+t*size*2.3f;
            paint.setShader(new LinearGradient(p-size*.25f,y-size*.3f,p+size*.25f,y+size*.3f,new int[]{0x00FFFFFF,0x66FFFFFF,0x00FFFFFF},null,Shader.TileMode.CLAMP));
            paint.setAlpha((int)(255*energy)); canvas.drawRect(rect,paint);
            paint.setShader(null); paint.setAlpha(255);
        }
        canvas.restore();
        if (t < 1f) postInvalidateOnAnimation();
    }
}
