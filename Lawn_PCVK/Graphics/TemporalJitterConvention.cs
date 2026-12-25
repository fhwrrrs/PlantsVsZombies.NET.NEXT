#if DESKTOP_VULKAN
using Microsoft.Xna.Framework;
namespace Sexy;
// Actual RTX 5070 XeSS 3.0.2 frozen-scene six-way SDK test (384 accepted frames):
// direct native reference invariant, true GPU color sampling matched (+sampleX,+sampleY),
// and physical raster displacement (-sampleX,-sampleY) gave the most accurate temporal
// reconstruction among four jitter signs. This empirical convention overrides the
// mismatched sign inference from the different official sample projection path.
internal static class TemporalJitterConvention
{
    internal const int W=800,H=480;
    internal static Matrix WorldProjection(float sampleX,float sampleY)=>ProjectionForTarget(sampleX,sampleY,W,H);
    internal static Matrix ProjectionForTarget(float sampleX,float sampleY,int targetW,int targetH,int logicalW=W){
        // World coordinates stay 800x480. Convert physical input-pixel jitter to logical coordinates.
        float x=sampleX*logicalW/targetW,y=sampleY*H/targetH;
        return Matrix.CreateOrthographicOffCenter(x,logicalW+x,H+y,y,0f,1f);
    }
    internal static Vector2 ScaleMotion(Vector2 logical,int targetW,int targetH,int logicalW=W)
        =>new(logical.X*targetW/logicalW,logical.Y*targetH/H);
    internal static Rectangle ScaleClip(Rectangle clip,int targetW,int targetH,int logicalW=W){
        var r=Rectangle.Intersect(clip,new Rectangle(0,0,logicalW,H));
        if(r.Width<=0||r.Height<=0)return Rectangle.Empty;
        // Same conservative outward scissor mapping for both color and auxiliary targets.
        int l=(int)System.Math.Floor(r.Left*(double)targetW/logicalW),t=(int)System.Math.Floor(r.Top*(double)targetH/H);
        int rr=(int)System.Math.Ceiling(r.Right*(double)targetW/logicalW),bb=(int)System.Math.Ceiling(r.Bottom*(double)targetH/H);
        return new Rectangle(l,t,rr-l,bb-t);
    }
    internal static Vector2 RasterPositionForTarget(Vector2 logical,float sampleX,float sampleY,int targetW,int targetH){
        var p=Vector4.Transform(new Vector4(logical.X,logical.Y,0,1),ProjectionForTarget(sampleX,sampleY,targetW,targetH));
        return new Vector2((p.X/p.W+1)*targetW*.5f,(-p.Y/p.W+1)*targetH*.5f);
    }
    internal static Vector2 VendorOffset(float sampleX,float sampleY)=>new(-sampleX,-sampleY);
    // AMD FSR official projection convention: +X*2/width and -Y*2/height in
    // conventional clip space means +X/right and +Y/down in raster pixels.
    // Both vendor paths now match the physical raster displacement for this renderer.
    internal static Vector2 FsrOffset(float sampleX,float sampleY)=>new(-sampleX,-sampleY);
    // CPU exact equivalent of current positive Vulkan viewport + MGFX -fvk-invert-y vertex translation.
    internal static Vector2 RasterPosition(Vector2 logical,float sampleX,float sampleY){
        var p=Vector4.Transform(new Vector4(logical.X,logical.Y,0,1),WorldProjection(sampleX,sampleY));
        return new Vector2((p.X/p.W+1)*W*.5f,(-p.Y/p.W+1)*H*.5f);
    }
}
#endif
