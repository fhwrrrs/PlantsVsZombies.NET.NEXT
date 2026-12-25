#if DESKTOP_VULKAN
using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Lawn;
namespace Sexy;

// A loaded background may be the GPU-converted RenderTarget2D. Do not
// permanently reject it from a pre-draw GetData or from atlas padding
// outside the real sampled UV region. Instead prove its actual point-sampled
// RGBA alpha after a real backdrop capture, with a separate GPU target.
internal sealed class WideBackdropOpacity:IDisposable
{
    private readonly GraphicsDevice device;
    private Texture2D source;
    private SpriteBatch batch;
    private RenderTarget2D pending;
    private bool[] opaqueColumns;
    private int rowStart,rowCount,attempts,witnessed;
    internal const int MaxAttempts=3;
    internal WideBackdropOpacity(GraphicsDevice device)=>this.device=device;
    internal bool PendingOrRetry=>source!=null&&attempts<MaxAttempts;
    internal static bool SupportedSampler(SamplerState sampler,Texture2D texture)
        =>sampler!=null&&texture!=null&&texture.LevelCount==1&&
        sampler.AddressU==TextureAddressMode.Clamp&&sampler.AddressV==TextureAddressMode.Clamp&&
        (sampler.Filter==TextureFilter.Linear||sampler.Filter==TextureFilter.Point);
    // Inclusive +/- one real texel around the full witnessed UV range,
    // including its +1 guard texel. Clamp to the actual texture boundary,
    // NOT an atlas sub-rectangle (linear filtering can touch a neighbor).
    internal static Rectangle SampleRows(int textureW,int textureH,int top){
        if(textureW<=0||textureH<=0||top<0||(long)top+WideBackdropMath.H>textureH)return Rectangle.Empty;
        int from=Math.Max(0,top-1),to=Math.Min(textureH,top+WideBackdropMath.H+1);
        return new Rectangle(0,from,textureW,to-from);
    }
    internal static bool[] BuildColumns(Color[] exact,int width,int rows){
        if(exact==null||width<=0||rows<=0||exact.LongLength!=(long)width*rows)return null;
        var opaque=new bool[width];Array.Fill(opaque,true);
        for(int y=0;y<rows;y++)for(int x=0;x<width;x++)
            if(exact[y*width+x].A!=255)opaque[x]=false;
        return opaque;
    }
    internal static int Limit(bool[] opaque,int sourceX,int maxLogical){
        if(opaque==null||sourceX<0||sourceX>=opaque.Length||maxLogical<=WideBackdropMath.BaseW)return WideBackdropMath.BaseW;
        int limit=Math.Min(maxLogical,WideBackdropMath.MaxW);
        // WideBackdropMath.TryExtend uses (sourceX+width+1) at the right
        // guard vertex. Conservative linear sampling includes that texel.
        limit=Math.Min(limit,opaque.Length-sourceX-1);
        if(limit<=WideBackdropMath.BaseW)return WideBackdropMath.BaseW;
        int first=Math.Max(0,sourceX-1),last=Math.Min(opaque.Length-1,sourceX+limit+1);
        for(int x=first;x<=last;x++)
            if(!opaque[x]){
                // Largest width with guard+neighbor preceding this
                // translucent texel. If within the base footprint, no wide.
                if(x<=sourceX+WideBackdropMath.BaseW+1)return WideBackdropMath.BaseW;
                return Math.Min(limit,x-sourceX-2);
            }
        return limit;
    }
    internal static bool ShouldSubmit(int completedAttempts,int witnessedCaptures,bool hasPending,int provenWidth,int desiredWidth)
        =>!hasPending&&completedAttempts<MaxAttempts&&provenWidth<desiredWidth&&
            witnessedCaptures>=(completedAttempts==0?1:completedAttempts==1?8:32);
    internal void Select(Texture2D texture,int top){
        if(texture==null||texture.IsDisposed||texture.Width>4096||texture.Height>2048||
            texture.Format!=SurfaceFormat.Color||texture.LevelCount!=1){
            Clear();return;
        }
        var rows=SampleRows(texture.Width,texture.Height,top);
        if(rows.IsEmpty){Clear();return;}
        if(ReferenceEquals(source,texture)&&rowStart==rows.Y&&rowCount==rows.Height)return;
        Clear();source=texture;rowStart=rows.Y;rowCount=rows.Height;
        Console.WriteLine($"PVZ_WIDE_OPACITY_PENDING texture={source.Width}x{source.Height} rows={rowStart}+{rowCount} after_actual_draw=true");
    }
    internal int ProvenWidth(int sourceX,int desired){
        if(source==null||source.IsDisposed)return WideBackdropMath.BaseW;
        // Poll only on the next Draw entry. The probe was sampled and
        // submitted with the preceding actual original board frame.
        if(pending!=null){
            try{
                var rgba=new Color[pending.Width*pending.Height];
                pending.GetData(rgba);
                opaqueColumns=BuildColumns(rgba,pending.Width,pending.Height);
                int limit=Limit(opaqueColumns,sourceX,desired),opaque=0;
                if(opaqueColumns!=null)foreach(bool b in opaqueColumns)if(b)opaque++;
                Console.WriteLine($"PVZ_WIDE_OPACITY_WITNESS actual_point_copy=true texture={source.Width}x{source.Height} rows={rowStart}+{rowCount} opaque_columns={opaque}/{source.Width} source_x={sourceX} desired={desired} proven={limit} attempt={attempts}");
            }catch(Exception ex){
                // If a cached positive proof exists, a transient readback
                // exception does not revoke it. Never invent new opacity.
                Console.WriteLine("PVZ_WIDE_OPACITY_UNAVAILABLE attempt="+attempts+" "+ex.GetType().Name);
            }finally{pending.Dispose();pending=null;}
        }
        return Limit(opaqueColumns,sourceX,desired);
    }
    internal void Observe(IReadOnlyList<TemporalGeometry.Sample> samples,int sourceX,int desired){
        if(source==null||source.IsDisposed||desired<=WideBackdropMath.BaseW||attempts>=MaxAttempts)return;
        int matches=0;
        foreach(var sample in samples){
            var t=sample.Current;
            if(t.Key.Scope.Kind!=RenderObjectType.Backdrop||!ReferenceEquals(t.Image,source))continue;
            if(t.Paint!=TemporalGeometry.PaintClass.Scene||!ReferenceEquals(t.Blend,BlendState.AlphaBlend)||
                !SupportedSampler(t.Sampler,source))return;
            matches++;
        }
        // Actual two original or continuous backdrop triangles, not a
        // filename-only guess or a texture inferred from a game mode.
        if(matches!=2)return;
        witnessed++;
        int proven=Limit(opaqueColumns,sourceX,desired);
        if(!ShouldSubmit(attempts,witnessed,pending!=null,proven,desired))return;
        attempts++;
        var targets=device.GetRenderTargets();var viewport=device.Viewport;var scissor=device.ScissorRectangle;
        var blend=device.BlendState;var sampler=device.SamplerStates[0];var raster=device.RasterizerState;
        var depth=device.DepthStencilState;var texture=device.Textures[0];
        try{
            pending=new RenderTarget2D(device,source.Width,rowCount,false,SurfaceFormat.Color,DepthFormat.None,0,RenderTargetUsage.PreserveContents);
            device.SetRenderTarget(pending);device.Viewport=new Viewport(0,0,pending.Width,pending.Height);device.ScissorRectangle=pending.Bounds;
            device.Clear(Color.Transparent);batch??=new SpriteBatch(device);
            // Opaque is a COPY, not alpha forcing. The actual sampled
            // texture's RGBA goes to the equally sized render target.
            batch.Begin(SpriteSortMode.Immediate,BlendState.Opaque,SamplerState.PointClamp,DepthStencilState.None,RasterizerState.CullNone);
            batch.Draw(source,pending.Bounds,new Rectangle(0,rowStart,source.Width,rowCount),Color.White);
            batch.End();
            Console.WriteLine($"PVZ_WIDE_OPACITY_SAMPLE actual_backdrop=true attempt={attempts} witnessed_draws={witnessed}");
        }catch(Exception ex){
            pending?.Dispose();pending=null;
            Console.WriteLine("PVZ_WIDE_OPACITY_SAMPLE_FAILED attempt="+attempts+" "+ex.GetType().Name);
        }finally{
            if(targets.Length==0)device.SetRenderTarget(null);else device.SetRenderTargets(targets);
            device.Viewport=viewport;device.ScissorRectangle=scissor;device.BlendState=blend;device.SamplerStates[0]=sampler;
            device.RasterizerState=raster;device.DepthStencilState=depth;device.Textures[0]=texture;
        }
    }
    internal void CancelPending(){
        // Surface/device reset may discard this pending target. It never
        // revokes a prior positive snapshot of the same immutable texture.
        if(pending!=null){pending.Dispose();pending=null;attempts=Math.Max(0,attempts-1);}
    }
    private void Clear(){
        pending?.Dispose();pending=null;source=null;opaqueColumns=null;rowStart=rowCount=attempts=witnessed=0;
    }
    public void Dispose(){Clear();batch?.Dispose();batch=null;}
}
#endif
