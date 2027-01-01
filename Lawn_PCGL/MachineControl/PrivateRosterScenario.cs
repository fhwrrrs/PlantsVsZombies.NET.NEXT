#if PVZ_MACHINE_CONTROL
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Security.Cryptography;
namespace Lawn.MachineControl;

// Deliberately isolated, visible custom scenario using this game's actual
// native wave picker. Not a normal seed, lane-director, or performance run.
internal sealed class PrivateRosterScenario
{
    private readonly record struct Limit(int Wave,int Type,string Op,int Count)
    {
        internal bool Accept(int actual)=>Op switch {"eq"=>actual==Count,"ne"=>actual!=Count,"lt"=>actual<Count,
            "le"=>actual<=Count,"gt"=>actual>Count,"ge"=>actual>=Count,_=>false};
    }
    private Board configured;
    private int configuredRound=-1;
    internal bool ConfiguredFor(Board b)=>b!=null&&ReferenceEquals(b,configured)&&b.mChallenge?.mSurvivalStage==configuredRound;
    internal bool Poisoned {get;private set;}
    private static readonly HashSet<int> Legal=new(){0,2,3,4,5,6,7,8,11,12,14,15,16,17,18,20,21,22,23,32};
    private static bool Number(string s,int min,int max,out int n)=>int.TryParse(s,NumberStyles.None,CultureInfo.InvariantCulture,out n)&&n>=min&&n<=max;
    internal static bool Chooser(LawnApp app)
    {
        var board=app.mBoard;var chooser=app.mSeedChooserScreen;
        return board!=null&&app.IsSurvivalEndless(app.mGameMode)&&!app.UsesLastStandRules()&&
            app.mGameScene==GameScenes.LevelIntro&&chooser!=null&&ReferenceEquals(chooser.mBoard,board)&&
            board.mCurrentWave==0&&!board.mPaused&&board.mCutScene.mSeedChoosing&&board.mCutScene.mPlacedZombies&&
            chooser.mChooseState==SeedChooserState.Normal&&!chooser.mDisabled&&app.GetDialogCount()==0;
    }
    internal static int[][] Capture(Board b)
    {
        int n=b.mNumWaves;
        if(n<1||n>100||b.mZombiesInWave.GetLength(0)<n||b.mZombiesInWave.GetLength(1)!=50)
            throw new InvalidOperationException("bad native wave plan dimensions");
        var rows=new int[n][];
        for(int i=0;i<n;i++)
        {
            var row=new int[50];
            bool end=false;
            for(int j=0;j<50;j++)
            {
                int type=(int)b.mZombiesInWave[i,j];if(type==-1)end=true;
                if(!end&&(type<0||type>32))throw new InvalidOperationException("unexpected native wave zombie type");
                row[j]=end?-1:type;
            }
            rows[i]=row;
        }
        return rows;
    }
    private static string Digest(int[][] rows)=>Convert.ToHexString(SHA256.HashData(rows.SelectMany(row=>row).Select(x=>(byte)(x+1)).ToArray())).ToLowerInvariant();
    private static string Allowed(Board b)=>new(Enumerable.Range(0,33).Select(i=>b.mZombieAllowed[i]?'1':'0').ToArray());
    internal object Current(LawnApp app,long epoch,int tick,string profile="private-avz-native-roster-v1")
    {
        if(!Chooser(app))return Protocol.Error("private-roster-chooser-not-ready");
        var b=app.mBoard;var rows=Capture(b);
        return new {ok=true,profile,epoch,tick,round=b.mChallenge.mSurvivalStage,
            allowed=Allowed(b),rows,sha256=Digest(rows),configured=ReferenceEquals(configured,b)&&configuredRound==b.mChallenge.mSurvivalStage,poisoned=Poisoned};
    }
    // Explicit legacy fixed-slot scenario, separate from the native random
    // picker. Historical scripts set a 1000-slot plan, not just type weights.
    internal object ConfigureExact(LawnApp app,string command,long epoch,int tick,Action invalidateTicket,string profile="private-avz-exact-roster-v1",bool sameBoardRepick=false)
    {
        if(Poisoned||!Chooser(app)||app.mSeedChooserScreen.mSeedsInFlight!=0||app.mSeedChooserScreen.mSeedsInBank!=0)
            return Protocol.Error("private-exact-roster-requires-empty-native-chooser");
        var b=app.mBoard;
        if(ReferenceEquals(configured,b)&&configuredRound==b.mChallenge.mSurvivalStage)return Protocol.Error("private-roster-already-configured");
        if(b.mNumWaves!=20||b.GetNumWavesPerFlag()!=10)return Protocol.Error("private-exact-roster-requires-twenty-wave-stage");
        var f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length<7||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||e!=epoch||
           !Number(f[2],0,int.MaxValue,out int t)||t!=tick||!Number(f[3],0,100000,out int round)||round!=b.mChallenge.mSurvivalStage)
            return Protocol.Error("private-exact-roster-stale");
        // Rule 2 is upstream AvZ2 261220. Private/legacy callers keep rules 0 and 1.
        if(!Number(f[4],0,profile=="legacy-avz-exact-roster-v1"?2:1,out int preserve))return Protocol.Error("private-exact-roster-invalid-version-rule");
        int pos=5;var allowed=new HashSet<int>();
        bool v2=preserve==2;
        bool ReadList(int minCount,out int[] values)
        {
            values=null;
            if(pos>=f.Length||!Number(f[pos++],minCount,50,out int count)||pos+count>f.Length)return false;
            var result=new int[count];
            for(int i=0;i<count;i++)
            {
                if(!Number(f[pos++],0,32,out int type)||!Legal.Contains(type)||(!v2&&type==20)||
                   Board.IsZombieTypePoolOnly((ZombieType)type)&&!b.StageHasPool()||b.StageHasRoof()&&type is 8 or 17)return false;
                result[i]=type;allowed.Add(type);
            }
            values=result;return true;
        }
        if(!ReadList(v2?0:1,out var basis)||pos>=f.Length||!Number(f[pos++],0,20,out int overrides))return Protocol.Error("private-exact-roster-invalid-base");
        var baseAllowed=new HashSet<int>(allowed);
        var changes=new Dictionary<int,int[]>();
        for(int i=0;i<overrides;i++)
        {
            if(pos>=f.Length||!Number(f[pos++],1,20,out int wave)||changes.ContainsKey(wave)||!ReadList(1,out var types))
                return Protocol.Error("private-exact-roster-invalid-override");
            changes.Add(wave,types);
        }
        if(pos!=f.Length||(v2?(basis.Length==0?overrides==0:!baseAllowed.Contains(0)):!allowed.Contains(0)))return Protocol.Error("private-exact-roster-requires-normal-and-exact-record");
        var planBefore=(ZombieType[,])b.mZombiesInWave.Clone();var allowedBefore=(bool[])b.mZombieAllowed.Clone();
        try
        {
            var v2Cyclic=v2?basis.Where(x=>x!=20).ToArray():null;
            for(int w=0;w<20;w++)for(int j=0;j<50;j++)
            {
                if(v2){
                    bool flag=w==9||w==19;
                    if(changes.TryGetValue(w+1,out var waveTypes)){
                        int offset=flag?1:0;
                        b.mZombiesInWave[w,j]=flag&&j==0?ZombieType.Flag:(ZombieType)waveTypes[(j-offset)%waveTypes.Length];
                    }else if(basis.Length!=0){
                        var slotType=v2Cyclic[(w*50+j)%v2Cyclic.Length];
                        if(flag&&j==0)slotType=(int)ZombieType.Flag;
                        else if(flag&&j<=4&&baseAllowed.Contains(20))slotType=20;
                        b.mZombiesInWave[w,j]=(ZombieType)slotType;
                    }
                    continue;
                }
                int type=changes.TryGetValue(w+1,out var custom)?custom[j%custom.Length]:basis[(w*50+j)%basis.Length];
                // Old whole-table operation inserts four bungees after each
                // flag. A subsequent explicit wave override replaces them;
                // only the flag slot is reapplied by that legacy operation.
                if(w==9||w==19){
                    if(j==0)type=(int)ZombieType.Flag;
                    else if(j<=4&&(preserve==1||!changes.ContainsKey(w+1))){type=(int)ZombieType.Bungee;allowed.Add(type);}
                }
                b.mZombiesInWave[w,j]=(ZombieType)type;
            }
            // ASetWaveZombies alone neither rebuilds the preview nor changes
            // ZombieTypeList. Unspecified rows (including native sentinels) stay intact.
            if(!v2||basis.Length!=0){
                Array.Clear(b.mZombieAllowed);foreach(int type in (v2?baseAllowed:allowed))b.mZombieAllowed[type]=true;
                b.RemoveCutsceneZombies();b.ProcessDeleteQueue();b.mCutScene.mPlacedZombies=false;b.mCutScene.PlaceStreetZombies();
            }
            var rows=Capture(b);
            if(DeckRoster.BuildState(b.mZombies,sameBoardRepick)==null)throw new InvalidOperationException("native exact preview unavailable");
            invalidateTicket();configured=b;configuredRound=round;
            Console.WriteLine($"PVZ_EXACT_ROSTER profile={profile} round={round} overrides={changes.Count} digest={Digest(rows)} (legacy explicit altered scenario)");
            return new {ok=true,profile,epoch,tick,round,rows,allowed=Allowed(b),sha256=Digest(rows),preserveFlagBungees=preserve==1,configured=true,poisoned=false};
        }
        catch(Exception ex)
        {
            b.mZombiesInWave=planBefore;b.mZombieAllowed=allowedBefore;invalidateTicket();Poisoned=true;
            Console.WriteLine($"PVZ_PRIVATE_EXACT_ROSTER failed {ex.GetType().Name}; restart disposable scenario");
            return new {ok=false,error="private-exact-roster-failed-restart",restored=true,poisoned=true};
        }
    }
