#if DESKTOP_VULKAN
using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
namespace Sexy;
// The original renderer is a 2D painter, not a physical 3D camera. This explicitly defines
// an equivalent stationary virtual perspective camera for FSR depth input: the actual stable
// render layer determines projected depth, and each actual screen-space sprite point determines
// its corresponding eye-space position. No fabricated physical distance or guessed motion.
internal static class TemporalVirtualCamera
{
    internal const float Near=1f,Far=100f,ViewSpaceToMeters=1f;
    internal static readonly float FovY=2f*MathF.Atan(.5f); // focal distance 480 logical pixels
    private const int W=800,H=480;
    // Normalized depth is monotonic with original painter layer, independent of object count.
    // Equal layers remain equal depth; less-equal test preserves later paint order for ties.
    internal static float ProjectedDepth(int painterZ)=>1f-Math.Clamp(painterZ/1000000f,.001f,.999f);
    internal static Vector3 ScreenToVirtual(Vector2 screen,float depth){
        float z=Near*Far/(Far-depth*(Far-Near));float factor=z*MathF.Tan(FovY*.5f)/(H*.5f);
        return new Vector3((screen.X-W*.5f)*factor,(H*.5f-screen.Y)*factor,-z);
    }
    internal static Vector3 VirtualToScreen(Vector3 eye){
        float z=-eye.Z,factor=(H*.5f)/(z*MathF.Tan(FovY*.5f));
        return new Vector3(W*.5f+eye.X*factor,H*.5f-eye.Y*factor,Far/(Far-Near)-Near*Far/((Far-Near)*z));
    }
    // FSR3.1 lacks the XeSS responsive-pixel mask input for unknown geometry, so do not feed zero guesses.
    // Reject any visible unknown/reactive scene contribution; HUD is independent and composed separately.
    internal static bool CanGenerate(IReadOnlyList<TemporalGeometry.Sample> geometry,out string reason,int logicalW=W){
        int known=0;reason=null;
        foreach(var s in geometry){var t=s.Current;if(t.Paint==TemporalGeometry.PaintClass.Hud)continue;
            var bounds=TemporalColorRenderer.Bounds(t,logicalW);if(bounds.Width<=0||bounds.Height<=0)continue;
            if(!s.GeometryKnown){reason="FG missing exact visible scene motion: "+(s.Reason??t.Paint.ToString());return false;}
            known++;
        }
        if(known==0){reason="FG no known visible scene geometry";return false;}return true;
    }
}
#endif
