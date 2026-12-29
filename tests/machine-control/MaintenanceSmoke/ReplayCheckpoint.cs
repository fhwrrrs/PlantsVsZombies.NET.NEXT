using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Test-only: explicitly requested disposable native profile. The production
// machine-control protocol gains NO save/restore capability from this driver.
partial class MaintenanceSmoke
{
    string replayQaRoot;
    sealed record Checkpoint(string name,byte[] data,string semantic,int tick);
#if PVZ_REPLAY_QA
    static readonly Dictionary<Checkpoint,RandomNumbers.QaCheckpoint> rngCheckpoints=new(),visualCheckpoints=new();
    static void RngJournalSmoke()
    {
        var initial=RandomNumbers.QaCapture();
        RandomNumbers.Seed(-72361);
        var reference=new Random(-72361);
        void Mixed()
        {
            if(RandomNumbers.NextNumber()!=reference.Next()||
               RandomNumbers.NextNumber(0)!=reference.Next(0)||
               RandomNumbers.NextNumber(int.MaxValue)!=reference.Next(int.MaxValue)||
               BitConverter.SingleToInt32Bits(RandomNumbers.NextNumber(2.75f))!=BitConverter.SingleToInt32Bits((float)reference.NextDouble()*2.75f))
                throw new InvalidOperationException("RNG QA diverged from seeded System.Random");
        }
        for(int i=0;i<512;i++)Mixed();
        var tail=RandomNumbers.QaCapture();
        int[] Probe()
        {
            var result=new List<int>();
            for(int i=0;i<64;i++){result.Add(RandomNumbers.NextNumber()); result.Add(RandomNumbers.NextNumber(90)); result.Add(BitConverter.SingleToInt32Bits(RandomNumbers.NextNumber(-24.5f)));}
            RandomNumbers.Seed();result.Add(RandomNumbers.NextNumber());
            RandomNumbers.Seed();result.Add(RandomNumbers.NextNumber());
            return result.ToArray();
        }
        var first=Probe();RandomNumbers.QaRestore(tail);
        if(!first.SequenceEqual(Probe()))throw new InvalidOperationException("RNG mixed continuation or reseed mismatch");
        RandomNumbers.QaRestore(initial);
        Console.WriteLine("REPLAYQA RNG direct 2048 seeded calls matched System.Random; 194 mixed continuation values and two reseeds matched");
    }
#endif
    Checkpoint replayA,replayB,replayLive,replaySunStart;
    int replayStage;
    readonly List<object> replayProofs=new();
    object sunFirst;
#if PVZ_REPLAY_QA
    readonly List<string> forwardSemantics=new();
    readonly List<(int seed,int reseeds,int calls)> forwardRng=new();
    readonly List<int> differingTicks=new(),rngDifferences=new();
    const int ContinuationTicks=200;
    int repeatedTicks;
    object firstBefore,secondBefore,firstAfter,secondAfter;
    static object RngPoint(RandomNumbers.QaCheckpoint c)=>new{c.Seed,c.Reseeds,c.Calls,
        tail=EnumerateCalls(c.Tail).Take(24).Select(x=>new{x.Method,x.Argument,x.Result}).ToArray()};
    static IEnumerable<RandomNumbers.QaCall> EnumerateCalls(RandomNumbers.QaCall c)
    {for(;c!=null;c=c.Previous)yield return c;}
    object RngBeforeUpdate;

