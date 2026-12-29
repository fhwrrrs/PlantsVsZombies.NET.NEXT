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
class BoardKeysLive : Sexy.Main {
    readonly Stopwatch watch=Stopwatch.StartNew();
    long next;
    bool named,opened,seen;
    readonly System.Collections.Generic.HashSet<int> testTicks=new();
    static void Main(string[] args){
        if(args.Length!=1||Directory.Exists(args[0]))throw new Exception("new QA save required");
        using var g=new BoardKeysLive();
        g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.GetFullPath(args[0])};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("parent pipes required");
        g.Run();
    }
    static void Click(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));var m=a.mWidgetManager;m.MouseMove((int)p.x,(int)p.y);m.MouseDown((int)p.x,(int)p.y,1);m.MouseUp((int)p.x,(int)p.y,1);}
    protected override void Update(GameTime t){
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
            var b=a.mBoard;if((Environment.GetEnvironmentVariable("PVZ_BOARD_MOUSE_ROOF_QA")=="1"?!b.StageHasRoof():!b.StageHasFog())||b.mSeedBank.mNumPackets!=10)throw new Exception("wrong native fixture");
            seen=true;Console.WriteLine($"SELECTQA initial {b.mMainCounter} {b.mSunMoney} {b.mPlants.Count} slots {b.mSeedBank.mNumPackets}");
        }
        if(seen&&a.mGameScene==GameScenes.Playing&&a.mBoard!=null){
            int tick=a.mBoard.mMainCounter;var wm=a.mWidgetManager;
            if((tick==10||tick==20||tick==30||tick==40||tick==50)&&testTicks.Add(tick)){
                if(!ReferenceEquals(wm.mFocusWidget,a.mBoard)||!wm.mHasFocus)throw new Exception("QA requires actual board focus");
                // Test-only ordinary widget input. This test never changes simulation.
                int code=tick==20?'X':tick==40?'P':'K';
                bool mouse=Environment.GetEnvironmentVariable("PVZ_BOARD_MOUSE_QA")=="1";
                if(mouse){var b=a.mBoard;
                    if(tick==40)wm.MouseMove(1,1); // no legal lawn position
                    else {int col=tick==50?6:3,row=tick==50?1:0;
                        wm.MouseMove(b.mX+(int)((b.GridToPixelX(col,row)+(tick==50?60:40))*Constants.S),b.mY+(int)((b.GridToPixelY(col,row)+40)*Constants.S));}
                }
                if(tick==30){wm.SetFocus(null);wm.KeyDown((KeyCode)code);wm.KeyUp((KeyCode)code);wm.SetFocus(a.mBoard);}
                else {if(tick==40&&Environment.GetEnvironmentVariable("PVZ_RELOAD_CANCEL_QA")=="1"){wm.KeyDown((KeyCode)'C');wm.KeyUp((KeyCode)'C');}
                    wm.KeyDown((KeyCode)code);wm.KeyDown((KeyCode)code);wm.KeyUp((KeyCode)code);}
                if(mouse)wm.MouseMove(1,1); // move after the edge, cannot substitute frame-time position
                Console.WriteLine($"KEYQA ordinary dispatch tick={tick} code={code} focused={tick!=30}");
            }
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
            a.PreNewGame(Environment.GetEnvironmentVariable("PVZ_BOARD_MOUSE_ROOF_QA")=="1"?GameMode.SurvivalEndlessStage5:GameMode.SurvivalEndlessStage4,false);
        }
    }
}
