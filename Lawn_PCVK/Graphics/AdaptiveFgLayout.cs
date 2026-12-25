#if DESKTOP_VULKAN
using Microsoft.Xna.Framework;
namespace Sexy;

// FG inputs are the *actually acquired* presentable surface, a full-size
// HUD-less color/UI, and matching board-local render-sized depth/velocity.
// Integer checks prevent stale resized targets, fractional stretching and
// off-screen rectangles; SDK-specific minima are checked at native prepare.
internal static class AdaptiveFgLayout
{
    internal static bool Valid(int surfaceW,int surfaceH,int actualW,int actualH,
        int logicalWidth,int inputW,int inputH,int outputW,int outputH,Rectangle dest)
    {
        if(surfaceW!=actualW||surfaceH!=actualH||surfaceW<=0||surfaceH<=0||inputW<=0||inputH<=0
          ||outputW<=0||outputH<=0||logicalWidth<800||logicalWidth>853)return false;
        return (long)inputW*2==outputW&&(long)inputH*2==outputH
          &&(long)outputW*480==(long)outputH*logicalWidth
          &&outputW<=surfaceW&&outputH<=surfaceH
          &&dest.Width==outputW&&dest.Height==outputH
          &&dest.X==(surfaceW-outputW)/2&&dest.Y==(surfaceH-outputH)/2;
    }
    internal static bool TargetMatches(int w,int h,int expectedW,int expectedH)
        =>w==expectedW&&h==expectedH&&w>0&&h>0;
}
#endif