    object sunSecond;
#endif
    int sunCounter;
    static string Sha(byte[] x)=>Convert.ToHexString(SHA256.HashData(x));
    static string Semantic(Board b)=>JsonSerializer.Serialize(new{
        tick=b.mMainCounter,sun=b.mSunMoney,round=b.mChallenge.mSurvivalStage,
        wave=b.mCurrentWave,total=b.mNumWaves,waveCountdown=b.mZombieCountDown,
        spawned=b.mTotalSpawnedWaves,sunCountdown=b.mSunCountDown,sunsFallen=b.mNumSunsFallen,
        plants=b.mPlants.Where(p=>!p.mDead).Select(p=>new{type=(int)p.mSeedType,row=p.mRow,col=p.mPlantCol,
            hp=p.mPlantHealth,state=(int)p.mState,cd=p.mStateCountdown,p.mIsAsleep,p.mWakeUpCounter}).OrderBy(p=>p.row).ThenBy(p=>p.col).ThenBy(p=>p.type),
        seeds=b.mSeedBank.mSeedPackets.Take(b.mSeedBank.mNumPackets).Select(p=>new{type=(int)p.mPacketType,
            imitates=(int)p.mImitaterType,p.mActive,p.mRefreshing,p.mRefreshCounter,p.mRefreshTime,p.mTimesUsed}),
        zombies=b.mZombies.Where(z=>!z.mDead).Select(z=>new{type=(int)z.mZombieType,z.mRow,z.mPosX,z.mPosY,z.mBodyHealth,
            phase=(int)z.mZombiePhase}).OrderBy(z=>z.mRow).ThenBy(z=>z.mPosX),
        projectiles=b.mProjectiles.Where(p=>!p.mDead).Select(p=>new{type=(int)p.mProjectileType,p.mRow,p.mProjectileAge}).ToArray(),
        coins=b.mCoins.Where(c=>!c.mDead).Select(c=>new{type=(int)c.mType,c.mPosX,c.mPosY,c.mIsBeingCollected}).OrderBy(c=>c.mPosX).ThenBy(c=>c.mPosY)
    });
    static Checkpoint Capture(Board b,string name)
    {
        var before=Semantic(b);
        var writer=(Sexy.Buffer)typeof(Sexy.Buffer).GetMethod("CreateBoardWriter",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null);
        if(!b.SaveToFile(writer))throw new InvalidOperationException("native Board.SaveToFile refused");
        var bytes=(byte[])typeof(Sexy.Buffer).GetMethod("GetWrittenBytes",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(writer,null);
        if(bytes.Length<16||bytes.Length>2*1024*1024||before!=Semantic(b))throw new InvalidOperationException("save mutated checkpoint or was oversized");
        Console.WriteLine($"REPLAYQA capture {name} tick={b.mMainCounter} size={bytes.Length} sha={Sha(bytes)}");
        var checkpoint=new Checkpoint(name,bytes,before,b.mMainCounter);
#if PVZ_REPLAY_QA
        rngCheckpoints.Add(checkpoint,RandomNumbers.QaCapture());
        visualCheckpoints.Add(checkpoint,RandomNumbers.QaCaptureVisual());
#endif
        return checkpoint;
    }
    void Restore(LawnApp app,Checkpoint saved)
    {
        // The existing safe continue code always replaces the board, rather
        // than clearing/reusing a live collection in place. Preserve slots.
        var make=typeof(LawnApp).GetMethod("MakeNewBoard",BindingFlags.Instance|BindingFlags.NonPublic,null,new[]{typeof(bool)},null);
        make.Invoke(app,new object[]{true});
        var load=typeof(Board).GetMethod("TryLoadBoardBytes",BindingFlags.Instance|BindingFlags.NonPublic);
        object[] args={saved.data,null};
        if(!(bool)load.Invoke(app.mBoard,args))throw new InvalidOperationException("native restore failed: "+args[1]);
        app.mBoardResult=BoardResult.None;
#if PVZ_REPLAY_QA
        var rng=rngCheckpoints[saved];
        RandomNumbers.QaRestore(rng);
        RandomNumbers.QaRestoreVisual(visualCheckpoints[saved]);
        Console.WriteLine($"REPLAYQA RNG restore {saved.name} seed={rng.Seed} reseeds={rng.Reseeds} calls={rng.Calls}");
#endif
        string now=Semantic(app.mBoard);
        bool same=now==saved.semantic;
        replayProofs.Add(new{saved.name,saved.tick,actualTick=app.mBoard.mMainCounter,storedBytes=saved.data.Length,
            boardSha256=Sha(saved.data),sameSemantic=same,expected=saved.semantic,actual=now});
        Console.WriteLine($"REPLAYQA native restore {saved.name} expected={saved.tick} actual={app.mBoard.mMainCounter} serializedSemanticEqual={same}");
        if(app.mBoard.mMainCounter!=saved.tick)throw new InvalidOperationException("native historical tick mismatch");
    }
    // During the isolated viewing proof only, hold game-host updates until a
    // real native Draw has displayed that loaded board. This is not exposed
    // through the shipping engine or original-script compatibility adapter.
    bool ReplayQaBeforeUpdate()
    {
#if PVZ_REPLAY_QA
        if(viewerRole!=null)return ViewerBefore();
        if(replayStage is 8 or 9)RngBeforeUpdate=RngPoint(RandomNumbers.QaCapture());
#endif
        if(replayQaRoot==null||replayStage==0||replayStage>=7)return false;
        if(replayStage==2){Restore(GlobalStaticVars.gLawnApp,replayB);replayStage=3;return true;}
        if(replayStage==4){Restore(GlobalStaticVars.gLawnApp,replayLive);replayStage=5;return true;}
        return true;
    }
    void ReplayQaDraw()
    {
#if PVZ_REPLAY_QA
        if(viewerRole!=null){ViewerDraw();return;}
#endif
        if(replayQaRoot==null||replayStage is not (1 or 3 or 5))return;
        int w=GraphicsDevice.PresentationParameters.BackBufferWidth,h=GraphicsDevice.PresentationParameters.BackBufferHeight;
        if(w<1||h<1||w*h>4_000_000)throw new InvalidOperationException("invalid native render extent");
        var color=new Color[w*h];GraphicsDevice.GetBackBufferData(color);
        var bytes=new byte[color.Length*4];
        for(int i=0;i<color.Length;i++)
        {bytes[4*i]=color[i].R;bytes[4*i+1]=color[i].G;bytes[4*i+2]=color[i].B;bytes[4*i+3]=color[i].A;}
        int unique=color.Distinct().Take(100).Count();
        if(unique<100)throw new InvalidOperationException("blank native playback render");
        int tick=GlobalStaticVars.gLawnApp.mBoard.mMainCounter;
        var expected=replayStage==1?replayA:replayStage==3?replayB:replayLive;
        if(tick!=expected.tick)throw new InvalidOperationException("draw advanced historical snapshot");
        replayProofs.Add(new{draw=expected.name,tick,w,h,pixelSha256=Sha(bytes),uniqueAtLeast=unique});
        Console.WriteLine($"REPLAYQA real native draw {expected.name} tick={tick} {w}x{h} sha={Sha(bytes)}");
        replayStage=replayStage==5?7:replayStage+1;
    }
    object SunEvent(Board b)=>new{tick=b.mMainCounter,b.mNumSunsFallen,b.mSunCountDown,
            coins=b.mCoins.Where(c=>!c.mDead&&(c.mType==CoinType.Sun||c.mType==CoinType.Smallsun||c.mType==CoinType.Largesun))
                .Select(c=>new{type=(int)c.mType,c.mPosX,c.mPosY}).OrderBy(c=>c.mPosX).ThenBy(c=>c.mPosY).ToArray()};
    bool ReplayQaAfterUpdate(LawnApp app)
    {
        if(replayQaRoot==null)return false;
#if PVZ_REPLAY_QA
        if(viewerRole!=null)return ViewerAfter(app);
#endif
        Board b=app.mBoard;
        if(replayStage==0)
        {
            if(replayA==null&&b.mMainCounter>=5)replayA=Capture(b,"A");
            if(replayB==null&&b.mMainCounter>=30)replayB=Capture(b,"B");
            if(replayB!=null&&File.Exists(Path.Combine(replayQaRoot,"replay-proof.request")))
            {
                replayLive=Capture(b,"live");
                Restore(app,replayA);replayStage=1;return true;
            }
        }
        else if(replayStage==7)
        {
            // Probe a real random falling-sun transition from a saved tick.
            // No forced spawn, RNG seeding, edits to a countdown, or fake event.
            if(b.mSunCountDown==1)
            {sunCounter=b.mNumSunsFallen;replaySunStart=Capture(b,"sun-before");replayStage=8;}
        }
        else if(replayStage==8)
        {
#if PVZ_REPLAY_QA
            int offset=b.mMainCounter-replaySunStart.tick;
            if(offset!=forwardSemantics.Count+1)throw new InvalidOperationException("unexpected forward tick");
            if(offset==1){if(b.mNumSunsFallen<=sunCounter)throw new InvalidOperationException("expected native natural falling sun");sunFirst=SunEvent(b);firstBefore=RngBeforeUpdate;firstAfter=RngPoint(RandomNumbers.QaCapture());}
            forwardSemantics.Add(Semantic(b));
            var a=RandomNumbers.QaCapture();forwardRng.Add((a.Seed,a.Reseeds,a.Calls));
            if(offset==ContinuationTicks){Restore(app,replaySunStart);replayStage=9;return true;}
#else
            if(b.mNumSunsFallen<=sunCounter)throw new InvalidOperationException("expected native falling-sun event");
            sunFirst=SunEvent(b);
            Console.WriteLine("REPLAYQA first natural sun "+JsonSerializer.Serialize(sunFirst));
            Restore(app,replaySunStart);replayStage=9;return true;
#endif
        }
        else if(replayStage==9)
        {
#if PVZ_REPLAY_QA
            int offset=b.mMainCounter-replaySunStart.tick;
            if(offset!=++repeatedTicks)throw new InvalidOperationException("unexpected repeated tick");
            if(offset==1){if(b.mNumSunsFallen<=sunCounter)throw new InvalidOperationException("expected repeated native falling sun");sunSecond=SunEvent(b);secondBefore=RngBeforeUpdate;secondAfter=RngPoint(RandomNumbers.QaCapture());}
            if(Semantic(b)!=forwardSemantics[offset-1])differingTicks.Add(b.mMainCounter);
            var a=RandomNumbers.QaCapture();if((a.Seed,a.Reseeds,a.Calls)!=forwardRng[offset-1])rngDifferences.Add(b.mMainCounter);
            if(offset<ContinuationTicks)return false;
            var second=sunSecond;
#else
            if(b.mNumSunsFallen<=sunCounter)throw new InvalidOperationException("expected repeated native falling-sun event");
            var second=SunEvent(b);
#endif
            bool same=JsonSerializer.Serialize(sunFirst)==JsonSerializer.Serialize(second);
            Console.WriteLine($"REPLAYQA repeated natural sun same={same} "+JsonSerializer.Serialize(second));
#if PVZ_REPLAY_QA
            replayProofs.Add(new{first=sunFirst,second,sameRandomContinuation=same,continuationTicks=ContinuationTicks,
                semanticEqualTicks=ContinuationTicks-differingTicks.Count,differingTicks,
                rngPositionEqualTicks=ContinuationTicks-rngDifferences.Count,rngDifferences,
                separateParticles=visualCheckpoints[replaySunStart]!=null,checkpointRng=RngPoint(rngCheckpoints[replaySunStart]),firstBefore,secondBefore,firstAfter,secondAfter});
#else
            replayProofs.Add(new{first=sunFirst,second,sameRandomContinuation=same});
#endif
            var proof=JsonSerializer.Serialize(new{records=replayProofs,originalReplayEquivalent=false});
            File.WriteAllText(Path.Combine(replayQaRoot,"replay-proof.result.json"),proof);
            replayStage=10;
        }
        return false;
    }
}
