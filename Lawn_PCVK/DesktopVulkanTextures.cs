using System;
using System.Collections.Concurrent;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace Sexy;

// A loose texture is still private to its loader here. Return the final rendered
// Texture2D before ResourceManager publishes an Image or any atlas child aliases.
internal static class DesktopVulkanTextures
{
    private sealed record Conversion(Texture2D Source, GraphicsDevice Device, TaskCompletionSource<Texture2D> Result);
    private static readonly ConcurrentQueue<Conversion> jobs = new();
    private static readonly object sync = new();
    private static bool accepting;
    private static int renderThread;
    private static SpriteBatch batch;

    internal static void Initialize()
    {
        renderThread = Environment.CurrentManagedThreadId;
        lock (sync) accepting = true;
    }

    internal static void Drain()
    {
        RequireRenderThread();
        for (int i=0; i<4 && jobs.TryDequeue(out var work); i++)
        {
            try { work.Result.SetResult(Convert(work.Source, work.Device)); }
            catch (Exception ex) { work.Result.SetException(ex); }
        }
    }

    internal static void Shutdown()
    {
        lock (sync)
        {
            accepting = false;
            while (jobs.TryDequeue(out var work))
                work.Result.TrySetCanceled();
        }
        batch?.Dispose();
        batch = null;
    }

    internal static Texture2D Prepare(Texture2D source, GraphicsDevice device)
    {
        try
        {
            if (Environment.CurrentManagedThreadId == renderThread) return Convert(source, device);
            var result = new TaskCompletionSource<Texture2D>(TaskCreationOptions.RunContinuationsAsynchronously);
            lock (sync)
            {
                if (!accepting) throw new OperationCanceledException("Vulkan texture loader is not running.");
                jobs.Enqueue(new Conversion(source, device, result));
            }
            return result.Task.GetAwaiter().GetResult();
        }
        catch
        {
            // Worker owns private source on failure; success transfers final image only.
            source.Dispose();
            throw;
        }
    }

    private static Texture2D Convert(Texture2D source, GraphicsDevice device)
    {
        RequireRenderThread();
        var targets = device.GetRenderTargets();
        var viewport = device.Viewport;
        var scissor = device.ScissorRectangle;
        var blend = device.BlendState;
        var sampler = device.SamplerStates[0];
        var rasterizer = device.RasterizerState;
        var depth = device.DepthStencilState;
        var output = new RenderTarget2D(device, source.Width, source.Height, false,
            SurfaceFormat.Color, DepthFormat.None, 0, RenderTargetUsage.DiscardContents);
        try
        {
            try
            {
                device.SetRenderTarget(output);
                device.Clear(Color.Black);
                batch ??= new SpriteBatch(device);
                DrawPass(BlendStates.blendColorLoadState);
                DrawPass(BlendStates.imageLoadBlendAlpha);
            }
            finally
            {
                device.SetRenderTargets(targets);
                device.Viewport = viewport;
                device.ScissorRectangle = scissor;
                device.BlendState = blend;
                device.SamplerStates[0] = sampler;
                device.RasterizerState = rasterizer;
                device.DepthStencilState = depth;
            }
            source.Dispose();
            return output;
        }
        catch
        {
            output.Dispose();
            throw;
        }

        void DrawPass(BlendState blend)
        {
            batch.Begin(SpriteSortMode.Immediate, blend, SamplerState.PointClamp);
            try { batch.Draw(source, source.Bounds, Color.White); }
            finally { batch.End(); }
        }
    }

    private static void RequireRenderThread()
    {
        if (Environment.CurrentManagedThreadId != renderThread)
            throw new InvalidOperationException("Vulkan texture conversion must run on the game graphics thread.");
    }
}
