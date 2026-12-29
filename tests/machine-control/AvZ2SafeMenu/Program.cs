using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Disposable profile setup only. All production mode/leave navigation uses
// actual visible UI through the ordinary native host; only this QA driver
// plays the human's native confirmation after it has remained open.
class SafeMenuLive:Sexy.Main {
    readonly Stopwatch watch=Stopwatch.StartNew();
    long next,leaveSeen=-1;bool named,ready,seen,confirmed,returned;
    static void Main(string[] args){
        if(args.Length!=1||Directory.Exists(args[0]))throw new Exception("new disposable profile required");
        using var g=new SafeMenuLive();
        g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.GetFullPath(args[0])};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("parent pipes required");
        g.Run();
    }
    static void Click(LawnApp a,int x,int y){var wm=a.mWidgetManager;wm.MouseMove(x,y);wm.MouseDown(x,y,1);wm.MouseUp(x,y,1);}
    static void LogicalClick(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));Click(a,(int)p.x,(int)p.y);}
    protected override void Update(GameTime t){
        base.Update(t);var a=GlobalStaticVars.gLawnApp;
        if(a==null)return;if(watch.Elapsed.TotalMinutes>3){Exit();return;}
        if(ready&&a.mGameScene==GameScenes.Playing&&!seen){
            if(a.mGameMode!=GameMode.SurvivalEndlessStage3||!a.mBoard.StageHasPool())throw new Exception("wrong native selected mode");
            seen=true;Console.WriteLine($"MENUQA native board active mode={a.mGameMode} tick={a.mBoard.mMainCounter}");
        }
        if(seen&&!confirmed&&a.GetDialog(22) is LawnDialog leave&&leave.mLawnYesButton is {mVisible:true,mDisabled:false} yes){
            if(leaveSeen<0){leaveSeen=watch.ElapsedMilliseconds;Console.WriteLine("MENUQA leave confirmation observed; waiting without input");}
            else if(watch.ElapsedMilliseconds-leaveSeen>=800&&Environment.GetEnvironmentVariable("PVZ_MENU_HUMAN_QA")=="1"){
                var p=yes.GetAbsPos();Click(a,(int)p.x+yes.mWidth/2,(int)p.y+yes.mHeight/2);
                confirmed=true;Console.WriteLine("MENUQA disposable human acceptance through visible Yes button");
            }
        }
        if(confirmed&&!returned&&a.mGameScene==GameScenes.Menu&&a.mBoard==null){returned=true;Console.WriteLine("MENUQA native main menu reached after explicit QA human choice");}
        if(ready||watch.ElapsedMilliseconds<next)return;next=watch.ElapsedMilliseconds+400;
        if(a.mGameScene==GameScenes.Loading)LogicalClick(a,401,437);
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null){
            if(!named)foreach(char c in "MenuQA")a.mWidgetManager.KeyChar(new SexyChar(c));named=true;LogicalClick(a,389,380);
        }else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null){
            // Test-only ordinary unlocked profile, before any mode is selected.
            a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;
            a.mPlayerInfo.mPurchases[21]=4; for(int i=0;i<10;i++)a.mPlayerInfo.mChallengeRecords[i]=10;
            a.mGameSelector.SyncProfile(true);
            ready=true;File.WriteAllText(Path.Combine(mGameConfig.mStoragePath,"qa-profile-ready"),"disposable unlocked profile");
            Console.WriteLine("MENUQA profile ready, awaiting normal native UI clicks");
        }
    }
}
