using System;

namespace Lawn.MachineControl;

// Source-only, game-thread scope. It grants no action or data access.
// A compatibility profile may advertise a bit ONLY if every required optimization
// for that upstream intent is actually implemented and verified. An unavailable bit
// must reject before any state is changed.
internal sealed class AuthorOptimizationScope
{
    internal const int Improve = 8, Accelerate = 16, All = Improve | Accelerate;
    readonly int supported;
    object board;
    long epoch = -1;
    int stage = -1, enabled;
    bool entered;
    internal AuthorOptimizationScope(int supportedFlags)
    {
        if((supportedFlags & ~All)!=0)throw new ArgumentException("unknown optimization bit");
        supported=supportedFlags;
    }
    internal int Supported => supported;
    internal int Enabled => enabled;
    internal void Clear()
    {
        board=null;epoch=-1;stage=-1;enabled=0;entered=false;
    }
    internal bool TrySet(object currentBoard,long currentEpoch,int currentStage,int flags,
                         bool chooser,bool active,bool isolated,bool lease)
    {
        if((flags & ~All)!=0||(flags & ~supported)!=0||flags<0||!isolated||!lease||
           currentBoard==null||currentEpoch<0||currentStage<0||(!chooser&&!active))
        { Clear();return false; }
        if(flags==0){Clear();return true;}
        if(board!=null && (!ReferenceEquals(board,currentBoard)||epoch!=currentEpoch||stage!=currentStage))
        { Clear();return false; }
        board=currentBoard;epoch=currentEpoch;stage=currentStage;enabled=flags;entered=active;
        return true;
    }
    internal bool Observe(object currentBoard,long currentEpoch,int currentStage,bool chooser,bool active,bool isolated,bool lease)
    {
        if(enabled==0)return true;
        if(!isolated||!lease||!ReferenceEquals(board,currentBoard)||stage!=currentStage||(!chooser&&!active)||
           (entered&&!active))
        {Clear();return false;}
        if(epoch!=currentEpoch)
        {
            // Only the actual native chooser->first active frame can advance the epoch once.
            // A reset, later round, or rebind cannot inherit a previous request.
            if(entered||!active||chooser||currentEpoch<=epoch||currentEpoch-epoch!=1)
            {Clear();return false;}
            epoch=currentEpoch;
        }
        if(active)entered=true;
        return true;
    }
    internal bool Has(object currentBoard,long currentEpoch,int currentStage,int flag,bool isolated,bool lease)
    {
        return (flag==Improve||flag==Accelerate)&&isolated&&lease&&board!=null&&ReferenceEquals(board,currentBoard)&&
               epoch==currentEpoch&&stage==currentStage&&(enabled&flag)!=0;
    }
}
