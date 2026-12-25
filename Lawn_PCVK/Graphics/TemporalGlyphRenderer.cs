#if DESKTOP_VULKAN
using FontStashSharp.Interfaces;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
namespace Sexy;
// Uses the actual FontStash renderer interface. Original SpriteBatch call is still submitted once.
internal sealed class TemporalGlyphRenderer:IFontStashRenderer
{
    private SpriteBatch batch;
    private static readonly TemporalGlyphRenderer instance=new();
    public GraphicsDevice GraphicsDevice=>batch.GraphicsDevice;
    internal static TemporalGlyphRenderer For(SpriteBatch batch){instance.batch=batch;return instance;}
    public void Draw(Texture2D texture,Vector2 pos,Rectangle? source,Color tint,float rotation,Vector2 scale,float depth)
    {
        batch.Draw(texture,pos,source,tint,rotation,Vector2.Zero,scale,SpriteEffects.None,depth);
        TemporalGeometry.Glyph(GraphicsDevice,texture,pos,source,tint,rotation,scale,depth);
    }
}
#endif
