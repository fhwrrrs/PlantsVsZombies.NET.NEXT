#if PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT
using System;
using System.IO;
using System.Globalization;

namespace Lawn.MachineControl;

internal sealed partial class GameBridge
{
    // One actual native loss receipt per explicitly authorized private test
    // profile. It cannot be synthesized by stdio or by an ordinary worker.
    private bool privateLossRestoreAllowed,privateLossRestoreConsumed;
    private record NativeLossRemoval(Board Board,long BoardSession,int Profile,GameMode Mode,
        int Tick,string NormalPath,string BeforeHash);
    private record NativeLossReceipt(long BoardSession,int Profile,GameMode Mode,int Tick,string NormalPath,string BeforeHash);
    private NativeLossRemoval lossBeforeClear;
    private NativeLossReceipt lossRemoval;
    private object privateLossRestoreResult;

    internal static bool EnablePrivateLossRestoreForFixture()
    {
        var b=Instance;
        if(b==null||!b.privateAvzCompatibility||b.nativeRing==null||b.privateLossRestoreAllowed||
           b.nativeRingProfile.HasValue)return false;
        b.privateLossRestoreAllowed=true;return true;
    }

    private bool PrivateLossIdentity(LawnApp app,Board board) =>
        privateAvzCompatibility&&privateLossRestoreAllowed&&!privateLossRestoreConsumed&&
        nativeRing!=null&&nativeRingProfile.HasValue&&app!=null&&app.mPlayerInfo!=null&&
        nativeRingProfile==(int)app.mPlayerInfo.mId&&app.mGameMode==nativeRingMode&&
        board!=null&&ReferenceEquals(app.mBoard,board)&&app.mGameScene==GameScenes.ZombiesWon&&
        app.mBoardResult==BoardResult.Lost&&app.IsSurvivalMode()&&!app.UsesLastStandRules()&&
        privateScopedMods==0&&!PrivateFrozen&&!privateTimingPoisoned;

    // The actual normal path must still belong to the original fresh private
    // root. Missing is distinct from unreadable or an existing symlink.
    private bool PrivateVerifiedMissingNormal(BoardSaveStore store,int profile,string path)
    {
        string normal=Path.GetFullPath(store.PathFor(BoardSaveSource.Normal));
        string rel=Path.GetRelativePath(privateProfileRoot,normal);
        return normal==path&&!Path.IsPathRooted(rel)&&rel!=".."&&
            !rel.StartsWith(".."+Path.DirectorySeparatorChar,StringComparison.Ordinal)&&
            Path.GetFileName(normal)==$"game{profile}_{(int)nativeRingMode}.dat"&&
            store.Probe(BoardSaveSource.Normal)==BoardSaveReadStatus.Missing&&
            new FileInfo(normal).LinkTarget==null&&RingPathIsRegular(Path.GetDirectoryName(normal))&&
            !PrivateSavePathReadOnly(normal);
    }

