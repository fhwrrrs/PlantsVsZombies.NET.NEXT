#if PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT
using System;
using System.Globalization;
using Sexy;

namespace Lawn.MachineControl;

internal sealed partial class GameBridge
{
    // Immutable terminal evidence from one still-existing isolated Board. This
    // does not hold the Board alive, authorize reentry or change save protection.
    private sealed record TerminalRead(long boardSession,long epoch,int tick,string mode,int round,int wave,int sun,int flagsCompleted,string reason,string scene);
    private TerminalRead privateTerminalRead;
    private void ClearPrivateTerminalRead()=>privateTerminalRead=null;
    private void CapturePrivateTerminalRead(LawnApp app,Board board,bool active,int tick)
    {
        if(privateTerminalRead!=null&&privateTerminalRead.boardSession!=boardSession)ClearPrivateTerminalRead();
        if(privateTerminalRead!=null||active||!privateModsEverActive||!syncArmed||!PrivateScopedFlag(board,1)||
           board==null||board.mChallenge==null||!app.IsSurvivalMode()||app.UsesLastStandRules())return;
        string reason=app.mGameScene==GameScenes.ZombiesWon&&app.mBoardResult==BoardResult.Lost?"lost":
            (board.mNextSurvivalStageCounter>0||board.mLevelComplete)?"survival-transition":null;
        if(reason==null)return;
        int flags=board.GetSurvivalFlagsCompleted();
        if(board.mSunMoney<0||flags<0||board.mChallenge.mSurvivalStage<0||board.mCurrentWave<0||board.mCurrentWave>20)return;
        privateTerminalRead=new(boardSession,protocol.Epoch,tick,app.mGameMode.ToString(),board.mChallenge.mSurvivalStage,board.mCurrentWave,board.mSunMoney,flags,reason,app.mGameScene.ToString());
    }
    private object PrivateTerminalReadRequest(LawnApp app,string command,bool active,int tick)
    {
        if(!privateAvzCompatibility||!privateScenarioAllowed)return Protocol.Error("private-terminal-disabled");
        var r=privateTerminalRead;
        var board=app.mBoard;
        if(r==null||board==null||board.mChallenge==null||active||boardSession!=r.boardSession||protocol.Epoch!=r.epoch||
           app.mGameMode.ToString()!=r.mode||!app.IsSurvivalMode())return Protocol.Error("private-terminal-unavailable");
        bool sameTerminal=r.reason=="lost"?app.mGameScene==GameScenes.ZombiesWon&&app.mBoardResult==BoardResult.Lost:
            board.mNextSurvivalStageCounter>0||board.mLevelComplete||
            app.mGameScene==GameScenes.LevelIntro&&ReferenceEquals(app.mSeedChooserScreen?.mBoard,board)&&board.mChallenge.mSurvivalStage==r.round+1;
        if(!sameTerminal)return Protocol.Error("private-terminal-unavailable");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=4||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long session)||session!=r.boardSession||
           !long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long epoch)||epoch!=r.epoch||
           !int.TryParse(f[3],NumberStyles.None,CultureInfo.InvariantCulture,out int observed)||observed<r.tick||observed>tick)
            return Protocol.Error("private-terminal-stale");
        return new {ok=true,profile="private-avz-terminal-v1",r.boardSession,r.epoch,r.tick,r.mode,r.round,r.wave,r.sun,r.flagsCompleted,r.reason,r.scene};
    }
}
#endif
