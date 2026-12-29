#if PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT
using System;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;

namespace Lawn.MachineControl;

internal sealed partial class GameBridge
{
    // Explicit fixture-only opt-in, independent of other private compatibility features.
    // No original script can enable it and ordinary sessions have no ring.
    private const int RingSlotCount=5;
    private const int RingMaximumBytes=4*1024*1024;
    private record NativeRingEntry(byte[] Bytes,string Hash,int Profile,GameMode Mode);
    private NativeRingEntry[] nativeRing;
    private GameMode nativeRingMode;
    private int? nativeRingProfile;
    private bool privateNaturalRingCapture;
    private int naturalRingLastRound=-1, naturalRingSequence;
    private Board naturalRingBoard;
    internal static bool EnablePrivateNaturalRoundCaptureForFixture()
    {
        var b=Instance;
        if(b==null||!b.privateAvzCompatibility||b.nativeRing==null||b.privateNaturalRingCapture||b.nativeRingProfile.HasValue)return false;
        b.privateNaturalRingCapture=true;
        return true;
    }

    // Exact successful native normal-save boundary, after TryWriteBoard.
    // Never writes here: only captures the just-written native normal file.
    internal static void ObservePrivateNaturalRoundSave(Board board,BoardSaveStore store)
    {
        var b=Instance;
        if(b==null||!b.privateNaturalRingCapture||b.nativeRing==null)return;
        try
        {
            var app=board.mApp;
            int round=board.mChallenge.mSurvivalStage,flags=board.GetSurvivalFlagsCompleted();
            if(!b.privateAvzCompatibility||app==null||app.mPlayerInfo==null||
               !ReferenceEquals(app.mBoard,board)||app.mGameMode!=b.nativeRingMode||
               board.mNextSurvivalStageCounter!=1||board.mCurrentWave!=board.mNumWaves||
               b.privateScopedMods!=0||b.PrivateFrozen||b.privateTimingPoisoned||
               (b.naturalRingBoard!=null&&!ReferenceEquals(b.naturalRingBoard,board))||
               (b.naturalRingSequence>0&&round!=b.naturalRingLastRound+1))
                throw new InvalidDataException("natural-round-identity");
            int profile=(int)app.mPlayerInfo.mId;
            if(b.nativeRingProfile.HasValue&&b.nativeRingProfile!=profile)throw new InvalidDataException("profile-identity");
            byte[] bytes=b.ReadNativeRingNormal(store,profile);
            string hash=NativeRingHash(bytes);
            int slot=b.naturalRingSequence%RingSlotCount;
            b.nativeRing[slot]=new(bytes,hash,profile,b.nativeRingMode);
            b.nativeRingProfile=profile;b.naturalRingBoard=board;
            b.naturalRingSequence++;b.naturalRingLastRound=round;
            Console.WriteLine($"PVZ_PRIVATE_NATURAL_SAVE sequence={b.naturalRingSequence} slot={slot} round={round} flags={flags} wave={board.mCurrentWave} waves={board.mNumWaves} tick={board.mMainCounter} countdown={board.mNextSurvivalStageCounter} bytes={bytes.Length} sha={hash}");
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        {
            b.nativeRing=null;b.privateNaturalRingCapture=false;
            Console.WriteLine("PVZ_PRIVATE_NATURAL_SAVE_REJECTED "+ex.GetType().Name+" "+ex.Message);
        }
    }

    private byte[] ReadNativeRingNormal(BoardSaveStore store,int profile)
    {
        string normal=Path.GetFullPath(store.PathFor(BoardSaveSource.Normal));
        string rel=Path.GetRelativePath(privateProfileRoot,normal);
        if(Path.IsPathRooted(rel)||rel==".."||rel.StartsWith(".."+Path.DirectorySeparatorChar,StringComparison.Ordinal)||
           Path.GetFileName(normal)!=$"game{profile}_{(int)nativeRingMode}.dat"||
           store.Probe(BoardSaveSource.Normal)!=BoardSaveReadStatus.Present||!RingPathIsRegular(normal)||
           PrivateSavePathReadOnly(normal))
            throw new InvalidDataException("private-native-round-save-path");
        if(new FileInfo(normal).Length>RingMaximumBytes)throw new InvalidDataException("private-native-round-save-capacity");
        var bytes=store.Read(BoardSaveSource.Normal);
        if(bytes.Length>RingMaximumBytes)throw new InvalidDataException("private-native-round-save-capacity");
        return bytes;
    }


    internal static bool EnablePrivateNativeSaveRingForFixture(GameMode mode)
    {
        var b=Instance;
        if(b==null||!b.privateAvzCompatibility||b.privateProfileRoot==null||b.nativeRing!=null||
           mode is <GameMode.SurvivalEndlessStage1 or >GameMode.SurvivalEndlessStage5)return false;
        b.nativeRingMode=mode;
        b.nativeRing=new NativeRingEntry[RingSlotCount];
        return true;
    }

    private static string NativeRingHash(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes));
    private static bool NativeRingDigest(string value) =>
        value.Length==64 && System.Linq.Enumerable.All(value,c=>
            c is >= '0' and <= '9' or >= 'A' and <= 'F');
    private static bool RingPathIsRegular(string path)
    {
        // Reject every link in the save path, including any linked ancestor of
        // the newly created profile. It is intentionally not a generic path API.
        for(string check=path;check!=null;check=Path.GetDirectoryName(check))
            if((File.GetAttributes(check)&FileAttributes.ReparsePoint)!=0)return false;
        return true;
    }

