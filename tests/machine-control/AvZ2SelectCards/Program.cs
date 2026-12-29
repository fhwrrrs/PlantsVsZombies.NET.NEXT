using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Only a new disposable QA profile's unlocks/purchases are initialized.
// Once the normal fog mode is opened this driver never alters combat,
// card selection, hidden waves, RNG, cooldowns, sun, or clock.
class SelectCardsLive : Sexy.Main {
    readonly Stopwatch watch=Stopwatch.StartNew();
    long next;
    bool named,opened,seen,adapterReported;
    string exitMarker;
    static void Main(string[] args){
        if(args.Length!=1||Directory.Exists(args[0]))throw new Exception("new QA save required");
        using var g=new SelectCardsLive();
        g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.GetFullPath(args[0])};
        if(Environment.GetEnvironmentVariable("PVZ_SELECT_QA_GRACEFUL_EXIT")=="1")
            g.exitMarker=Path.Combine(Path.GetFullPath(args[0]),"select-qa-exit.request");
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("parent pipes required");
        g.Run();
    }
    static void Click(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));var m=a.mWidgetManager;m.MouseMove((int)p.x,(int)p.y);m.MouseDown((int)p.x,(int)p.y,1);m.MouseUp((int)p.x,(int)p.y,1);}
    protected override void Draw(GameTime t){
        base.Draw(t);
        if(!adapterReported){
            adapterReported=true;
            Console.WriteLine($"SELECTQA managed graphics device adapter={GraphicsDevice.Adapter.Description} backbuffer={GraphicsDevice.PresentationParameters.BackBufferWidth}x{GraphicsDevice.PresentationParameters.BackBufferHeight}");
            Console.Out.Flush();
        }
    }
    protected override void Update(GameTime t){
        if(exitMarker!=null&&File.Exists(exitMarker)){Console.WriteLine("SELECTQA graceful exit requested");Console.Out.Flush();Exit();return;}
        base.Update(t);var a=GlobalStaticVars.gLawnApp;
        if(a==null)return;
        if(watch.Elapsed.TotalMinutes>3){Exit();return;}
        if(opened&&a.mGameScene==GameScenes.LevelIntro&&a.GetDialogCount()==1&&
            Environment.GetEnvironmentVariable("PVZ_DSL_CHOOSER_QA")=="1"&&watch.ElapsedMilliseconds>next)
        {
            foreach(int id in new[]{16,28})if(a.GetDialog(id) is LawnDialog d&&d.mLawnYesButton is {mVisible:true,mDisabled:false} yes)
            {
                var p=yes.GetAbsPos();var wm=a.mWidgetManager;
                int x=(int)p.x+yes.mWidth/2,y=(int)p.y+yes.mHeight/2;
                wm.MouseMove(x,y);wm.MouseDown(x,y,1);wm.MouseUp(x,y,1);
                Console.WriteLine($"SELECTQA ordinary warning acknowledged {id}");next=watch.ElapsedMilliseconds+300;return;
            }
        }
        if(opened&&a.mGameScene==GameScenes.Playing&&!seen){
            var b=a.mBoard;if(!b.StageHasFog()||b.mSeedBank.mNumPackets!=10)throw new Exception("wrong native fixture");
            seen=true;Console.WriteLine($"SELECTQA initial {b.mMainCounter} {b.mSunMoney} {b.mPlants.Count} slots {b.mSeedBank.mNumPackets}");
        }
        if(opened||watch.ElapsedMilliseconds<next)return;next=watch.ElapsedMilliseconds+400;
        if(a.mGameScene==GameScenes.Loading)Click(a,401,437);
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null){
            if(!named)foreach(char c in "CardsQA")a.mWidgetManager.KeyChar(new SexyChar(c));named=true;Click(a,389,380);
        }else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null){
            a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;
            a.mPlayerInfo.mPurchases[8]=1; // imitater
            a.mPlayerInfo.mPurchases[21]=4; // ten slots
            a.KillGameSelector();opened=true;
            a.PreNewGame(GameMode.SurvivalEndlessStage4,false);
        }
    }
}
