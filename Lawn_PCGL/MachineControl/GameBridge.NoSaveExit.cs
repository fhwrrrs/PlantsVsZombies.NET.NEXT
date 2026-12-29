#if PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT
using System;
using System.IO;

namespace Lawn.MachineControl;

internal sealed partial class GameBridge
{
    // Reserved only in the private fixture build, separate from ordinary
    // Dialog22 which still saves on Yes. No stdio confirmation operation.
    internal const int PrivateNoSaveExitDialogId=61;
    private bool privateNoSaveExitAllowed,privateNoSaveExitPoisoned;
    private long privateNoSaveExitSerial;
    private record PrivateNoSaveExitTicket(long Id, Board Board, LawnDialog Dialog, long BoardSession,
        int Profile, GameMode Mode,string SaveHash);
    private PrivateNoSaveExitTicket privateNoSaveExitPending;
    private object privateNoSaveExitReceipt;

    internal static bool EnablePrivateNoSaveExitForFixture()
    {
        var b=Instance;
        if(b==null||!b.privateAvzCompatibility||b.nativeRing==null||b.privateNoSaveExitAllowed||
           b.nativeRingProfile.HasValue)return false;
        b.privateNoSaveExitAllowed=true;
        return true;
    }

    private bool PrivateNoSaveHasPending() =>
        syncArmed||protocol.PrivateHasPending||waves.PrivateHasPending||ordinary.PrivateHasPending;

    private bool PrivateNoSaveBoardValid(LawnApp app,Board board) =>
        privateAvzCompatibility&&privateNoSaveExitAllowed&&!privateNoSaveExitPoisoned&&nativeRing!=null&&
        nativeRingProfile.HasValue&&app!=null&&app.mPlayerInfo!=null&&
        nativeRingProfile==(int)app.mPlayerInfo.mId&&app.mGameMode==nativeRingMode&&
        board!=null&&ReferenceEquals(app.mBoard,board)&&app.mBoardResult==BoardResult.None&&
        app.mGameScene==GameScenes.Playing&&app.IsSurvivalMode()&&!app.UsesLastStandRules()&&
        board.NeedSaveGame()&&!app.BoardSaveChoicePending&&!board.mLevelComplete&&
        board.mBoardFadeOutCounter<0&&board.mNextSurvivalStageCounter==0&&
        board.mCursorObject?.mCursorType==CursorType.Normal&&
        !app.mEasyPlantingCheat&&!app.mDebugKeysEnabled&&!app.mTodCheatKeys&&
        privateScopedMods==0&&!PrivateFrozen&&!privateTimingPoisoned&&!PrivateNoSaveHasPending();

    private object PrivateNoSaveExitRequest(LawnApp app,string command)
    {
        if(!privateAvzCompatibility||!privateNoSaveExitAllowed||nativeRing==null)
            return Protocol.Error("private-no-save-exit-disabled");
        if(privateNoSaveExitPending is { } previous&&!ReferenceEquals(app.GetDialog(PrivateNoSaveExitDialogId),previous.Dialog))
        {
            privateNoSaveExitPending=null;
            privateNoSaveExitReceipt=new {ok=false,result="dialog-dismissed-without-confirmation",ticket=previous.Id};
        }
        if(command=="avz-debug-no-save-exit")
            return new {ok=true,profile="private-confirmed-no-save-exit-v1",nativeRingMode=(int)nativeRingMode,
                humanConfirmation=true,normalSaveOnly=true,poisoned=privateNoSaveExitPoisoned,pending=privateNoSaveExitPending?.Id,receipt=privateNoSaveExitReceipt};
        if(privateNoSaveExitPoisoned)return Protocol.Error("private-no-save-exit-poisoned");
        string[] words=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(words.Length!=3||words[1]!="request"||!NativeRingDigest(words[2]))
            return Protocol.Error("invalid-private-no-save-exit-command");
        var board=app.mBoard;
        if(privateNoSaveExitPending!=null||app.GetDialogCount()!=0||
           !Active(app)||!PrivateNoSaveBoardValid(app,board))
            return Protocol.Error("private-no-save-exit-state-unavailable");
        int profile=(int)app.mPlayerInfo.mId;
        try
        {
            string actual=NativeRingHash(ReadNativeRingNormal(app.CurrentBoardSaveStore(),profile));
            if(actual!=words[2]||!System.Linq.Enumerable.Any(nativeRing,e=>
                e!=null&&e.Hash==actual&&e.Profile==profile&&e.Mode==app.mGameMode&&NativeRingHash(e.Bytes)==actual))
                return Protocol.Error("private-no-save-exit-unbound-normal-hash");
            if(privateNoSaveExitSerial==long.MaxValue)return Protocol.Error("private-no-save-exit-ticket-exhausted");
            var dlg=app.DoDialog(PrivateNoSaveExitDialogId,true,"PRIVATE QA: UNSAVED LEAVE",
                "Leave this isolated test board WITHOUT saving its current progress? The existing normal board save will remain unchanged.",
                "",1);
            dlg.mLawnYesButton.mLabel="DISCARD AND LEAVE";
            dlg.mLawnNoButton.mLabel="CANCEL";
            dlg.CalcSize(0,0,400);
            LawnApp.CenterDialog(dlg,dlg.mWidth,dlg.mHeight);
            dlg.SetButtonDelay(30);
            app.mWidgetManager.SetFocus(dlg);
            privateNoSaveExitPending=new(++privateNoSaveExitSerial,board,dlg,boardSession,profile,app.mGameMode,actual);
            privateNoSaveExitReceipt=null;
            return new {ok=true,result="human-confirmation-required",ticket=privateNoSaveExitSerial,normalSha=actual};
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        { return Protocol.Error("private-no-save-exit-save-unavailable"); }
    }