    private object NativeSaveRingRequest(LawnApp app,string command)
    {
        if(!privateAvzCompatibility||nativeRing==null)return Protocol.Error("private-save-ring-disabled");
        if(app.mBoard!=null||app.mGameScene!=GameScenes.Menu||app.GetDialogCount()!=0||
           app.mGameSelector?.ControlMainReady!=true||app.mPlayerInfo==null||
           privateScopedMods!=0||PrivateFrozen||privateTimingPoisoned)
            return Protocol.Error("private-save-ring-requires-idle-main-menu");
        if(command=="avz-debug-save-ring")
            return new {ok=true,profile="private-native-normal-save-ring-v1",mode=(int)nativeRingMode,
                slots=RingSlotCount,maxBytes=RingMaximumBytes,naturalRoundCapture=privateNaturalRingCapture,naturalSequence=naturalRingSequence,wholeRng=false,originalCallbacks=false};
        string[] words=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        bool capture=words.Length==3&&words[1]=="capture";
        bool restore=words.Length==5&&words[1]=="restore"&&NativeRingDigest(words[3])&&NativeRingDigest(words[4]);
        if((!capture&&!restore)||!int.TryParse(words[2],NumberStyles.None,CultureInfo.InvariantCulture,out int slot)||
           slot<0||slot>=RingSlotCount)return Protocol.Error("invalid-private-save-ring-command");
        int profile=(int)app.mPlayerInfo.mId;
        if(nativeRingProfile.HasValue&&nativeRingProfile!=profile)
            return Protocol.Error("private-save-ring-profile-changed");
        bool writeAttempted=false;
        try
        {
            var store=app.PrivateNativeRingStore(nativeRingMode);
            string normal=Path.GetFullPath(store.PathFor(BoardSaveSource.Normal));
            string rel=Path.GetRelativePath(privateProfileRoot,normal);
            if(Path.IsPathRooted(rel)||rel==".."||rel.StartsWith(".."+Path.DirectorySeparatorChar,StringComparison.Ordinal)||
               Path.GetFileName(normal)!=$"game{profile}_{(int)nativeRingMode}.dat"||
               store.Probe(BoardSaveSource.Normal)!=BoardSaveReadStatus.Present||!RingPathIsRegular(normal)||
               PrivateSavePathReadOnly(normal))
                return Protocol.Error("private-save-ring-path-or-save-unavailable");
            if(new FileInfo(normal).Length>RingMaximumBytes)return Protocol.Error("private-save-ring-capacity");
            byte[] current=store.Read(BoardSaveSource.Normal);
            if(current.Length>RingMaximumBytes)return Protocol.Error("private-save-ring-capacity");
            string before=NativeRingHash(current);
            if(capture)
            {
                if(privateNaturalRingCapture)return Protocol.Error("private-natural-save-ring-manual-capture-disabled");
                nativeRing[slot]=new(current,before,profile,nativeRingMode);
                nativeRingProfile=profile;
                return new {ok=true,result="captured",slot,mode=(int)nativeRingMode,profile,before,after=before,size=current.Length};
            }
            NativeRingEntry entry=nativeRing[slot];
            if(entry==null)return new {ok=false,error="missing-slot",slot,before,after=before};
            if(entry.Profile!=profile||entry.Mode!=nativeRingMode||entry.Hash!=words[3]||
               NativeRingHash(entry.Bytes)!=entry.Hash||before!=words[4])
                return new {ok=false,error="hash-or-identity-mismatch",slot,before,after=before};
            // Atomic normal save replacement only. No recovery files, no
            // arbitrary paths, no asynchronous write, no active board rollback.
            writeAttempted=true;
            store.Write(BoardSaveSource.Normal,entry.Bytes);
            string after=NativeRingHash(store.Read(BoardSaveSource.Normal));
            if(after!=entry.Hash){nativeRing=null;return Protocol.Error("private-save-ring-readback-uncertain");}
            privateNaturalRingCapture=false;naturalRingBoard=null;
            return new {ok=true,result="restored",slot,mode=(int)nativeRingMode,profile,before,after,size=entry.Bytes.Length};
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        {
            if(writeAttempted){nativeRing=null;return Protocol.Error("private-save-ring-write-outcome-uncertain");}
            return Protocol.Error("private-save-ring-io-unavailable");
        }
    }
}
#endif
