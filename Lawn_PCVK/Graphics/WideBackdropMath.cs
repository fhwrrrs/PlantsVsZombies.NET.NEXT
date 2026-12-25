#if DESKTOP_VULKAN
using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
namespace Sexy;

// Exact extension of a witnessed original, axis-aligned, unscaled opaque backdrop.
// Only an actual contiguous right-hand source footprint is permitted. No stretching,
// guessed UVs, repeated pixels, new scenery, or change to the original 800x480 draw.
internal static class WideBackdropMath
{
    internal const int BaseW=800,H=480,MaxW=853;
    internal static bool CanCover(Rectangle imageRegion,int textureW,int textureH,int sourceX,int top,int viewWidth)
    {
        return viewWidth>=BaseW&&viewWidth<=MaxW&&textureW>0&&textureH>0&&
            imageRegion.Width>0&&imageRegion.Height>0&&imageRegion.X>=0&&imageRegion.Y>=0&&
            (long)imageRegion.X+imageRegion.Width<=textureW&&(long)imageRegion.Y+imageRegion.Height<=textureH&&
            sourceX>=imageRegion.X&&top>=imageRegion.Y&&
            (long)sourceX+viewWidth+(viewWidth>BaseW?1:0)<=(long)imageRegion.X+imageRegion.Width&&
            (long)top+H<=(long)imageRegion.Y+imageRegion.Height;
    }
    // PrimitiveBatch.AddVertex explicitly subtracts 0.5f from X and Y
    // after applying game offsets/transforms. TemporalGeometry.Quad captures
    // those submitted vertices, not the integer destination rectangle.
    // UVs are still calculated from the unshifted integer source rectangle.
    private static bool Corner(VertexPositionColorTexture v,int x,int y,int sourceX,int top,int tw,int th,string corner,out string reason)
    {
        reason=null;
        if(v.Color!=Color.White){reason=corner+"_tint";return false;}
        if(!float.IsFinite(v.Position.X)||!float.IsFinite(v.Position.Y)||!float.IsFinite(v.Position.Z)||
            MathF.Abs(v.Position.X-(x-.5f))>.01f||MathF.Abs(v.Position.Y-(y-.5f))>.01f||MathF.Abs(v.Position.Z)>.01f){
            reason=FormattableString.Invariant($"{corner}_position actual={v.Position.X:R},{v.Position.Y:R},{v.Position.Z:R} expected={x-.5f:R},{y-.5f:R},0");
            return false;
        }
        float u=v.TextureCoordinate.X*tw,vv=v.TextureCoordinate.Y*th;
        if(!float.IsFinite(u)||!float.IsFinite(vv)||MathF.Abs(u-(sourceX+x))>.01f||MathF.Abs(vv-(top+y))>.01f){
            reason=FormattableString.Invariant($"{corner}_uv actual={u:R},{vv:R} expected={sourceX+x},{top+y}");
            return false;
        }
        return true;
    }
    // Witness the exact two real PrimitiveBatch triangles TL,TR,BL and TR,BR,BL.
    // Extend one UV plane through the decorative area; keep the same TL/BL.
    // A guard source pixel guarantees the outer viewport stays covered when
    // fractional scale and jitter move the original half-pixel edge left.
    // This is a real adjacent texel, not a stretched or repeated edge.
    internal static bool TryExtend(VertexPositionColorTexture tl,VertexPositionColorTexture tr,VertexPositionColorTexture bl,
        VertexPositionColorTexture tr2,VertexPositionColorTexture br,VertexPositionColorTexture bl2,
        Rectangle imageRegion,int tw,int th,int sourceX,int top,int width,
        out VertexPositionColorTexture wideTr,out VertexPositionColorTexture wideBr,out Rectangle strip,out string reason)
    {
        wideTr=wideBr=default;strip=Rectangle.Empty;reason=null;
        if(width<=BaseW||!CanCover(imageRegion,tw,th,sourceX,top,width)){
            reason=$"source_coverage region={imageRegion} texture={tw}x{th} source={sourceX},{top} view={width}";
            return false;
        }
        if(!Corner(tl,0,0,sourceX,top,tw,th,"TL",out reason)||!Corner(tr,BaseW,0,sourceX,top,tw,th,"TR",out reason)||
            !Corner(bl,0,H,sourceX,top,tw,th,"BL",out reason)||!Corner(tr2,BaseW,0,sourceX,top,tw,th,"TR2",out reason)||
            !Corner(br,BaseW,H,sourceX,top,tw,th,"BR",out reason)||!Corner(bl2,0,H,sourceX,top,tw,th,"BL2",out reason))return false;
        wideTr=tr;wideBr=br;
        wideTr.Position.X=wideBr.Position.X=width+.5f;
        wideTr.TextureCoordinate.X=wideBr.TextureCoordinate.X=(sourceX+width+1)/(float)tw;
        strip=new Rectangle(sourceX+BaseW,top,width-BaseW,H);
        return true;
    }
}
#endif