#if PVZ_AVZ_PRIVATE_COMPAT
    // Conditioned random native generator stays limited to the private build.
    internal object Configure(LawnApp app,string command,long epoch,int tick,Action invalidateTicket)
    {
        if(Poisoned)return Protocol.Error("private-scenario-invalidated-restart");
        if(!Chooser(app)||app.mSeedChooserScreen.mSeedsInFlight!=0||app.mSeedChooserScreen.mSeedsInBank!=0)
            return Protocol.Error("private-roster-requires-empty-native-chooser");
        var board=app.mBoard;
        if(ReferenceEquals(configured,board)&&configuredRound==board.mChallenge.mSurvivalStage)return Protocol.Error("private-roster-already-configured");
        string[] f=command.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        if(f.Length<8||!long.TryParse(f[1],NumberStyles.None,CultureInfo.InvariantCulture,out long e)||e!=epoch||
            !Number(f[2],0,int.MaxValue,out int t)||t!=tick||!Number(f[3],0,100000,out int stage)||stage!=board.mChallenge.mSurvivalStage||
            !Number(f[4],2,20,out int typesCount)||f.Length<=5+typesCount)
            return Protocol.Error("private-roster-stale-or-invalid");
        var types=new HashSet<int>();
        for(int i=0;i<typesCount;i++)
            if(!Number(f[5+i],0,32,out int type)||!Legal.Contains(type)||!types.Add(type)||
                Board.IsZombieTypePoolOnly((ZombieType)type)&&!board.StageHasPool()||
                board.StageHasRoof()&&type is 8 or 17)
                return Protocol.Error("private-roster-illegal-type");
        if(!types.Contains(0))return Protocol.Error("private-roster-normal-required");
        int pos=5+typesCount;
        if(!Number(f[pos],0,8,out int limitsCount)||f.Length!=pos+1+4*limitsCount)return Protocol.Error("private-roster-invalid-limits");
        pos++;
        var limits=new List<Limit>();
        for(int i=0;i<limitsCount;i++,pos+=4)
        {
            if(!Number(f[pos],1,board.GetNumWavesPerSurvivalStage(),out int wave)||!Number(f[pos+1],0,32,out int type)||
                !types.Contains(type)||f[pos+2] is not ("eq" or "ne" or "lt" or "le" or "gt" or "ge")||!Number(f[pos+3],0,50,out int count))
                return Protocol.Error("private-roster-invalid-limit");
            limits.Add(new(wave,type,f[pos+2],count));
        }
        foreach(var group in limits.GroupBy(x=>(x.Wave,x.Type)))
            if(!Enumerable.Range(0,51).Any(n=>group.All(l=>l.Accept(n))))return Protocol.Error("private-roster-contradictory-limits");
        var allowedBefore=(bool[])board.mZombieAllowed.Clone();
        var planBefore=(ZombieType[,])board.mZombiesInWave.Clone();
        int countBefore=board.mNumWaves;
        var timer=Stopwatch.StartNew();
        int attempts=0;int[][] accepted=null;
        try
        {
            // Native RNG intentionally advances in a dedicated conditioned
            // scenario, never in normal game. Hard bound on rejection sampling.
            for(;attempts<512&&timer.ElapsedMilliseconds<1500;attempts++)
            {
                Array.Clear(board.mZombieAllowed);
                foreach(int type in types)board.mZombieAllowed[type]=true;
                board.PickZombieWaves();
                var rows=Capture(board);
                if(rows.Length!=board.GetNumWavesPerSurvivalStage()||
                   rows.SelectMany(x=>x).Any(type=>type!=-1&&type!=1&&!types.Contains(type)))
                    throw new InvalidOperationException("unexpected generated roster");
                if(limits.All(l=>l.Accept(rows[l.Wave-1].Count(type=>type==l.Type))))
                {accepted=rows;attempts++;break;}
            }
            if(accepted==null)throw new InvalidOperationException("conditional native picker exhausted");
            board.RemoveCutsceneZombies();board.ProcessDeleteQueue();
            board.mCutScene.mPlacedZombies=false;board.mCutScene.PlaceStreetZombies();
            if(DeckRoster.BuildState(board.mZombies)==null)throw new InvalidOperationException("native preview regeneration failed");
            invalidateTicket();configured=board;configuredRound=stage;
            Console.WriteLine($"PVZ_PRIVATE_CUSTOM_ROSTER round={stage} attempts={attempts} digest={Digest(accepted)} (not ordinary gameplay)");
            return new {ok=true,profile="private-avz-native-roster-v1",epoch,tick,round=stage,allowed=Allowed(board),rows=accepted,
                sha256=Digest(accepted),attempts,configured=true,poisoned=false};
        }
        catch(Exception ex)
        {
            // Restore actual wave data, but the native random stream and any
            // partially redrawn previews cannot be promised equal. Poison the
            // disposable scenario so neither script nor host can proceed.
            board.mZombieAllowed=allowedBefore;board.mZombiesInWave=planBefore;board.mNumWaves=countBefore;
            invalidateTicket();Poisoned=true;
            Console.WriteLine($"PVZ_PRIVATE_CUSTOM_ROSTER refused attempts={attempts} {ex.GetType().Name} ({ex.Message}); restart disposable scenario");
            return new {ok=false,error="private-roster-generation-failed-restart",attempts,elapsedMs=timer.ElapsedMilliseconds,restored=true,poisoned=true};
        }
    }
#endif
}
#endif
