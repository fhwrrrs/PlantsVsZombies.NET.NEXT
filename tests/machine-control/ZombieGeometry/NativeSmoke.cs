using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Test-only native UI entry. Nothing is preplanted, no roster/save/tick edits.
class NativeSmoke:Sexy.Main
{
    readonly Stopwatch clock=Stopwatch.StartNew();
    long next;bool named,started;
    static void Main(string[] args)
    {
        if(args.Length==1&&args[0]=="--rect-tests"){RectAssertions();return;}
        if(args.Length!=1||Directory.Exists(args[0]))throw new Exception("new isolated save required");
        using var g=new NativeSmoke();g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.GetFullPath(args[0])};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("parent pipes required");g.Run();
    }
    static void Click(LawnApp app,int x,int y){var p=app.mScreenScales.InvMapTouch(new CGPoint(x,y));var w=app.mWidgetManager;w.MouseMove((int)p.x,(int)p.y);w.MouseDown((int)p.x,(int)p.y,1);w.MouseUp((int)p.x,(int)p.y,1);}
    static readonly MethodInfo obs=typeof(Zombie).GetMethod("ObserveHorizontalCollision",BindingFlags.Instance|BindingFlags.NonPublic);
    static void RectAssertions(){
        // Separate synthetic unattached real engine objects: only collision
        // value getters, not game initialization or actual gameplay changes.
        var z=(Zombie)System.Runtime.CompilerServices.RuntimeHelpers.GetUninitializedObject(typeof(Zombie));
        z.mZombieType=ZombieType.Normal;z.mZombiePhase=ZombiePhase.ZombieNormal;
        z.mX=500;z.mY=200;z.mWidth=140;z.mZombieRect=new TRect(36,0,42,115);z.mZombieAttackRect=new TRect(50,0,20,115);
        void Test((int,int,int,int) expected){
            var cached=z.cachedZombieRectUpToDate;var v=((int,int,int,int))obs.Invoke(z,null);
            if(cached!=z.cachedZombieRectUpToDate||v!=expected)throw new Exception("uncached/cached observation mismatch");
            var a=z.GetZombieAttackRect();var h=z.GetZombieRect();if(v!=(a.mX,a.mWidth,h.mX,h.mWidth))throw new Exception("native getter mismatch");
        }
        Test((550,20,536,42)); // uncached normal
        z.mZombieRect=new TRect(12,0,62,115);Test((550,20,536,42)); // effective true native cached, not new local rectangle
        z.cachedZombieRectUpToDate=false;z.mMindControlled=true;Test((570,20,566,62)); // reversed
        z.cachedZombieRectUpToDate=false;z.mMindControlled=false;z.mZombieType=ZombieType.Polevaulter;z.mZombiePhase=ZombiePhase.PolevaulterInVault;
        Test((460,100,512,62)); // temporary native jump attack differs from raw local 50/20
        Console.WriteLine("PASS real native synthetic Rect: uncached, cache preservation, reverse and vault override");
    }
    static void CheckNative(Board b){
        foreach(var z in b.mZombies){
            if(!z.mVisible||z.IsDeadOrDying()||!z.IsOnBoard()||z.mPosX<0||z.mPosX>=800||z.mPosY<0||z.mPosY>=600||z.mZombieType!=ZombieType.Normal||!z.cachedZombieRectUpToDate)continue;
            var cache=z.cachedZombieRectUpToDate;
            var g=((int,int,int,int))obs.Invoke(z,null);
            if(z.cachedZombieRectUpToDate!=cache)throw new Exception("observation modified native cache state");
            var a=z.GetZombieAttackRect();var h=z.GetZombieRect(); // cache already populated naturally; no new mutation
            if(g!=(a.mX,a.mWidth,h.mX,h.mWidth))throw new Exception("native horizontal rectangle mismatch");
            Console.WriteLine($"ZGEOMQA {b.mMainCounter} {typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(z)} {z.mZombieAttackRect.mX} {z.mZombieAttackRect.mWidth} {z.mZombieRect.mX} {z.mZombieRect.mWidth} {a.mX} {a.mWidth} {h.mX} {h.mWidth}");
        }
    }
    protected override void Update(GameTime t){
        base.Update(t);if(clock.Elapsed.TotalMinutes>4){Exit();return;}
        var app=GlobalStaticVars.gLawnApp;if(app==null)return;
        if(started&&app.mGameScene==GameScenes.Playing&&app.mBoard is Board b)CheckNative(b);
        if(clock.ElapsedMilliseconds<next)return;next=clock.ElapsedMilliseconds+800;
        if(app.mGameScene==GameScenes.Loading)Click(app,401,437);
        else if(app.mGameScene==GameScenes.Menu&&app.GetDialogCount()!=0&&app.mPlayerInfo==null){if(!named)foreach(char c in "ZGeomQA")app.mWidgetManager.KeyChar(new SexyChar(c));named=true;Click(app,389,380);}
        else if(!started&&app.mGameScene==GameScenes.Menu&&app.GetDialogCount()==0&&app.mPlayerInfo!=null){Click(app,565,89);started=app.mBoard!=null;}
    }
}
