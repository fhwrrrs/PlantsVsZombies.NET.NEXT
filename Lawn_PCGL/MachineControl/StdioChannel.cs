#if PVZ_MACHINE_CONTROL
using System;
using System.IO;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace Lawn.MachineControl;

// Inherited handles only: no socket, named endpoint, file path, shell or evaluator.
// A single outstanding request bounds backlog and slow output never blocks the game.
internal sealed class StdioChannel
{
    internal const string Prefix = "PVZCTL1 ";
    internal const int Limit = 256;
    private sealed record Item(string Text, TaskCompletionSource<object> Answer);
    private Item pending;
    private readonly AutoResetEvent incoming = new(false);
    public void WaitForInput() => incoming.WaitOne(8); // bounded wake even on EOF or lease expiry
    private volatile bool ended;
    public bool Ended => ended;

    public void Run(TextReader input, TextWriter output, string prefix = Prefix)
    {
        try
        {
            var buffer = new StringBuilder(Limit);
            bool bad = false;
            for (;;)
            {
                int c = input.Read();
                if (c < 0) return;
                if (c != '\n')
                {
                    if (c == '\r') continue;
                    if (c < 32 || c > 126 || buffer.Length >= Limit) bad = true;
                    else if (!bad) buffer.Append((char)c);
                    continue;
                }
                object answer;
                if (bad) answer = Protocol.Error("invalid-line");
                else
                {
                    var item = new Item(buffer.ToString(), new(TaskCreationOptions.RunContinuationsAsynchronously));
                    Interlocked.Exchange(ref pending, item);
                    incoming.Set();
                    answer = item.Answer.Task.GetAwaiter().GetResult();
                }
                // Native diagnostics may use Console.Write without a trailing
                // newline (e.g. sound-instance creation). Emit one synchronized
                // writer call beginning with a fresh line so strict parent
                // prefix parsing never loses an actual control acknowledgment.
                output.WriteLine(output.NewLine + prefix + JsonSerializer.Serialize(answer));
                output.Flush();
                buffer.Clear();
                bad = false;
            }
        }
        catch (IOException) { /* parent disconnected */ }
        finally { ended = true; incoming.Set(); }
    }

    public bool Poll(Func<string,object> request)
    {
        var item = Interlocked.Exchange(ref pending, null);
        if (item == null) return false;
        item.Answer.SetResult(request(item.Text));return true;
    }
}
#endif