    // Invoked solely by the existing native KillBoard completion-save cleanup
    // branch. Both callbacks observe the normal native operation; neither deletes.
    internal static void PreparePrivateNativeLossRemoval(LawnApp app,Board board)
    {
        var b=Instance;
        if(b==null||b.lossRemoval!=null||!b.PrivateLossIdentity(app,board))return;
        b.lossBeforeClear=null;
        try
        {
            int profile=(int)app.mPlayerInfo.mId;
            var store=app.CurrentBoardSaveStore();
            string hash=NativeRingHash(b.ReadNativeRingNormal(store,profile));
            b.lossBeforeClear=new(board,b.boardSession,profile,app.mGameMode,board.mMainCounter,
                Path.GetFullPath(store.PathFor(BoardSaveSource.Normal)),hash);
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        {Console.WriteLine("PVZ_PRIVATE_LOSS_REMOVAL_DISABLED_BEFORE "+ex.GetType().Name);}
    }

    internal static void ObservePrivateNativeLossRemoval(LawnApp app,Board board)
    {
        var b=Instance;
        if(b==null||b.lossBeforeClear is not { } before)return;
        b.lossBeforeClear=null;
        try
        {
            if(!b.PrivateLossIdentity(app,board)||!ReferenceEquals(before.Board,board)||
               before.BoardSession!=b.boardSession||before.Profile!=(int)app.mPlayerInfo.mId||
               before.Mode!=app.mGameMode||!b.PrivateVerifiedMissingNormal(app.CurrentBoardSaveStore(),before.Profile,before.NormalPath))
                throw new InvalidDataException("native-loss-removal-not-proven");
            b.lossRemoval=new(before.BoardSession,before.Profile,before.Mode,before.Tick,before.NormalPath,before.BeforeHash);
            b.privateNaturalRingCapture=false;b.naturalRingBoard=null;
            Console.WriteLine($"PVZ_PRIVATE_LOSS_REMOVAL ticket=1 mode={(int)before.Mode} profile={before.Profile} session={before.BoardSession} tick={before.Tick} before={before.BeforeHash} after=missing");
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        {Console.WriteLine("PVZ_PRIVATE_LOSS_REMOVAL_DISABLED_AFTER "+ex.GetType().Name);}
    }

    private object PrivateLossSaveRingRequest(LawnApp app,string command)
    {
        if(!privateAvzCompatibility||!privateLossRestoreAllowed||nativeRing==null)
            return Protocol.Error("private-loss-save-ring-disabled");
        if(command=="avz-debug-loss-save-ring")
            return new {ok=true,profile="private-native-loss-save-v1",mode=(int)nativeRingMode,
                receipt=lossRemoval==null?null:new {ticket=1,profile=lossRemoval.Profile,mode=(int)lossRemoval.Mode,
                    session=lossRemoval.BoardSession,tick=lossRemoval.Tick,before=lossRemoval.BeforeHash,after="missing",
                    consumed=privateLossRestoreConsumed},outcome=privateLossRestoreResult};
        string[] words=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(words.Length!=5||words[1]!="restore"||words[2]!="1"||
           !int.TryParse(words[3],NumberStyles.None,CultureInfo.InvariantCulture,out int slot)||
           slot<0||slot>=RingSlotCount||!NativeRingDigest(words[4]))
            return Protocol.Error("invalid-private-loss-save-ring-command");
        var receipt=lossRemoval;
        if(receipt==null||privateLossRestoreConsumed)
            return Protocol.Error("private-loss-removal-receipt-unavailable");
        if(app.mBoard!=null||app.mGameScene!=GameScenes.Menu||app.GetDialogCount()!=0||
           app.mGameSelector?.ControlMainReady!=true||app.mPlayerInfo==null||
           receipt.Profile!=(int)app.mPlayerInfo.mId||receipt.Mode!=nativeRingMode||
           privateScopedMods!=0||PrivateFrozen||privateTimingPoisoned||PrivateNoSaveHasPending())
            return Protocol.Error("private-loss-save-ring-requires-bound-idle-menu");
        var entry=nativeRing[slot];
        if(entry==null)return Protocol.Error("private-loss-history-slot-missing");
        if(entry.Profile!=receipt.Profile||entry.Mode!=receipt.Mode||entry.Hash!=words[4]||
           NativeRingHash(entry.Bytes)!=entry.Hash)
            return Protocol.Error("private-loss-history-hash-mismatch");
        try
        {
            var store=app.PrivateNativeRingStore(receipt.Mode);
            // Preserve ordinary missing-save rejection; this one receipt only
            // proves a genuine existing normal file was removed by native loss.
            if(!PrivateVerifiedMissingNormal(store,receipt.Profile,receipt.NormalPath))
                return Protocol.Error("private-loss-normal-not-proven-missing");
            privateLossRestoreConsumed=true;
            store.Write(BoardSaveSource.Normal,entry.Bytes);
            string after=NativeRingHash(ReadNativeRingNormal(store,receipt.Profile));
            if(after!=entry.Hash)throw new InvalidDataException("private-loss-write-readback");
            return privateLossRestoreResult=new {ok=true,result="restored-after-native-loss",ticket=1,slot,
                before="missing",after,size=entry.Bytes.Length,mode=(int)receipt.Mode,profile=receipt.Profile};
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        {
            if(privateLossRestoreConsumed)
                return privateLossRestoreResult=new {ok=false,error="private-loss-write-outcome-uncertain",ticket=1,consumed=true};
            return Protocol.Error("private-loss-normal-unavailable");
        }
    }
}
#endif
