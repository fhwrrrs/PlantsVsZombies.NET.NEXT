using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// QA only: actual native menu and normal save API on a fresh temporary profile.
// No production protocol, no arbitrary path commands, no player save access.
class NativeSaveCaptureQa:Sexy.Main {
    const GameMode Mode=GameMode.SurvivalEndlessStage3;
    readonly Stopwatch watch=Stopwatch.StartNew();
    string root;long next,leaveSeen=-1,continueSeen=-1;bool named,ready;int activeCount,leaveCount,continueCount;
    Board lastActive,formedBoard; int previousRound=-1,previousWave=-1;GameScenes previousScene=(GameScenes)(-1);
    static void Main(string[] args){
        if(args.Length!=1 && !(args.Length==2&&args[1]=="--no-ring"))throw new Exception("new disposable profile required");
        string root=Path.GetFullPath(args[0]);
        string temp=Path.GetFullPath(Path.GetTempPath()).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar+"pvz-natural-save-capture-";
        if(!root.StartsWith(temp,StringComparison.Ordinal)||Directory.Exists(root)||File.Exists(root))throw new Exception("fresh dedicated temporary save ring profile required");
        using var g=new NativeSaveCaptureQa{root=root,mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=root}};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartPrivateAvzV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{root}))throw new Exception("private disposable native profile required");
        if(args.Length==1 && !(bool)t.GetMethod("EnablePrivateNativeSaveRingForFixture",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{Mode}))throw new Exception("private ring fixture opt-in required");
        if(!(bool)t.GetMethod("EnablePrivateNaturalRoundCaptureForFixture",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("natural ring fixture opt-in required");
        g.Run();
    }
    static void Click(LawnApp a,int x,int y){var wm=a.mWidgetManager;wm.MouseMove(x,y);wm.MouseDown(x,y,1);wm.MouseUp(x,y,1);}
    static void LogicalClick(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));Click(a,(int)p.x,(int)p.y);}
    static void WidgetClick(LawnApp a,Widget w){var p=w.GetAbsPos();Click(a,(int)p.x+w.mWidth/2,(int)p.y+w.mHeight/2);}
    static object Observe(Board b)=>new {tick=b.mMainCounter,sun=b.mSunMoney,wave=b.mCurrentWave,round=b.mChallenge.mSurvivalStage,
        plants=b.mPlants.Where(p=>!p.mDead&&!p.mSquished).Select(p=>new{type=(int)p.mSeedType,row=p.mRow+1,col=p.mPlantCol+1,hp=p.mPlantHealth}).OrderBy(p=>p.row).ThenBy(p=>p.col).ThenBy(p=>p.type).ToArray()};
    protected override void Update(GameTime t){
        base.Update(t);var a=GlobalStaticVars.gLawnApp;if(a==null)return;
        if(watch.Elapsed.TotalMinutes>45){Exit();return;}
        if(ready&&formedBoard==null&&a.mBoard is Board first&&a.mGameScene==GameScenes.LevelIntro&&a.mSeedChooserScreen!=null)
        {
            if(a.mGameMode!=Mode||first.mChallenge.mSurvivalStage!=0||first.mCurrentWave!=0||!first.StageHasPool())throw new Exception("unexpected first native chooser");
            // A single manufactured but legal mature formation before the first
            // actual chooser; no later writes to plants/health/RNG/waves/timing.
            for(int r=0;r<6;r++)
                for(int c=0;c<8;c++)
                {
                    if(r is 2 or 3)first.AddPlant(c,r,SeedType.Lilypad,SeedType.None);
                    first.AddPlant(c,r,c==7?SeedType.Tallnut:SeedType.Wintermelon,SeedType.None);
                }
            formedBoard=first;Console.WriteLine("RINGQA initial formed "+first.mPlants.Count+" real standard layers (fixture only)");
        }
        if(ready&&a.mBoard is Board b&&ReferenceEquals(b,formedBoard))
        {
            int st=b.mChallenge.mSurvivalStage,w=b.mCurrentWave;
            if(st!=previousRound||w!=previousWave||a.mGameScene!=previousScene)
            {
                Console.WriteLine($"RINGQA LIFE round={st} wave={w} waves={b.mNumWaves} scene={a.mGameScene} tick={b.mMainCounter} flags={b.GetSurvivalFlagsCompleted()} countdown={b.mNextSurvivalStageCounter}");
                previousRound=st;previousWave=w;previousScene=a.mGameScene;
            }
        }
        if(ready&&a.mGameScene==GameScenes.Playing&&a.mBoard!=null&&a.GetDialogCount()==0&&!ReferenceEquals(lastActive,a.mBoard)){
            if(a.mGameMode!=Mode||!a.mBoard.StageHasPool())throw new Exception("wrong native mode");
            lastActive=a.mBoard;activeCount++;Console.WriteLine("RINGQA ACTIVE "+activeCount+" "+JsonSerializer.Serialize(Observe(a.mBoard)));
        }
        if(ready&&a.GetDialog(22) is LawnDialog leave&&leave.mLawnYesButton is {mVisible:true,mDisabled:false} yes){
            if(leaveSeen<0){leaveSeen=watch.ElapsedMilliseconds;Console.WriteLine("RINGQA native leave prompt observed");}
            else if(watch.ElapsedMilliseconds-leaveSeen>=500){WidgetClick(a,yes);leaveSeen=long.MaxValue;leaveCount++;Console.WriteLine("RINGQA native leave clicked "+leaveCount);}
        }else leaveSeen=-1;
        if(ready&&a.GetDialog(37) is LawnDialog cont){
            if(continueSeen<0){continueSeen=watch.ElapsedMilliseconds;continueCount++;if(a.mBoard==null)throw new Exception("continue preview missing");Console.WriteLine("RINGQA LOADED "+continueCount+" "+JsonSerializer.Serialize(Observe(a.mBoard)));}
            else if(watch.ElapsedMilliseconds-continueSeen>=500){var btn=(Widget)cont.GetType().GetField("mContinueButton",BindingFlags.Instance|BindingFlags.Public).GetValue(cont);WidgetClick(a,btn);continueSeen=long.MaxValue;Console.WriteLine("RINGQA native Continue clicked "+continueCount);}
        }else continueSeen=-1;
        if(ready&&a.mGameScene==GameScenes.Menu&&a.mBoard==null&&a.GetDialogCount()==0)return;
        if(ready||watch.ElapsedMilliseconds<next)return;next=watch.ElapsedMilliseconds+400;
        if(a.mGameScene==GameScenes.Loading)LogicalClick(a,401,437);
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null){if(!named)foreach(char c in "RingQA")a.mWidgetManager.KeyChar(new SexyChar(c));named=true;LogicalClick(a,389,380);}
        else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null){
            a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;a.mPlayerInfo.mPurchases[21]=4;for(int i=0;i<10;i++)a.mPlayerInfo.mChallengeRecords[i]=10;a.mGameSelector.SyncProfile(true);
            ready=true;File.WriteAllText(Path.Combine(root,"qa-profile-ready"),"disposable unlocked profile");Console.WriteLine("RINGQA profile ready");
        }
    }
}
