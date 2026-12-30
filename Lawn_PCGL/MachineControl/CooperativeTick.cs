#if PVZ_MACHINE_CONTROL
using System;
using System.Diagnostics;

namespace Lawn.MachineControl;

// One continuation, one board/epoch/tick and a bounded amount of pipe work per
// callback. Only the main/game thread owns this object, not the stdio reader.
internal sealed class CooperativeTick
{
    internal enum Outcome { Wait, Commit, Cancel }
    private readonly long frequency;
    private long previousStart;
    private bool started;
    internal CooperativeTick(long frequency)
    {
        if(frequency<=0)throw new ArgumentOutOfRangeException(nameof(frequency));
        this.frequency=frequency;
    }
    // Stock native tick = 10ms. A requested 50..10000 milli rate
    // is an exact wall-clock ceiling, never a simulation multiplier.
    // Round UP at every rate, including unusual stopwatch frequencies.
    internal const int DefaultPaceMilli=1000, MinPaceMilli=50, MaxPaceMilli=10000;
    internal long Period=>PeriodFor(DefaultPaceMilli);
    internal long PeriodFor(int paceMilli)
    {
        if(paceMilli is <MinPaceMilli or >MaxPaceMilli)throw new ArgumentOutOfRangeException(nameof(paceMilli));
        return checked(frequency/paceMilli*10+(frequency%paceMilli*10+paceMilli-1)/paceMilli);
    }
    internal Outcome Assess(long now,bool valid,bool released,bool leaseAlive,bool withinBudget,int paceMilli=DefaultPaceMilli)
    {
        if(!valid)return Outcome.Cancel;
        if(!released)return leaseAlive&&withinBudget?Outcome.Wait:Outcome.Cancel;
        return !started||now-previousStart>=PeriodFor(paceMilli)?Outcome.Commit:Outcome.Wait;
    }
    internal void BeginIfNeeded(long now){if(!started)MarkActualStart(now);}
    internal void MarkActualStart(long now){previousStart=now;started=true;}
    internal void Reset(){started=false;}
}
#endif
