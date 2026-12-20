using System;
using System.Collections.Concurrent;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Lawn;

namespace Sexy;

// Only in our isolated Android Vulkan launch target. Never block the render
// thread for a loader task; the loader waits before it publishes an Image.
internal static class AndroidVulkanBridge
{
    private static readonly ConcurrentQueue<(Func<Texture2D> draw, TaskCompletionSource<Texture2D> done)> pending=new();
    private static CancellationTokenSource lifetime;
    private static int drawThread;
    internal static Func<int,int,Rectangle> viewport;
    internal static AndroidSceneViewport Scene;
    internal static void BindScene(GraphicsDevice device) => Scene.Bind(device);
    internal static string NativeSdlPath;
    internal static Action<string> Reporter;
    private static long presentedTicks, lastConversionPresentation;
    internal static long PresentedTicks => Interlocked.Read(ref presentedTicks);
    internal static long LastConversionPresentation => Interlocked.Read(ref lastConversionPresentation);

    internal static void Start(Action<string> reporter) {
        drawThread=Environment.CurrentManagedThreadId;Reporter=reporter;
        lifetime=new CancellationTokenSource();
        Interlocked.Exchange(ref presentedTicks,0);
        Interlocked.Exchange(ref lastConversionPresentation,-1);
        Scene=default;
    }
    internal static void AfterPresent() => Interlocked.Increment(ref presentedTicks);
    internal static void Shutdown(){
        lifetime?.Cancel();
        while(pending.TryDequeue(out var job))job.done.TrySetCanceled();
    }
    internal static void DrainReadyGraphics(){
        if(Environment.CurrentManagedThreadId!=drawThread)throw new InvalidOperationException("Vulkan draw thread");
        // A strict budget keeps the title/loading screen responsive.
        for(int i=0;i<4&&pending.TryDequeue(out var job);i++)
            try{lifetime.Token.ThrowIfCancellationRequested();job.done.TrySetResult(job.draw());}
            catch(Exception ex){job.done.TrySetException(ex);}
    }
    internal static Texture2D PrepareAlpha(Texture2D source,GraphicsDevice graphics,SpriteBatch batch){
        if(Environment.CurrentManagedThreadId==drawThread)return Convert(source,graphics,batch);
        var task=new TaskCompletionSource<Texture2D>(TaskCreationOptions.RunContinuationsAsynchronously);
        pending.Enqueue((()=>Convert(source,graphics,batch),task));
        return task.Task.WaitAsync(lifetime.Token).GetAwaiter().GetResult();
    }
    private static Texture2D Convert(Texture2D source,GraphicsDevice graphics,SpriteBatch batch){
        var originalTarget=graphics.GetRenderTargets();
        var originalViewport=graphics.Viewport;
        var originalScissor=graphics.ScissorRectangle;
        RenderTarget2D output=null;
        bool finished=false;
        try{
            output=new RenderTarget2D(graphics,source.Width,source.Height,false,SurfaceFormat.Color,
                DepthFormat.None,0,RenderTargetUsage.DiscardContents);
            graphics.SetRenderTarget(output);
            graphics.Clear(Color.Black);
            void Pass(BlendState blend){
                batch.Begin(SpriteSortMode.Immediate,blend,SamplerState.PointClamp);
                batch.Draw(source,source.Bounds,Color.White);
                batch.End();
            }
            Pass(BlendStates.blendColorLoadState);
            Pass(BlendStates.imageLoadBlendAlpha);
            finished=true;
        }
        finally{
            graphics.SetRenderTargets(originalTarget);
            graphics.Viewport=originalViewport;
            graphics.ScissorRectangle=originalScissor;
            if(!finished)output?.Dispose();
        }
        // Returned object is the final resident GPU image, never copied back to CPU.
        // Do not alias it to the source; no child Image wrappers existed before this point.
        source.Dispose();
        Interlocked.Exchange(ref lastConversionPresentation,PresentedTicks);
        return output;
    }
}
