#if PVZ_MACHINE_CONTROL
using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Threading;

namespace Lawn.MachineControl;

// Diagnostic only. Bounded single game-thread recorder; no writes in a hot path.
// No packet content, input coordinates, player data or game assets are recorded.
internal static class ExactPerf
{
    private readonly record struct Span(long start,long stop,string kind,int tick);
    private static readonly string PathName=Environment.GetEnvironmentVariable("PVZ_EXACT_NATIVE_TRACE");
    private static readonly Span[] Rows;
    private static int count,saved;
    static ExactPerf()
    {
        if(!string.IsNullOrEmpty(PathName)){
            Rows=new Span[131072];
            AppDomain.CurrentDomain.ProcessExit+=(_,_)=>Flush();
        }
    }
    internal static bool Enabled=>Rows!=null;
    internal static long Start()=>Rows==null?0:Stopwatch.GetTimestamp();
    internal static void Point(string kind,long now,int tick)
    {
        if(Rows==null||count>=Rows.Length)return;
        Rows[count]=new Span(now,now,kind,tick);
        Volatile.Write(ref count,count+1);
    }
    internal static void End(string kind,long start,int tick)
    {
        if(start==0||count>=Rows.Length)return;
        Rows[count]=new Span(start,Stopwatch.GetTimestamp(),kind,tick);
        Volatile.Write(ref count,count+1);
    }
    internal static void SessionEnd()
    {
        if(Rows!=null&&Volatile.Read(ref saved)==0)
            new Thread(Flush){Name="Exact timing export",IsBackground=false}.Start();
    }
    private static void Flush()
    {
        if(Interlocked.Exchange(ref saved,1)!=0)return;
        try {
            using var output=new StreamWriter(new FileStream(PathName,FileMode.CreateNew,FileAccess.Write,FileShare.Read));
            output.WriteLine("kind,tick,start,stop,frequency");
            int n=Volatile.Read(ref count);
            for(int i=0;i<n;i++){
                var r=Rows[i];
                output.WriteLine(FormattableString.Invariant($"{r.kind},{r.tick},{r.start},{r.stop},{Stopwatch.Frequency}"));
            }
        } catch(Exception e) when(e is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
        {Console.Error.WriteLine("Exact timing evidence not saved: "+e.GetType().Name);}
    }
}
#endif
