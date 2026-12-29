#if PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT
using System;
using System.IO;
using System.Globalization;

namespace Lawn.MachineControl;

internal sealed partial class GameBridge
{
    // Explicit trusted fixture-only load observation. This does not enable
    // the existing ordinal ring or the future exact named history capture.
    private const int LegacyInitialMaximum=4*1024*1024;
    private string legacyInitialPin;
    private GameMode legacyInitialMode;
    private int legacyInitialGeneration;
    private bool legacyInitialConsumed,legacyInitialRejected;
    private record LegacyInitialBefore(int Profile,GameMode Mode,long PriorSession,string Path,string Sha,int Size);
    private record LegacyInitialPending(LegacyInitialBefore Before,Board Board,byte[] Bytes,int Round,int Wave,int Waves,int Flags,int Tick);
    private record LegacyInitialObserved(LegacyInitialPending Load,long Session,int Round,int Wave,int Tick,string Phase,bool BeforeScriptBoundary);
    private LegacyInitialBefore legacyInitialBefore;
    private LegacyInitialPending legacyInitialPending;
    private LegacyInitialObserved legacyInitialObserved;

    internal static bool EnablePrivateLegacyInitialLoadForFixture(string pin,GameMode mode,int generation)
    {
        var b=Instance;
        if(b==null||!b.privateAvzCompatibility||b.privateProfileRoot==null||b.legacyInitialPin!=null||b.nativeRing!=null||generation<=0)return false;
        int expected=pin switch {
            "a30e03a8fd32150aad6fb4787c713769f618868228a0636f2320f8d021f6e516"=>14,
            "4cb4999ac5f5fc38edc2802ce62c2b33c32d965f01f0f6c1eb269dae6d635711"=>15,
            "4bbde52f6d0815bad5a5222ccae34434778ebe50f6d14bb2bc3a91d05928abb1"=>13,
            LegacyNamedHistory.Shallow=>13,
            "2572f602f40b40ebe57799efe7c99e4b52cf5445807843a69940a7c79eeadda2"=>13,_=>-1};
        if(expected<0||expected!=(int)mode)return false;
        b.legacyInitialPin=pin;b.legacyInitialMode=mode;b.legacyInitialGeneration=generation;return true;
    }

