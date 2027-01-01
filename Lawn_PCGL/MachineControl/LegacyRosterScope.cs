#if PVZ_MACHINE_CONTROL
namespace Lawn.MachineControl;

// Single process/board, finite host budget. Observe is fed only by the native
// game loop; the worker cannot synthesize a terminal or a new identity.
internal sealed class LegacyRosterScope<T> where T:class
{
    private T board;
    private int previous=-1,count,limit;
    private bool sawFinal,natural,lost;

    internal void Observe(T current,int round,bool defeated,bool playingFinal,bool terminal)
    {
        if(count==0)return;
        if(!ReferenceEquals(current,board)||defeated)lost=true;
        if(lost||round!=previous)return;
        sawFinal|=playingFinal;
        natural|=sawFinal&&terminal;
    }
    // During a genuine re-pick, surviving combat objects can share the board's
    // entity list with the new street preview. Never treat them as preview data.
    internal bool IsNaturalRepick(T current,int round)=>!lost&&ReferenceEquals(current,board)&&
        ((count>0&&count<limit&&natural&&round==previous+1)||(count>1&&round==previous));
    internal bool Allows(T current,int round,bool bound,int budget)=>
        current!=null&&budget>=1&&budget<=20&&(bound||budget==1)&&!lost&&
        (count==0||(bound&&count<limit&&budget==limit&&natural&&
            ReferenceEquals(current,board)&&round==previous+1));
    // Called only after ConfigureExact has succeeded, never for a refusal.
    internal void Committed(T current,int round,int budget)
    {
        board=current;previous=round;count++;limit=budget;sawFinal=false;natural=false;
    }
}
#endif
