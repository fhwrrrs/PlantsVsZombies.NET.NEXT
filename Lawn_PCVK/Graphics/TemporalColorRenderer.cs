#if DESKTOP_VULKAN
using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
namespace Sexy;

// Replay one actual captured paint stream, not another invocation of game Draw.
// The original complete game image remains the fully correct fallback if there is an unknown path.
internal sealed class TemporalColorRenderer:IDisposable
{
    internal enum Selection { OriginalOrder, WorldOnly, HudOnly }
    private const int W=800,H=480;
    private readonly int logicalW;
    private readonly GraphicsDevice device;
    private readonly BasicEffect basic;
    private readonly RasterizerState raster=new(){CullMode=CullMode.None,ScissorTestEnable=true};
    private readonly VertexPositionColorTexture[] verts=new VertexPositionColorTexture[3*256];
    internal TemporalColorRenderer(GraphicsDevice device,int logicalWidth=W){
        logicalW=logicalWidth;
        this.device=device;basic=new BasicEffect(device){VertexColorEnabled=true,TextureEnabled=true,LightingEnabled=false,FogEnabled=false,World=Matrix.Identity,Projection=Matrix.Identity};
    }
    public void Dispose(){basic.Dispose();raster.Dispose();}
    // Conservative gate. Moving HUD behind subsequent opaque or transparent world cannot simply be relocated late.
    // False positives are allowed (use original full capture); false negatives are not.
    internal static Rectangle Bounds(in TemporalGeometry.Triangle t,int logicalW=W)
    {
        float l=Math.Min(t.A.Position.X,Math.Min(t.B.Position.X,t.C.Position.X));
        float r=Math.Max(t.A.Position.X,Math.Max(t.B.Position.X,t.C.Position.X));
        float top=Math.Min(t.A.Position.Y,Math.Min(t.B.Position.Y,t.C.Position.Y));
        float bottom=Math.Max(t.A.Position.Y,Math.Max(t.B.Position.Y,t.C.Position.Y));
        if(!float.IsFinite(l)||!float.IsFinite(r)||!float.IsFinite(top)||!float.IsFinite(bottom))return new Rectangle(0,0,logicalW,H);
        if(r<=l||bottom<=top)return Rectangle.Empty;
        // One source pixel margin covers the temporal jitter and scaled sampling footprint.
        int x0=(int)Math.Clamp(Math.Floor(l)-1,0,logicalW),x1=(int)Math.Clamp(Math.Ceiling(r)+1,0,logicalW);
        int y0=(int)Math.Clamp(Math.Floor(top)-1,0,H),y1=(int)Math.Clamp(Math.Ceiling(bottom)+1,0,H);
        return Rectangle.Intersect(new Rectangle(x0,y0,x1-x0,y1-y0),t.Clip);
    }
    internal static bool CanSeparate(IReadOnlyList<TemporalGeometry.Sample> samples,int unknown,out string reason,int logicalW=W)
    {
        reason=null;
        if(unknown!=0){reason="unclassified_draw_paths="+unknown;return false;}
        if(samples==null||samples.Count==0){reason="empty_stream";return false;}
        var hudBounds=new List<Rectangle>();
        int worldCount=0;
        foreach(var sample in samples){
            var t=sample.Current;
            if(t.Paint==TemporalGeometry.PaintClass.Unclassified){reason="unclassified_paint";return false;}
            if(t.Image==null||t.Image.IsDisposed){reason="invalid_texture";return false;}
            if(t.Sampler==null || t.Blend==null){reason="unknown_render_state";return false;}
            if(!ReferenceEquals(t.Blend,BlendState.AlphaBlend)){
                reason="unsupported_composition_blend";return false;
            }
            var box=Bounds(t,logicalW);if(box.Width<=0||box.Height<=0)continue;
            if(t.Paint==TemporalGeometry.PaintClass.Hud){hudBounds.Add(box);continue;}
            worldCount++;
            foreach(var h in hudBounds)if(h.Intersects(box)){reason="early_HUD_overlapped_by_later_world";return false;}
        }
        if(worldCount==0){reason="no_scene_geometry";return false;}
        return true;
    }
    private static VertexPositionColorTexture Flatten(VertexPositionColorTexture v){v.Position.Z=0;return v;}
    internal bool Replay(RenderTarget2D target,IReadOnlyList<TemporalGeometry.Sample> source,Selection selection,float jx=0,float jy=0,bool preserveTarget=false)
    {
        if(target==null||target.IsDisposed||source==null)return false;
        var oldTargets=device.GetRenderTargets();var oldViewport=device.Viewport;var oldScissor=device.ScissorRectangle;
        var oldDepth=device.DepthStencilState;var oldBlend=device.BlendState;var oldRaster=device.RasterizerState;
        var oldTexture=device.Textures[0];var oldSampler=device.SamplerStates[0];
        try {
            device.SetRenderTarget(target);device.Viewport=new Viewport(0,0,target.Width,target.Height);
            if(!preserveTarget)device.Clear(selection==Selection.HudOnly?Color.Transparent:Color.Black);
            device.RasterizerState=raster;device.DepthStencilState=DepthStencilState.None;
            basic.View=TemporalJitterConvention.ProjectionForTarget(jx,jy,target.Width,target.Height,logicalW);
            Texture2D last=null;SamplerState sampler=null;BlendState blend=null;Rectangle clip=Rectangle.Empty;int count=0;
            void Flush(){
                if(count==0)return;
                device.ScissorRectangle=clip;device.BlendState=blend;device.SamplerStates[0]=sampler;
                basic.Texture=last;basic.CurrentTechnique.Passes[0].Apply();
                device.DrawUserPrimitives(PrimitiveType.TriangleList,verts,0,count/3);count=0;
            }
            foreach(var sample in source){
                var t=sample.Current;bool hud=t.Paint==TemporalGeometry.PaintClass.Hud;
                if(selection==Selection.WorldOnly&&hud||selection==Selection.HudOnly&&!hud)continue;
                if(t.Image==null||t.Image.IsDisposed||t.Sampler==null||t.Blend==null)return false;
                Rectangle r=TemporalJitterConvention.ScaleClip(t.Clip,target.Width,target.Height,logicalW);if(r.Width==0||r.Height==0)continue;
                if(count+3>verts.Length||!ReferenceEquals(last,t.Image)||!ReferenceEquals(sampler,t.Sampler)||!ReferenceEquals(blend,t.Blend)||clip!=r)Flush();
                last=t.Image;sampler=t.Sampler;blend=t.Blend;clip=r;
                verts[count++]=Flatten(t.A);verts[count++]=Flatten(t.B);verts[count++]=Flatten(t.C);
            }
            Flush();return true;
        } finally {
            if(oldTargets.Length==0)device.SetRenderTarget(null);else device.SetRenderTargets(oldTargets);
            device.Viewport=oldViewport;device.ScissorRectangle=oldScissor;
            device.DepthStencilState=oldDepth;device.BlendState=oldBlend;device.RasterizerState=oldRaster;
            device.Textures[0]=oldTexture;device.SamplerStates[0]=oldSampler;
        }
    }
}
#endif
