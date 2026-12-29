using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Test-only UI entry and final reward-click observer. This driver never preplants,
// sets profile progress, manipulates seed/RNG/timers, or creates/changes enemies.
// During combat the parent's ordinary stdio control performs every action.
class AdventureClear : Sexy.Main
{
    readonly Stopwatch clock=Stopwatch.StartNew();
    long next, awardNext;
    bool named,started,awardAnnounced,awardClicked,finished;
    static void Main(string[] args)
    {
        if(args.Length!=1||Directory.Exists(args[0]))throw new Exception("Supply a NEW disposable save path");
        using var game=new AdventureClear();
        game.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.GetFullPath(args[0])};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))
            throw new Exception("Use parent stdin/stdout pipes");
        game.Run();
    }
    void Click(LawnApp app,int x,int y)
    {
        var p=app.mScreenScales.InvMapTouch(new CGPoint(x,y));var w=app.mWidgetManager;
        w.MouseMove((int)p.x,(int)p.y);w.MouseDown((int)p.x,(int)p.y,1);w.MouseUp((int)p.x,(int)p.y,1);
    }
    void ObserveVictory(LawnApp app)
    {
        if(finished)return;
        if(app.mGameScene==GameScenes.ZombiesWon)
        {
            Console.WriteLine("ADVENTUREQA LOST");
            finished=true;return;
        }
        if(app.mGameScene==GameScenes.Award)
        {
            var player=app.mPlayerInfo;
            int level=player?.GetLevel()??0;
            bool seed=player!=null&&app.HasSeedType(SeedType.Sunflower);
            Console.WriteLine($"ADVENTUREQA AWARD_SCREEN level={level} sunflower={seed} nativeAwardClick={awardClicked}");
            finished=true;return;
        }
        if(app.mGameScene!=GameScenes.Playing||app.mBoard is not Board b||b.mLevel!=1)return;
        var prize=b.mCoins.FirstOrDefault(c=>!c.mDead&&c.mVisible&&c.mType==CoinType.FinalSeedPacket);
        if(prize==null)return;
        if(!awardAnnounced)
        {
            var kind=prize.GetFinalSeedPacketType();
            Console.WriteLine($"ADVENTUREQA REWARD_VISIBLE seed={kind} tick={b.mMainCounter} waves={b.mCurrentWave}/{b.mNumWaves} awardGate={b.HasLevelAwardDropped()}");
            awardAnnounced=true;
        }
        if(prize.mIsBeingCollected)
        {
            if(!awardClicked)Console.WriteLine($"ADVENTUREQA NATIVE_REWARD_COLLECTING tick={b.mMainCounter}");
            awardClicked=true;return;
        }
        if(clock.ElapsedMilliseconds<awardNext)return;
        awardNext=clock.ElapsedMilliseconds+150;
        if(app.GetDialogCount()!=0||b.mCursorObject?.mCursorType!=CursorType.Normal)return;
        // Use actual ordinary board coordinates, identical to GameBridge coin input.
        // No direct Collect()/FadeOutLevel()/SetLevel() is used.
        var pos=b.GetAbsPos();var wm=app.mWidgetManager;
        int x=(int)((prize.mPosX+prize.mWidth/2)*Constants.S);
        int y=(int)((prize.mPosY+prize.mHeight/2)*Constants.S);
        int ax=(int)pos.x+x,ay=(int)pos.y+y;
        if(wm.GetWidgetAt(ax,ay)!=b)return;
        wm.MouseMove(ax,ay);
        b.mMenuButton.Update();b.mStoreButton?.Update();
        b.MouseHitTest(x,y,out var hit,false);
        if(!ReferenceEquals(hit.mObject,prize))return;
        wm.MouseDown(ax,ay,1);wm.MouseUp(ax,ay,1);
        Console.WriteLine($"ADVENTUREQA REWARD_CLICK tick={b.mMainCounter} accepted={prize.mIsBeingCollected}");
        if(prize.mIsBeingCollected)awardClicked=true;
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);
        if(clock.Elapsed.TotalMinutes>5){Console.WriteLine("ADVENTUREQA TIME_LIMIT");Exit();return;}
        var app=GlobalStaticVars.gLawnApp;if(app==null)return;
        if(started)ObserveVictory(app);
        if(clock.ElapsedMilliseconds<next)return;
        next=clock.ElapsedMilliseconds+800;
        if(app.mGameScene==GameScenes.Loading)Click(app,401,437);
        else if(app.mGameScene==GameScenes.Menu&&app.GetDialogCount()!=0&&app.mPlayerInfo==null)
        {
            if(!named)foreach(char c in "FullAdventureQA")app.mWidgetManager.KeyChar(new SexyChar(c));
            named=true;Click(app,389,380);
        }
        else if(!started&&app.mGameScene==GameScenes.Menu&&app.GetDialogCount()==0&&app.mPlayerInfo!=null)
        {Click(app,565,89);started=app.mBoard!=null;}
    }
}