    // Game's own dialog button path. This is not a protocol command and
    // never accepts a confirmation requested for another dialog/board.
    internal static bool HandlePrivateNoSaveExitButton(LawnApp app,int button)
    {
        if(button!=2000+PrivateNoSaveExitDialogId&&button!=3000+PrivateNoSaveExitDialogId)return false;
        var b=Instance;
        if(b==null||b.privateNoSaveExitPending is not { } ticket||
           !ReferenceEquals(app.GetDialog(PrivateNoSaveExitDialogId),ticket.Dialog))return false;
        b.privateNoSaveExitPending=null; // consume once before any side effect
        bool yes=button==2000+PrivateNoSaveExitDialogId;
        if(!yes)
        {
            app.KillDialog(PrivateNoSaveExitDialogId);
            b.privateNoSaveExitReceipt=new {ok=true,result="cancelled",ticket=ticket.Id,expectedNormalSha=ticket.SaveHash};
            return true;
        }
        bool exitStarted=false;
        try
        {
            if(app.GetDialogCount()!=1||b.boardSession!=ticket.BoardSession||!ticket.Board.mPaused||
               !b.PrivateNoSaveBoardValid(app,ticket.Board)||ticket.Mode!=app.mGameMode||
               ticket.Profile!=(int)app.mPlayerInfo.mId||
               NativeRingHash(b.ReadNativeRingNormal(app.CurrentBoardSaveStore(),ticket.Profile))!=ticket.SaveHash)
            {
                app.KillDialog(PrivateNoSaveExitDialogId);
                b.privateNoSaveExitReceipt=new {ok=false,result="confirmation-stale",ticket=ticket.Id};
                return true;
            }
            var store=app.CurrentBoardSaveStore();
            app.KillDialog(PrivateNoSaveExitDialogId);
            // Native quit lifecycle without the normal Dialog22 TrySaveManually.
            // BoardResult.Quit prevents KillBoard treating this as completion/loss.
            exitStarted=true;
            app.mBoardResult=BoardResult.Quit;
            app.DoBackToMain();
            string after=NativeRingHash(b.ReadNativeRingNormal(store,ticket.Profile));
            if(app.mBoard!=null||app.mGameScene!=GameScenes.Menu||after!=ticket.SaveHash)
                throw new InvalidDataException("private-no-save-exit-uncertain");
            b.privateNaturalRingCapture=false;b.naturalRingBoard=null;
            b.privateNoSaveExitReceipt=new {ok=true,result="left-without-saving",ticket=ticket.Id,
                before=ticket.SaveHash,after,boardAbsent=true,mode=(int)ticket.Mode,profile=ticket.Profile};
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        {
            if(app.GetDialog(PrivateNoSaveExitDialogId)!=null)app.KillDialog(PrivateNoSaveExitDialogId);
            if(exitStarted)b.privateNoSaveExitPoisoned=true;
            b.privateNoSaveExitReceipt=new {ok=false,result=exitStarted?"exit-outcome-uncertain":"confirmation-stale",ticket=ticket.Id};
        }
        return true;
    }
}
#endif
