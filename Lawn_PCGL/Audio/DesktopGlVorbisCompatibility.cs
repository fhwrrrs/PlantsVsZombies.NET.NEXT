using System;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using Microsoft.Xna.Framework.Media;
using Mono.Cecil.Cil;
using MonoMod.Cil;
using MonoMod.RuntimeDetour;
using NVorbis;

namespace Sexy
{
    /// <summary>Bounds the DesktopGL music stream's final read with NVorbis 0.10.4.</summary>
    internal static class DesktopGlVorbisCompatibility
    {
        // Keep the hook for the lifetime of the game; removing it while the audio
        // thread is inside FillBuffer would be unsafe. DirectX doesn't build this file.
        private static ILHook readHook;
        private static bool attempted;
        private static readonly ConditionalWeakTable<VorbisReader, StreamLength> knownLengths = new();

        internal static bool Install()
        {
            if (attempted)
                return readHook != null;
            attempted = true;
            try
            {
                var streamer = typeof(Song).Assembly.GetType("Microsoft.Xna.Framework.Audio.OggStreamer", true);
                var fillBuffer = streamer.GetMethod("FillBuffer", BindingFlags.Instance | BindingFlags.Public);
                if (fillBuffer == null)
                    throw new MissingMethodException(streamer.FullName, "FillBuffer");
                readHook = new ILHook(fillBuffer, ReplaceRead);
                return true;
            }
            catch (Exception ex) when (ex is not OutOfMemoryException and not AccessViolationException)
            {
                Console.Error.WriteLine("DesktopGL music end-of-stream protection could not be enabled: " + ex.Message);
                return false;
            }
        }

        private static void ReplaceRead(ILContext il)
        {
            var calls = il.Instrs.Where(i => i.MatchCallOrCallvirt<VorbisReader>(nameof(VorbisReader.ReadSamples))).ToList();
            // Tied to the pinned DesktopGL routine: fail visibly rather than placing
            // a guard on an unknown overload or multiple calls after a dependency update.
            if (calls.Count != 1 || calls[0].Operand is not Mono.Cecil.MethodReference read
                || read.Parameters.Count != 3
                || read.Parameters[0].ParameterType.FullName != "System.Single[]"
                || read.Parameters[1].ParameterType.FullName != "System.Int32"
                || read.Parameters[2].ParameterType.FullName != "System.Int32"
                || read.ReturnType.FullName != "System.Int32")
                throw new InvalidOperationException("MonoGame's Vorbis streaming call does not match the pinned implementation.");
            var cursor = new ILCursor(il);
            cursor.Goto(calls[0], MoveType.Before);
            cursor.Remove();
            cursor.Emit(OpCodes.Call, typeof(DesktopGlVorbisCompatibility).GetMethod(nameof(ReadRemaining),
                BindingFlags.Static | BindingFlags.NonPublic)!);
        }

        private static int ReadRemaining(VorbisReader reader, float[] buffer, int offset, int count)
        {
            if (count <= 0)
                return reader.ReadSamples(buffer, offset, count);

            var length = knownLengths.GetValue(reader, _ => new StreamLength());
            int stream = reader.StreamIndex;
            if (length.Index != stream)
            {
                // A seek keeps the length. Switching logical streams invalidates it.
                try { length.Frames = reader.TotalSamples; }
                catch (NotSupportedException) { length.Frames = -1; }
                length.Index = stream;
            }

            int channels = reader.Channels;
            long position = reader.SamplePosition;
            int available = BoundReadCount(count, channels, length.Frames, position);
            // Over-reading NVorbis's final packet can spin under MonoGame's prepare
            // mutex. StopMusic then waits for that mutex while the decoder uses a core.
            return available == 0 ? 0 : reader.ReadSamples(buffer, offset, available);
        }

        internal static int BoundReadCount(int requested, int channels, long frames, long position)
        {
            if (requested <= 0 || channels <= 0 || frames < 0)
                return requested;
            if (position >= frames)
                return 0;
            // The frame position can be negative during preroll. Avoid overflow on
            // unusually large durations and keep the read aligned to whole frames.
            long remaining = position < 0 && frames > long.MaxValue + position ? long.MaxValue : frames - position;
            return remaining <= requested / channels ? (int)(remaining * channels) : requested;
        }

        private sealed class StreamLength
        {
            public int Index = -1;
            public long Frames = -1;
        }
    }
}
