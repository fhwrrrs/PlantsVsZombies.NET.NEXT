using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Synthetic preconditions ONLY before first spawn of this disposable pool QA.
// Native wave generation + regular choose/start; no enemy insertion or later
// board, resource, clock/state changes. Native fields observed for comparison.
class NativeHealth : Sexy.Main
{
    readonly Stopwatch clock=Stopwatch.StartNew();
    bool named,started,prepared,chooserReady;
    long next;
    static readonly PropertyInfo Id=typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic);
    static bool Helm(ZombieType t)=>t is ZombieType.TrafficCone or ZombieType.Pail or ZombieType.Football;
    static bool Shield(ZombieType t)=>t is ZombieType.Door or ZombieType.Newspaper;
    static void Main(string[] args)
    {
        if(args.Length!=2||args[1]!="--isolated-pool-fixture"||Directory.Exists(args[0]))
            throw new Exception("new isolated test root only");
        string root=Path.GetFullPath(args[0]);
        string prefix=Path.TrimEndingDirectorySeparator(Path.GetFullPath(Path.GetTempPath()))+Path.DirectorySeparatorChar;
        if(!root.StartsWith(prefix+"pvz-entityhp-",StringComparison.Ordinal)||Path.GetFileName(root)!="saves")
            throw new Exception("new dedicated temporary QA saves only");
        using var game=new NativeHealth{mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=root}};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("parent pipes required");
        game.Run();
    }
    static void Click(LawnApp app,int x,int y)
    {
        var p=app.mScreenScales.InvMapTouch(new CGPoint(x,y));var w=app.mWidgetManager;
        w.MouseMove((int)p.x,(int)p.y);w.MouseDown((int)p.x,(int)p.y,1);w.MouseUp((int)p.x,(int)p.y,1);
    }
    static void Prepare(Board b)
    {
        if(!b.StageHasPool()||b.StageIsNight()||b.mCurrentWave!=0||b.mZombies.Any(z=>!z.mDead&&z.mFromWave>=0))
            throw new Exception("fixture must precede ordinary combat");
        b.mSunMoney=1500;
        b.AddPlant(2,0,SeedType.Cobcannon,SeedType.None);
        b.AddPlant(2,4,SeedType.Cobcannon,SeedType.None);
        b.mChallenge.mSurvivalStage=99;
        int seed;
        for(seed=1;seed<=512;seed++){
            b.mBoardRandSeed=seed;Array.Clear(b.mZombieAllowed);b.mChallenge.InitZombieWavesSurvival();
            var allowed=Enumerable.Range(0,b.mZombieAllowed.Length).Where(i=>b.mZombieAllowed[i]).Select(i=>(ZombieType)i).ToArray();
            if(!allowed.Any(Helm)||!allowed.Any(Shield))continue;
            b.InitZombieWaves();
            var actual=Enumerable.Range(0,GameConstants.MAX_ZOMBIES_IN_WAVE)
                .Select(i=>b.mZombiesInWave[19,i]).TakeWhile(z=>z!=ZombieType.Invalid).ToArray();
            if(actual.Any(Helm)&&actual.Any(Shield))break;
        }
        if(seed>512||b.mNumWaves!=20)throw new Exception("no eligible native generated armor fixture");
        b.mCurrentWave=19;b.mTotalSpawnedWaves=19;b.mZombieCountDownStart=b.mZombieCountDown=160;
        Console.WriteLine($"HPQA INIT {b.mBoardRandSeed} {b.mCurrentWave} {b.mMainCounter}");
    }
    static int last=-1;
    static void Observe(Board b)
    {
        if(b.mMainCounter==last)return;last=b.mMainCounter;
        foreach(var p in b.mPlants)
            if(!p.mDead&&!p.mSquished&&p.mVisible&&p.mPlantHealth>0&&p.mSeedType is SeedType.Cobcannon or SeedType.Sunflower)
                Console.WriteLine($"HPQA P {b.mMainCounter} {Id.GetValue(p)} {p.mPlantHealth} {p.mPlantMaxHealth}");
        foreach(var z in b.mZombies)
            if(z.mVisible&&!z.IsDeadOrDying()&&z.mBodyHealth>0&&z.IsOnBoard()&&z.mPosX>=0&&z.mPosX<800&&z.mPosY>=0&&z.mPosY<600&&
                (Helm(z.mZombieType)||Shield(z.mZombieType)||z.mZombieType==ZombieType.Normal))
                Console.WriteLine($"HPQA Z {b.mMainCounter} {Id.GetValue(z)} {z.mBodyHealth} {z.mHelmHealth} {z.mShieldHealth} {(int)z.mHelmType} {(int)z.mShieldType}");
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);if(clock.Elapsed.TotalMinutes>4){Exit();return;}
        var a=GlobalStaticVars.gLawnApp;if(a==null)return;
        if(!chooserReady&&a.mGameScene==GameScenes.LevelIntro&&a.mSeedChooserScreen!=null){
            Console.WriteLine("HPQA_CHOOSER_READY");Console.Out.Flush();chooserReady=true;
        }
        if(started&&a.mGameScene==GameScenes.Playing&&a.mBoard!=null){
            if(!prepared){Prepare(a.mBoard);prepared=true;}
            Observe(a.mBoard);return;
        }
        if(clock.ElapsedMilliseconds<next)return;next=clock.ElapsedMilliseconds+400;
        if(a.mGameScene==GameScenes.Loading)Click(a,401,437);
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null){
            if(!named)foreach(char c in "HealthQA")a.mWidgetManager.KeyChar(new SexyChar(c));named=true;Click(a,389,380);
        }
        else if(!started&&a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null){
            a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;
            a.mPlayerInfo.mPurchases[7]=1;a.mPlayerInfo.mPurchases[8]=1;a.mPlayerInfo.mPurchases[21]=3;
            a.KillGameSelector();started=true;a.PreNewGame(GameMode.SurvivalEndlessStage3,false);
        }
        else if(started&&a.mGameScene==GameScenes.LevelIntro&&a.GetDialog(16) is LawnDialog info&&info.mDialogLines=="Grayed out plants are not recommended!")
            info.KeyDown(KeyCode.Return);
    }
}
