#if DESKTOP_VULKAN
using System;
using System.IO;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace Sexy;

// Private actual triangle replay, not a fallback for unknown/omitted scene draw paths.
// Caller must prove the color scene is HUD-less and every visible world draw was captured.
// Uses a relative painter-order depth proxy: the original 2D renderer has no scene Z.
internal sealed class TemporalAuxiliaryRenderer:IDisposable
{
    [StructLayout(LayoutKind.Sequential,Pack=4)]
    internal struct Vertex:IVertexType
    {
        internal Vector3 P;
        internal Vector2 UV,Motion;
        internal float Reactive;
        internal Color Tint;
        public static readonly VertexDeclaration Declaration=new(
            new VertexElement(0,VertexElementFormat.Vector3,VertexElementUsage.Position,0),
            new VertexElement(12,VertexElementFormat.Vector2,VertexElementUsage.TextureCoordinate,0),
            new VertexElement(20,VertexElementFormat.Vector2,VertexElementUsage.TextureCoordinate,1),
            new VertexElement(28,VertexElementFormat.Single,VertexElementUsage.TextureCoordinate,2),
            new VertexElement(32,VertexElementFormat.Color,VertexElementUsage.Color,0));
        VertexDeclaration IVertexType.VertexDeclaration=>Declaration;
    }
    private readonly GraphicsDevice device;
    private readonly int W,H,logicalW;
    private Effect motion,maskShader,fsrMaskShader;
    private readonly Vertex[] vertices=new Vertex[3*256];
    private readonly RasterizerState raster=new(){CullMode=CullMode.None,ScissorTestEnable=true};
    internal RenderTarget2D Velocity {get;private set;}
    internal RenderTarget2D Mask {get;private set;}
    internal RenderTarget2D FsrPaintMask {get;private set;}
    internal Texture2D FsrMask {get;private set;}
    internal TemporalAuxiliaryRenderer(GraphicsDevice device,int width=800,int height=480,int logicalWidth=800) {
        this.device=device;W=width;H=height;logicalW=logicalWidth;
        device.DeviceResetting+=Reset;device.DeviceReset+=Reset;
    }
    private void Prepare() {
        if(Velocity!=null)return;
        string dir=Path.Combine(AppContext.BaseDirectory,"Graphics");
        motion=new Effect(device,File.ReadAllBytes(Path.Combine(dir,"VelocityDepth.mgfxo")));
        maskShader=new Effect(device,File.ReadAllBytes(Path.Combine(dir,"ResponsiveMask.mgfxo")));
        Velocity=new RenderTarget2D(device,W,H,false,SurfaceFormat.HalfVector2,DepthFormat.Depth16,0,RenderTargetUsage.PreserveContents);
        Mask=new RenderTarget2D(device,W,H,false,SurfaceFormat.Single,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
    }
    private void PrepareFsrMask(){
        if(FsrMask!=null)return;
        fsrMaskShader=new Effect(device,File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory,"Graphics","FsrReactiveMask.mgfxo")));
        // MonoGame's render-target selector unconditionally maps Alpha8 to RGBA Color.
        // Render coverage to a supported RGBA8 attachment, then the native bridge
        // transfers the actual quantified red channel into an ordinary true R8 texture.
        FsrPaintMask=new RenderTarget2D(device,W,H,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
        FsrMask=new Texture2D(device,W,H,false,SurfaceFormat.Alpha8);
    }
    private void Reset(object sender,EventArgs e) {
        motion?.Dispose();motion=null;maskShader?.Dispose();maskShader=null;
        Velocity?.Dispose();Velocity=null;Mask?.Dispose();Mask=null;
        FsrPaintMask?.Dispose();FsrPaintMask=null;FsrMask?.Dispose();FsrMask=null;fsrMaskShader?.Dispose();fsrMaskShader=null;
    }
    public void Dispose(){device.DeviceResetting-=Reset;device.DeviceReset-=Reset;Reset(device,EventArgs.Empty);raster.Dispose();}
    private static Vertex Copy(VertexPositionColorTexture v,Vector2 mv,float depth,float reactive)
        =>new(){P=new Vector3(v.Position.X,v.Position.Y,-depth),UV=v.TextureCoordinate,
            Motion=mv,Reactive=reactive,Tint=v.Color};
    // Returns false on unclassified draw paths. Caller cannot claim valid temporal inputs in this case.
    internal bool TryRender(IReadOnlyList<TemporalGeometry.Sample> source,int unclassifiedPaths,float jx,float jy,bool stableDepth=false,bool clearMask=false,bool fsrReactive=false,bool stableDepthOnly=false)
    {
        if(source==null||source.Count==0||unclassifiedPaths!=0)return false;
        if(!float.IsFinite(jx)||!float.IsFinite(jy)||Math.Abs(jx)>.5f||Math.Abs(jy)>.5f)return false;
        Prepare();if(fsrReactive)PrepareFsrMask();
        var oldTargets=device.GetRenderTargets();var oldViewport=device.Viewport;var oldScissor=device.ScissorRectangle;
        var oldDepth=device.DepthStencilState;var oldBlend=device.BlendState;var oldRaster=device.RasterizerState;
        var oldTexture=device.Textures[0];var oldSampler=device.SamplerStates[0];
        try {
            device.SetRenderTarget(Velocity);
            device.Clear(ClearOptions.Target|ClearOptions.DepthBuffer,Color.Transparent,1f,0);
            Pass(source,motion,true,jx,jy,stableDepth,null,stableDepthOnly);
            if(fsrReactive){
                device.SetRenderTarget(FsrPaintMask);device.Clear(Color.Transparent);
                // AMD masks are at actual jittered rendering coordinates unlike XeSS RPM.
                Pass(source,fsrMaskShader,false,jx,jy,true,BlendState.AlphaBlend);
            }else{
                device.SetRenderTarget(Mask);device.Clear(Color.Transparent);
                if(!clearMask) Pass(source,maskShader,false,0,0,false);
            }
        } finally {
            if(oldTargets.Length==0)device.SetRenderTarget(null);else device.SetRenderTargets(oldTargets);
            device.Viewport=oldViewport;device.ScissorRectangle=oldScissor;
            device.DepthStencilState=oldDepth;device.BlendState=oldBlend;device.RasterizerState=oldRaster;
            device.Textures[0]=oldTexture;device.SamplerStates[0]=oldSampler;
        }
        return true;
    }
    private void Pass(IReadOnlyList<TemporalGeometry.Sample> source,Effect effect,bool depth,float jx,float jy,bool stableDepth,BlendState maskBlend=null,bool stableDepthOnly=false)
    {
        device.RasterizerState=raster;device.BlendState=maskBlend??BlendState.Opaque;
        device.DepthStencilState=depth?DepthStencilState.Default:DepthStencilState.None;
        effect.Parameters["Projection"].SetValue(TemporalJitterConvention.ProjectionForTarget(jx,jy,W,H,logicalW));
        Texture2D lastTexture=null;SamplerState lastSampler=null;Rectangle lastClip=Rectangle.Empty;int count=0;
        void Flush() {
            if(count==0)return;
            device.ScissorRectangle=lastClip;
            effect.Parameters["SceneTexture"].SetValue(lastTexture);
            device.SamplerStates[0]=lastSampler??SamplerState.LinearClamp;
            effect.CurrentTechnique.Passes[0].Apply();
            device.DrawUserPrimitives(PrimitiveType.TriangleList,vertices,0,count/3);
            count=0;
        }
        for(int i=0;i<source.Count;i++){
            var sample=source[i];var t=sample.Current;
            if(t.Paint==TemporalGeometry.PaintClass.Hud)continue; // caller must actually compose HUD independently.
            Rectangle clip=TemporalJitterConvention.ScaleClip(t.Clip,W,H,logicalW);
            if(clip.Width==0||clip.Height==0)continue;
            if(count+3>vertices.Length || !ReferenceEquals(t.Image,lastTexture) ||
                !ReferenceEquals(t.Sampler,lastSampler)||clip!=lastClip)Flush();
            lastTexture=t.Image;lastSampler=t.Sampler;lastClip=clip;
            // Nearer with later paint order. Exact physical camera depth doesn't exist in this engine.
            float depthValue=stableDepth?TemporalVirtualCamera.ProjectedDepth(t.ZOrder):1f-(i+1f)/(source.Count+1f);
            float reactive=sample.Known?0f:1f;
            vertices[count++]=Copy(t.A,TemporalJitterConvention.ScaleMotion(stableDepth&&!stableDepthOnly?sample.GeometryA:sample.A,W,H,logicalW),depthValue,reactive);
            vertices[count++]=Copy(t.B,TemporalJitterConvention.ScaleMotion(stableDepth&&!stableDepthOnly?sample.GeometryB:sample.B,W,H,logicalW),depthValue,reactive);
            vertices[count++]=Copy(t.C,TemporalJitterConvention.ScaleMotion(stableDepth&&!stableDepthOnly?sample.GeometryC:sample.C,W,H,logicalW),depthValue,reactive);
        }
        Flush();
    }
}
#endif
