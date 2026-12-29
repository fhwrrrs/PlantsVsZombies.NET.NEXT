using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Diagnostics;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// QA ONLY: fresh synthetic, legally possible formed Pool Normal layout, no
// changes after first actual native chooser. Observe two natural stage starts
// and a real shot in each; no speed/cooldown/health/RNG/wave writes.
class RepeatRounds : Sexy.Main
{
    readonly Stopwatch clock=Stopwatch.StartNew();
    readonly HashSet<Projectile> seen=new();
    long next; bool named,opened,formed;
    int round=-1,wave=-1,secondShot=-1;
    GameScenes lastScene=(GameScenes)(-1);
    int shots;
    Board initial;
    static void Main(string[] args)
    {
        if(args.Length!=1||Directory.Exists(args[0]))throw new Exception("fresh isolated path required");
        string root=Path.GetFullPath(args[0]);
        if(!root.StartsWith(Path.GetFullPath(Path.GetTempPath()).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar+"pvz-repeat-",StringComparison.Ordinal))
            throw new Exception("fresh dedicated temp path only");
        using var g=new RepeatRounds{mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=root}};
        var bridge=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)bridge.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))
            throw new Exception("parent control pipes required");
        g.Run();
    }
    static void Click(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));var m=a.mWidgetManager;m.MouseMove((int)p.x,(int)p.y);m.MouseDown((int)p.x,(int)p.y,1);m.MouseUp((int)p.x,(int)p.y,1);}
    void Form(LawnApp a,Board b)
    {
        if(a.mGameMode!=GameMode.SurvivalNormalStage3||!b.StageHasPool()||b.mCurrentWave!=0||b.mChallenge.mSurvivalStage!=0||a.mGameScene!=GameScenes.LevelIntro)
            throw new Exception("wrong dedicated native intro");
        initial=b;
        // Mature pre-existing standard plants are a manufactured QA
        // precondition, not a normal replay or script operation.
        for(int r=0;r<6;r++)
        {
            bool water=r is 2 or 3;
            for(int c=0;c<9;c++)
            {
                if(water&&c<=7)b.AddPlant(c,r,SeedType.Lilypad,SeedType.None);
                if(c==0&&r==0)b.AddPlant(c,r,SeedType.Cobcannon,SeedType.None);
                else if((r!=0&&c<=1)||c is 2 or 3 or 4)b.AddPlant(c,r,SeedType.Wintermelon,SeedType.None);
                else if(c is 5 or 6)b.AddPlant(c,r,SeedType.Twinsunflower,SeedType.None);
                else if(c==7)b.AddPlant(c,r,SeedType.Tallnut,SeedType.None);
            }
        }
        formed=true;
        Console.WriteLine($"RPTQA formed plants={b.mPlants.Count} round={b.mChallenge.mSurvivalStage} waves={b.mNumWaves} sun={b.mSunMoney}");
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);
        var a=GlobalStaticVars.gLawnApp;if(a==null)return;
        if(clock.Elapsed.TotalMinutes>8){Console.WriteLine("RPTQA timeout");Exit();return;}
        var b=a.mBoard;
        if(opened && !formed && b!=null&&a.mSeedChooserScreen!=null&&a.mGameScene==GameScenes.LevelIntro){Form(a,b);return;}
        if(formed&&b!=null)
        {
            if(!ReferenceEquals(initial,b))throw new Exception("unexpected board replacement");
            int st=b.mChallenge.mSurvivalStage;
            if(st!=round||a.mGameScene!=lastScene||b.mCurrentWave!=wave)
            {
                Console.WriteLine($"RPTQA life round={st} wave={b.mCurrentWave} scene={a.mGameScene} tick={b.mMainCounter} flags={b.GetSurvivalFlagsCompleted()} cobs={b.mPlants.Count(p=>!p.mDead&&p.mSeedType==SeedType.Cobcannon)}");
                round=st;wave=b.mCurrentWave;lastScene=a.mGameScene;
            }
            foreach(var p in b.mProjectiles.Where(p=>!p.mDead&&p.mProjectileType==ProjectileType.Cobbig))
                if(seen.Add(p)){shots++;Console.WriteLine($"RPTQA native-shot round={st} tick={b.mMainCounter} count={shots} row={p.mCobTargetRow+1}");if(st==1)secondShot=b.mMainCounter;}
            seen.RemoveWhere(p=>p.mDead||!b.mProjectiles.Contains(p));
            if(a.mGameScene==GameScenes.ZombiesWon){Console.WriteLine("RPTQA natural-loss");Exit();return;}
            if(secondShot>=0&&st==1&&b.mMainCounter>=secondShot+400){Console.WriteLine($"RPTQA end round={st} wave={b.mCurrentWave} shots={shots} (observation stop, not second-round victory)");Exit();}
            return;
        }
        if(clock.ElapsedMilliseconds<next)return;next=clock.ElapsedMilliseconds+350;
        if(a.mGameScene==GameScenes.Loading)Click(a,401,437);
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null)
        {
            if(!named)foreach(char c in "RepeatQA")a.mWidgetManager.KeyChar(new SexyChar(c));
            named=true;Click(a,389,380);
        }
        else if(!opened&&a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null)
        {
            a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;
            a.mPlayerInfo.mPurchases[(int)StoreItem.STORE_ITEM_PLANT_WINTERMELON]=1;
            a.mPlayerInfo.mPurchases[(int)StoreItem.STORE_ITEM_PLANT_TWINSUNFLOWER]=1;
            a.mPlayerInfo.mPurchases[7]=1;a.mPlayerInfo.mPurchases[21]=4;
            a.WriteCurrentUserConfig();a.KillGameSelector();opened=true;
            a.PreNewGame(GameMode.SurvivalNormalStage3,false);
        }
    }
}
