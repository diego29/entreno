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
    private Bitmap capturedIcon, roundedMask;
    private final Paint maskPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final int background;
    private final boolean motion;
    private long start = SystemClock.uptimeMillis();
    private long revealStart = -1;

    void beginReveal() { revealStart = SystemClock.uptimeMillis(); invalidate(); }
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
        matchedSize = Math.min(source.getWidth(), source.getHeight());
        // Preserve the actual system splash artwork and its OEM mask, rather than
        // drawing the adaptive icon again (which can introduce a square backing).
        Bitmap snapshot = Bitmap.createBitmap(source.getWidth(), source.getHeight(), Bitmap.Config.ARGB_8888);
        source.draw(new Canvas(snapshot));
        int left = snapshot.getWidth(), top = snapshot.getHeight(), right = -1, bottom = -1;
        for (int yy=0; yy<snapshot.getHeight(); yy++) for (int xx=0; xx<snapshot.getWidth(); xx++) {
            if (Color.alpha(snapshot.getPixel(xx,yy)) > 32) {
                left=Math.min(left,xx); top=Math.min(top,yy); right=Math.max(right,xx); bottom=Math.max(bottom,yy);
            }
        }
        if (right>left && bottom>top) {
            capturedIcon=Bitmap.createBitmap(snapshot,left,top,right-left+1,bottom-top+1);
            matchedX += (left+right+1-source.getWidth())*.5f;
            matchedY += (top+bottom+1-source.getHeight())*.5f;
            matchedSize=Math.max(capturedIcon.getWidth(),capturedIcon.getHeight());
        }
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
        float reveal = revealStart < 0 ? 0f : Math.min(1f,(SystemClock.uptimeMillis()-revealStart)/520f);
        float eased = 1f-(1f-reveal)*(1f-reveal);
        float half = size*.5f*(1f+.025f*energy+.13f*eased);
        RectF rect = new RectF(x-half,y-half,x+half,y+half);
        // Clip both the original artwork and the glass reflection to the same silhouette.
        int layer = canvas.saveLayer(rect, null);
        Path silhouette = new Path();
        silhouette.addRoundRect(rect, half*.48f, half*.48f, Path.Direction.CW);
        if (capturedIcon != null) {
            canvas.drawBitmap(capturedIcon,null,rect,maskPaint);
        } else if (icon != null) {
            icon.setBounds(Math.round(rect.left),Math.round(rect.top),Math.round(rect.right),Math.round(rect.bottom));
            icon.draw(canvas);
        }
        if (energy > .001f) {

            float p = rect.left-size*.65f+t*size*2.3f;
            paint.setShader(new LinearGradient(p-size*.25f,y-size*.3f,p+size*.25f,y+size*.3f,new int[]{0x00FFFFFF,0x66FFFFFF,0x00FFFFFF},null,Shader.TileMode.CLAMP));
            paint.setAlpha((int)(255*energy)); canvas.drawRect(rect,paint);
            paint.setShader(null); paint.setAlpha(255);
        }
        // Apply the mask to the entire composed layer (including the red backing).
        // DST_IN with a full-size bitmap clears all pixels outside the rounded shape.
        maskPaint.setColor(Color.WHITE);
        maskPaint.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN));
        int dim = Math.max(1, (int)Math.ceil(rect.width()));
        if (roundedMask == null || roundedMask.getWidth() != dim) {
            roundedMask = Bitmap.createBitmap(dim,dim,Bitmap.Config.ARGB_8888);
            Paint mp = new Paint(Paint.ANTI_ALIAS_FLAG);
            mp.setColor(Color.WHITE);
            new Canvas(roundedMask).drawRoundRect(0,0,dim,dim,dim*.24f,dim*.24f,mp);
        }
        canvas.drawBitmap(roundedMask,null,rect,maskPaint);
        maskPaint.setXfermode(null);
        canvas.restoreToCount(layer);
        if (t < 1f || (revealStart >= 0 && reveal < 1f)) postInvalidateOnAnimation();
    }
}
