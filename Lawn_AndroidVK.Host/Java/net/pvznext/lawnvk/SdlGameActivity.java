package net.pvznext.lawnvk;

import android.content.pm.ActivityInfo;
import android.graphics.Insets;
import android.graphics.Point;
import android.graphics.Rect;
import android.os.Build;
import android.os.Bundle;
import android.content.Context;
import android.view.SurfaceHolder;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsAnimation;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import java.util.List;
import org.libsdl.app.SDLSurface;
import org.libsdl.app.PvzWindowPolicyActivity;

public final class SdlGameActivity extends PvzWindowPolicyActivity {
    private SDLSurface gameSurface;
    private boolean resumed,ready;
    private static int lastGeneration;
    private final ImmersiveState immersive=new ImmersiveState();
    private int imeAnimations;
    private WindowInsets animatedInsets;
    private int surfaceRevision,surfaceW,surfaceH;
    private static native void publishSurface(boolean active,boolean ready,int generation,int width,int height,
                                               int left,int top,int right,int bottom);

    @Override protected void onCreate(Bundle b){
        super.onCreate(b);
        final Window window=getWindow();
        // Never set FLAG_FULLSCREEN: the platform must still dispatch IME geometry.
        window.clearFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN
            | WindowManager.LayoutParams.FLAG_FORCE_NOT_FULLSCREEN);
        final WindowManager.LayoutParams params=window.getAttributes();
        params.layoutInDisplayCutoutMode=WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        window.setAttributes(params);
        if(Build.VERSION.SDK_INT>=30)window.setDecorFitsSystemWindows(false);
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        window.getDecorView().post(this::publish);

    }
    @Override protected void onPause(){
        resumed=false;
        imeAnimations=0;animatedInsets=null;
        publish();

        super.onPause();
    }
    @Override protected void onResume(){
        super.onResume();
        resumed=true;
        immersive.request();
        if(gameSurface!=null)gameSurface.requestApplyInsets();
        publish();

    }
    @Override public void onWindowFocusChanged(boolean focused){
        super.onWindowFocusChanged(focused);
        if(focused){
            immersive.request();
            if(gameSurface!=null)gameSurface.post(this::publish);
        }
    }
    @Override protected SDLSurface createSDLSurface(Context context) {
        gameSurface = new SDLSurface(context){
            @Override public void surfaceChanged(SurfaceHolder holder,int format,int w,int h){
                super.surfaceChanged(holder,format,w,h);
                if (w!=surfaceW||h!=surfaceH||mIsSurfaceReady!=ready)
                    surfaceRevision=++lastGeneration;
                surfaceW=w; surfaceH=h;
                ready=mIsSurfaceReady;
                publish();

            }
            @Override public void surfaceDestroyed(SurfaceHolder holder){
                ready=false;surfaceRevision=++lastGeneration;publish();

                super.surfaceDestroyed(holder);
            }
        };
        gameSurface.setOnApplyWindowInsetsListener((view,insets)->{view.post(this::publish);return insets;});
        if(Build.VERSION.SDK_INT>=30)configureImeAnimation();
        gameSurface.addOnLayoutChangeListener((view,l,t,r,b,ol,ot,or,ob)->publish());
        return gameSurface;
    }

    private void configureImeAnimation(){
        gameSurface.setWindowInsetsAnimationCallback(new WindowInsetsAnimation.Callback(
                WindowInsetsAnimation.Callback.DISPATCH_MODE_CONTINUE_ON_SUBTREE){
            @Override public void onPrepare(WindowInsetsAnimation animation) {
                if((animation.getTypeMask()&WindowInsets.Type.ime())!=0){
                    if(imeAnimations++==0)animatedInsets=gameSurface.getRootWindowInsets();
                }
            }
            @Override public WindowInsets onProgress(WindowInsets insets,List<WindowInsetsAnimation> running){
                if(imeAnimations>0){animatedInsets=insets;publish();}
                return insets;
            }
            @Override public void onEnd(WindowInsetsAnimation animation){
                if((animation.getTypeMask()&WindowInsets.Type.ime())!=0){
                    imeAnimations=Math.max(0,imeAnimations-1);
                    if(imeAnimations==0)animatedInsets=null;
                    gameSurface.post(SdlGameActivity.this::publish);
                }
            }
        });
    }

    private void assertImmersive(boolean haveInsets,boolean imeVisible){
        final Window window=getWindow();
        if(Build.VERSION.SDK_INT>=30){
            final WindowInsetsController controller=window.getInsetsController();
            if(controller==null||!immersive.claim(resumed,hasWindowFocus(),isInMultiWindowMode(),
                    haveInsets,imeVisible,imeAnimations>0))return;
            controller.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            controller.hide(WindowInsets.Type.statusBars()|WindowInsets.Type.navigationBars());
        }else if(immersive.claim(resumed,hasWindowFocus(),isInMultiWindowMode(),haveInsets,imeVisible,false)){
            // API 29 supported equivalent; does not touch IME visibility or window fullscreen flags.
            window.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION);
        }
        else return;

    }

    private void publish() {
        // Android supplies screen coordinates for both WindowMetrics and the
        // view origin. Keep only the actual overlap, whether the keyboard
        // overlays the SDL SurfaceView or Android already resized it.
        if(gameSurface==null)return;
        final int w=gameSurface.getWidth(),h=gameSurface.getHeight();
        final int[] pos=new int[2];
        gameSurface.getLocationOnScreen(pos);
        final Rect usable=new Rect();
        final WindowInsets root=gameSurface.getRootWindowInsets();
        // Value sent in onApplyWindowInsets can jump to the end state before
        // an IME animation starts. During the animation use its actual progress.
        final WindowInsets in=animatedInsets!=null?animatedInsets:root;
        final boolean imeVisible;
        if(Build.VERSION.SDK_INT>=30){
            final Rect window=getWindowManager().getCurrentWindowMetrics().getBounds();
            // Real visible system/desktop caption bars are safe insets. Hidden
            // bars do not reserve space; cutout protection is always retained.
            final Insets bars=in==null?Insets.NONE:in.getInsets(WindowInsets.Type.systemBars());
            final Insets cutout=in==null?Insets.NONE:in.getInsetsIgnoringVisibility(WindowInsets.Type.displayCutout());
            final Insets keyboard=in==null?Insets.NONE:in.getInsets(WindowInsets.Type.ime());
            usable.set(window.left+SurfaceVisibleArea.safeSide(bars.left,cutout.left,keyboard.left),
                window.top+SurfaceVisibleArea.safeSide(bars.top,cutout.top,keyboard.top),
                window.right-SurfaceVisibleArea.safeSide(bars.right,cutout.right,keyboard.right),
                window.bottom-SurfaceVisibleArea.safeSide(bars.bottom,cutout.bottom,keyboard.bottom));
            imeVisible=in!=null&&(in.isVisible(WindowInsets.Type.ime())||keyboard.bottom>0||
                keyboard.top>0||keyboard.left>0||keyboard.right>0);
        }else{
            // API 29: the visible frame also reflects adjustResize. Use the
            // actual display height to recognize keyboard occlusion even when
            // Android has already reduced the view, and retain explicit cutouts.
            gameSurface.getWindowVisibleDisplayFrame(usable);
            final Point display=new Point();
            getWindowManager().getDefaultDisplay().getRealSize(display);
            final int stableBottom=in==null?0:in.getStableInsetBottom();
            imeVisible=display.y-usable.bottom-stableBottom >
                (int)(48*gameSurface.getResources().getDisplayMetrics().density);
            final android.view.DisplayCutout cutout=in==null?null:in.getDisplayCutout();
            if(cutout!=null&&!isInMultiWindowMode()){
                usable.left=Math.max(usable.left,cutout.getSafeInsetLeft());
                usable.top=Math.max(usable.top,cutout.getSafeInsetTop());
                usable.right=Math.min(usable.right,display.x-cutout.getSafeInsetRight());
                usable.bottom=Math.min(usable.bottom,display.y-cutout.getSafeInsetBottom());
            }
        }
        int[] m=SurfaceVisibleArea.overlap(pos[0],pos[1],w,h,usable.left,usable.top,usable.right,usable.bottom);
        publishSurface(resumed,ready,surfaceRevision,w,h,m[0],m[1],m[2],m[3]);
        immersive.observeIme(imeVisible,imeAnimations>0);
        assertImmersive(root!=null,imeVisible);

    }

    @Override protected String[] getLibraries() {
        return new String[]{"SDL2","mgruntime","pvzvkmanagedhost"};
    }

    @Override public void setOrientationBis(int w,int h,boolean resizable,String hint) {
        runOnUiThread(() -> {
            int req=ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE;
            if(getRequestedOrientation()!=req)setRequestedOrientation(req);

        });
    }
}