    private bool LegacyInitialEnabled => privateAvzCompatibility&&legacyInitialPin!=null&&nativeRing==null&&!legacyInitialConsumed&&!legacyInitialRejected;
    private bool LegacyInitialIdentity(LawnApp app,int profile) => LegacyInitialEnabled&&app!=null&&app.mPlayerInfo!=null&&
        (int)app.mPlayerInfo.mId==profile&&app.mGameMode==legacyInitialMode&&app.IsSurvivalMode()&&!app.UsesLastStandRules()&&
        privateScopedMods==0&&!PrivateFrozen&&!privateTimingPoisoned&&!PrivateNoSaveHasPending();
    private void RejectLegacyInitial(string reason)
    {
        legacyInitialBefore=null;legacyInitialPending=null;legacyInitialObserved=null;legacyInitialRejected=true;
        Console.WriteLine("PVZ_PRIVATE_LEGACY_INITIAL_REJECTED "+reason);
    }
    private string LegacyInitialPath(BoardSaveStore store,int profile)
    {
        string path=Path.GetFullPath(store.PathFor(BoardSaveSource.Normal));
        string rel=Path.GetRelativePath(privateProfileRoot,path);
        if(Path.IsPathRooted(rel)||rel==".."||rel.StartsWith(".."+Path.DirectorySeparatorChar,StringComparison.Ordinal)||
           Path.GetFileName(path)!=$"game{profile}_{(int)legacyInitialMode}.dat"||store.Probe(BoardSaveSource.Normal)!=BoardSaveReadStatus.Present||
           !RingPathIsRegular(path)||PrivateSavePathReadOnly(path)||new FileInfo(path).Length>LegacyInitialMaximum)
            throw new InvalidDataException("legacy-initial-normal-path");
        return path;
    }
    // Called only on the normal main-menu Continue path, after the existing
    // normal read succeeded and before the game makes its replacement Board.
    internal static bool PreparePrivateLegacyInitialLoad(LawnApp app,BoardSaveStore store,byte[] bytes)
    {
        var b=Instance;
        if(b==null||!b.LegacyInitialEnabled)return false;
        if(b.legacyInitialBefore!=null||b.legacyInitialPending!=null||b.legacyInitialObserved!=null){b.RejectLegacyInitial("overlapping-load");return false;}
        if(app?.mPlayerInfo==null||!b.LegacyInitialIdentity(app,(int)app.mPlayerInfo.mId)||app.mBoard!=null||app.GetDialogCount()!=0||
           app.mGameScene is not (GameScenes.Menu or GameScenes.Challenge))return false;
        try
        {
            int profile=(int)app.mPlayerInfo.mId;string path=b.LegacyInitialPath(store,profile);
            if(bytes==null||bytes.Length==0||bytes.Length>LegacyInitialMaximum||new FileInfo(path).Length!=bytes.Length)throw new InvalidDataException("legacy-initial-size");
            b.legacyInitialBefore=new(profile,app.mGameMode,b.boardSession,path,NativeRingHash(bytes),bytes.Length);
            return true;
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException)
        {b.RejectLegacyInitial(ex.GetType().Name);return false;}
    }
    internal static void ObservePrivateLegacyInitialLoad(LawnApp app,Board board,byte[] bytes,bool loaded)
    {
        var b=Instance;
        if(b==null||b.legacyInitialBefore is not { } before)return;
        b.legacyInitialBefore=null;
        if(!loaded){b.RejectLegacyInitial("native-load-failed");return;}
        if(!b.LegacyInitialIdentity(app,before.Profile)||board==null||!ReferenceEquals(app.mBoard,board)||board.mChallenge==null||
           bytes==null||bytes.Length!=before.Size||NativeRingHash(bytes)!=before.Sha||before.Mode!=app.mGameMode){b.RejectLegacyInitial("native-load-identity");return;}
        b.legacyInitialPending=new(before,board,(byte[])bytes.Clone(),board.mChallenge.mSurvivalStage,board.mCurrentWave,board.mNumWaves,board.GetSurvivalFlagsCompleted(),board.mMainCounter);
        Console.WriteLine($"PVZ_PRIVATE_LEGACY_INITIAL_LOADED round={b.legacyInitialPending.Round} wave={b.legacyInitialPending.Wave} waves={b.legacyInitialPending.Waves} tick={b.legacyInitialPending.Tick} sha={before.Sha} bytes={before.Size}");
    }
    // BeforeUpdate has assigned the new genuine session. Wait for the native
    // Continue selection to reach an actual no-modal chooser or active Board.
    private void ObserveLegacyInitialReady(LawnApp app,Board board,bool active,int tick)
    {
        if(legacyInitialPending is not { } p)return;
        if(!LegacyInitialIdentity(app,p.Before.Profile)||!ReferenceEquals(board,p.Board)||boardSession<=p.Before.PriorSession){RejectLegacyInitial("loaded-board-session-changed");return;}
        if(app.GetDialogCount()!=0)return;
        bool chooser=app.mGameScene==GameScenes.LevelIntro&&app.mSeedChooserScreen!=null&&ReferenceEquals(app.mSeedChooserScreen.mBoard,board);
        if(!chooser&&!active)return;
        int round=board.mChallenge.mSurvivalStage,wave=board.mCurrentWave;
        bool boundary=chooser&&p.Wave==p.Waves&&p.Waves==20&&p.Flags==2L*(p.Round+1L)&&round==p.Round+1L&&wave==0&&tick==p.Tick+1L;
        bool same=round==p.Round&&wave==p.Wave&&tick>=p.Tick&&tick<=p.Tick+1L;
        if(!boundary&&!same){RejectLegacyInitial("unverified-continue-boundary");return;}
        try
        {
            var store=app.CurrentBoardSaveStore();
            if(LegacyInitialPath(store,p.Before.Profile)!=p.Before.Path||NativeRingHash(p.Bytes)!=p.Before.Sha||
               NativeRingHash(store.Read(BoardSaveSource.Normal))!=p.Before.Sha)throw new InvalidDataException("legacy-initial-normal-changed");
            legacyInitialObserved=new(p,boardSession,round,wave,tick,chooser?"chooser":"playing",boundary);
            legacyInitialPending=null;
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException){RejectLegacyInitial(ex.GetType().Name);}
    }
    private object LegacyInitialLoadRequest(LawnApp app,string command)
    {
        if(!privateAvzCompatibility||legacyInitialPin==null)return Protocol.Error("private-legacy-initial-disabled");
        if(command=="avz-debug-legacy-initial-load")return new {ok=true,abi="private-native-legacy-initial-load-v1",pin=legacyInitialPin,generation=legacyInitialGeneration,mode=(int)legacyInitialMode,
            state=legacyInitialRejected?"rejected":legacyInitialConsumed?"consumed":legacyInitialObserved!=null?"ready":legacyInitialPending!=null?"pending-continue":"waiting-normal-load",
            boardSession=legacyInitialObserved?.Session,sha=legacyInitialObserved?.Load.Before.Sha};
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length!=4||f[1]!="take"||!long.TryParse(f[2],NumberStyles.None,CultureInfo.InvariantCulture,out long session)||!NativeRingDigest(f[3]))return Protocol.Error("invalid-private-legacy-initial-command");
        if(legacyInitialObserved is not { } r||!LegacyInitialEnabled)return Protocol.Error("private-legacy-initial-receipt-unavailable");
        var p=r.Load;
        if(session!=r.Session||f[3]!=p.Before.Sha)return Protocol.Error("private-legacy-initial-receipt-identity");
        if(!LegacyInitialIdentity(app,p.Before.Profile)||boardSession!=r.Session||!ReferenceEquals(app.mBoard,p.Board)||app.GetDialogCount()!=0||
           app.mBoard.mChallenge.mSurvivalStage!=r.Round||app.mBoard.mCurrentWave!=r.Wave){RejectLegacyInitial("receipt-board-changed");return Protocol.Error("private-legacy-initial-receipt-unavailable");}
        try
        {
            var store=app.CurrentBoardSaveStore();
            if(LegacyInitialPath(store,p.Before.Profile)!=p.Before.Path||NativeRingHash(store.Read(BoardSaveSource.Normal))!=p.Before.Sha)throw new InvalidDataException("normal-file-changed");
            var receipt=new {ok=true,abi="private-native-legacy-initial-load-v1",result="normal-load-observed",pin=legacyInitialPin,generation=legacyInitialGeneration,
                profile=p.Before.Profile,mode=(int)p.Before.Mode,source="normal",sha=p.Before.Sha,size=p.Before.Size,priorBoardSession=p.Before.PriorSession,boardSession=r.Session,
                savedRound=p.Round,savedWave=p.Wave,savedWaves=p.Waves,savedFlags=p.Flags,savedTick=p.Tick,observedRound=r.Round,observedWave=r.Wave,observedTick=r.Tick,observedPhase=r.Phase,
                originalBeforeScriptBoundary=r.BeforeScriptBoundary,exactHistoryCaptured=false};
            legacyInitialObserved=null;legacyInitialConsumed=true;return receipt;
        }
        catch(Exception ex) when(BoardSaveStore.IsFileError(ex)||ex is ArgumentException or NotSupportedException){RejectLegacyInitial(ex.GetType().Name);return Protocol.Error("private-legacy-initial-receipt-unavailable");}
    }
}
#endif
