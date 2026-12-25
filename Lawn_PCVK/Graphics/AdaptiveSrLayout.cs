#if DESKTOP_VULKAN
using System;
using Microsoft.Xna.Framework;
namespace Sexy;

// Integer rational sizes: real 2x raster input, no anisotropic scale, no output larger than actual surface.
// Wide view is optional and selected only after verifying original texture coverage in the current scene.
internal readonly record struct AdaptiveSrLayout(int LogicalWidth,int InputWidth,int InputHeight,int OutputWidth,int OutputHeight,Rectangle Destination)
{
    internal const int LogicalHeight=480,BaseWidth=800,MaxWidth=853;
    private static int Gcd(int a,int b){while(b!=0){int r=a%b;a=b;b=r;}return a;}
    internal static AdaptiveSrLayout Select(int surfaceWidth,int surfaceHeight,int maxLogicalWidth)
    {
        if(surfaceWidth<640||surfaceHeight<384)return default;
        maxLogicalWidth=Math.Clamp(maxLogicalWidth,BaseWidth,MaxWidth);
        AdaptiveSrLayout best=default;long area=0;
        for(int lw=BaseWidth;lw<=maxLogicalWidth;lw++){
            int g=Gcd(lw,LogicalHeight),rx=lw/g,ry=LogicalHeight/g;
            int n=Math.Min(Math.Min(surfaceWidth/(2*rx),surfaceHeight/(2*ry)),Math.Min(3840/(2*rx),2160/(2*ry)));
            if(n<=0)continue;
            int iw=rx*n,ih=ry*n,ow=2*iw,oh=2*ih;
            if(ow<640||oh<384)continue;
            long candidate=(long)ow*oh;
            // Prefer maximum available surface coverage. Prefer wider logical view on exact area tie.
            if(candidate<area)continue;
            best=new(lw,iw,ih,ow,oh,new Rectangle((surfaceWidth-ow)/2,(surfaceHeight-oh)/2,ow,oh));area=candidate;
        }
        return best;
    }
    internal static Vector2 ClientToFramebuffer(float x,float y,int clientW,int clientH,int framebufferW,int framebufferH)
        =>clientW>0&&clientH>0&&framebufferW>0&&framebufferH>0
            ?new Vector2(x*framebufferW/clientW,y*framebufferH/clientH):new Vector2(x,y);
    internal bool IsValid=>InputWidth>0&&InputHeight>0;
    internal ScreenScales InputMapping(int w,int h){
        return new ScreenScales {mWidth=w,mHeight=h,mTransX=Destination.X,mTransY=Destination.Y,mScaleFactor=Destination.Height/(float)LogicalHeight};
    }
}
#endif
