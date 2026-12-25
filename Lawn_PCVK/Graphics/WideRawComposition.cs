#if DESKTOP_VULKAN
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
namespace Sexy;
// Original Draw is captured once, on an 800x480 target. Its RGB samples are
// untouched. In the verified source-over case, the alpha of its last column
// distinguishes the actual painted fragments from uncovered background.
internal static class WideRawComposition
{
    internal static bool Compose(GraphicsDevice device,SpriteBatch batch,RenderTarget2D target,
        RenderTarget2D original,TemporalColorRenderer replay,bool coverage){
        const int left=WideBackdropMath.BaseW,H=WideBackdropMath.H;
        device.SetRenderTarget(target);device.ScissorRectangle=target.Bounds;device.Clear(Color.Black);
        // Premultiplied source over black exactly reconstructs the original
        // black-cleared picture, including its alpha. All 800 columns are
        // kept in the original capture; never alter that capture itself.
        batch.Begin(SpriteSortMode.Immediate,BlendState.AlphaBlend,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone);
        batch.Draw(original,new Rectangle(0,0,left,H),Color.White);batch.End();
        if(!coverage)return false;
        if(TemporalGeometry.WideStripSamples.Count!=2||
           !replay.Replay(target,TemporalGeometry.WideStripSamples,TemporalColorRenderer.Selection.OriginalOrder,preserveTarget:true))return false;
        if(TemporalGeometry.WideEdgeComposite){
            // Only x=799 is reconsidered. The real continuous opaque
            // backdrop is now under that column, so preserve every covered
            // original fragment and fill only the uncovered alpha fraction.
            var edge=new Rectangle(left-1,0,1,H);
            batch.Begin(SpriteSortMode.Immediate,BlendState.AlphaBlend,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone);
            batch.Draw(original,edge,edge,Color.White);batch.End();
        }
        return true;
    }
}
#endif
