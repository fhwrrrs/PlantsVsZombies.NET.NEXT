using System;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Text.Json;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// TEST-ONLY deterministic setup, never compiled into the shipping game.
// New disposable player, simulated post-adventure purchases, then ordinary
// seed chooser. Once playing, seed two real cob plants into the fixture and
// initialize a finite sun budget. Native plant updates mature the cobs.
// After setup the driver never changes the board, roster, RNG, clock or cards.
class CobHitDiagnostic : Sexy.Main
{
    readonly Stopwatch clock = Stopwatch.StartNew();
    long next;
    bool named, started, fixtureReady;
    bool fog, fogSpawnReported;
    readonly Dictionary<Plant, PlantState> cobState = new();
    readonly Dictionary<Projectile, int> projectiles = new();
    int projectileId;
    void Observe(Board board)
    {
        foreach (var p in board.mPlants.Where(p => !p.mDead && p.mSeedType == SeedType.Cobcannon))
        {
            if (!cobState.TryGetValue(p, out var previous) || previous != p.mState)
            {
                cobState[p] = p.mState;
                Console.WriteLine($"POOLQA state {p.mRow + 1} {p.mPlantCol + 1} {p.mState} {board.mMainCounter}");
                if (p.mState == PlantState.CobcannonReady)
                    Console.WriteLine($"POOLQA ready {p.mRow + 1} {p.mPlantCol + 1} {board.mMainCounter}");
            }
        }
        foreach (var p in board.mProjectiles.Where(p => p.mProjectileType == ProjectileType.Cobbig))
        {
            if (!projectiles.ContainsKey(p))
            {
                int id = ++projectileId;
                projectiles.Add(p, id);
                Log("native-projectile",new{tick=board.mMainCounter,id=Id(p),row=p.mCobTargetRow+1,x=p.mCobTargetX});
                Console.WriteLine(FormattableString.Invariant($"POOLQA projectile {id} {p.mCobTargetRow + 1} {p.mCobTargetX}"));
            }
        }
        foreach (var p in projectiles.Keys.Where(p => p.mDead || !board.mProjectiles.Contains(p)).ToArray())
        {
            Console.WriteLine($"POOLQA impact {projectiles[p]}"); // removed/dead after actual simulation
            projectiles.Remove(p);
        }
    }

    string logPath;
    bool primary, blankFired, normalCollected;
    int firstCoin;
    static readonly FieldInfo nativeId = typeof(GameObject).GetField("id",BindingFlags.Instance|BindingFlags.NonPublic);
    static int Id(GameObject o) => (int)nativeId.GetValue(o);
    void Log(string phase,object data) => File.AppendAllText(logPath,JsonSerializer.Serialize(new {phase,data})+"\n");
    static object Obj(GameObject o) => o is Coin c
      ? (object)new {cls=o.GetType().FullName,id=Id(o),type=c.mType.ToString(),x=c.mPosX,y=c.mPosY,w=c.mWidth,h=c.mHeight,collected=c.mIsBeingCollected,dead=c.mDead}
      : new {cls=o.GetType().FullName,id=Id(o)};
    static (int X,int Y) Abs(Board b,int x,int y) {
      var p=b.GetAbsPos();return ((int)p.x+x,(int)p.y+y);
    }
    static bool Hit(LawnApp a,Board b,int x,int y,bool touch,out HitResult h) {
      h=default;var p=Abs(b,x,y);var w=a.mWidgetManager;
      if(w.GetWidgetAt(p.X,p.Y)!=b)return false;
      w.MouseMove(p.X,p.Y);b.mMenuButton.Update();b.mStoreButton?.Update();
      b.MouseHitTest(x,y,out h,false,touch);return true;
    }
    // The new helper is internal; inspect exactly the press hit-test used by
    // MouseDownInternal and CobControl without changing product visibility.
    // An absent helper identifies the unmodified baseline instead.
    static readonly MethodInfo pressMethod=typeof(Board).GetMethod("MousePressHitTest",BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,new[]{typeof(int),typeof(int),typeof(HitResult).MakeByRefType(),typeof(bool)},null);
    void RecordPress(string phase,LawnApp a,Board b,int x,int y,bool touch) {
      bool board=Hit(a,b,x,y,false,out var h);var p=Abs(b,x,y);
      if(board&&pressMethod!=null) {
        object[] args={x,y,default(HitResult),touch};
        pressMethod.Invoke(b,args);h=(HitResult)args[2];
      }
      Log(phase,new {tick=b.mMainCounter,x,y,absX=p.X,absY=p.Y,board,touch,pressHelper=pressMethod!=null,cursor=b.mCursorObject.mCursorType.ToString(),hit=h.mObjectType.ToString(),obj=h.mObject is GameObject o?Obj(o):null});
    }
    void RecordHit(string phase,LawnApp a,Board b,int x,int y,bool simulateTouchFlag=false) {
      bool board=Hit(a,b,x,y,simulateTouchFlag,out var h);var p=Abs(b,x,y);
      Log(phase,new {tick=b.mMainCounter,x,y,absX=p.X,absY=p.Y,board,widget=a.mWidgetManager.GetWidgetAt(p.X,p.Y)?.GetType().FullName,cursor=b.mCursorObject.mCursorType.ToString(),hit=h.mObjectType.ToString(),obj=h.mObject is GameObject o?Obj(o):null});
    }
    static void Mouse(LawnApp a,Board b,int x,int y) {
      var p=Abs(b,x,y);var w=a.mWidgetManager;
      w.MouseMove(p.X,p.Y);w.MouseDown(p.X,p.Y,1);w.MouseUp(p.X,p.Y,1);
    }
    static void Touch(LawnApp a,Board b,int x,int y) {
      var p=Abs(b,x,y);var t=new _Touch{location=new CGPoint(p.X,p.Y),previousLocation=new CGPoint(p.X,p.Y),tapCount=1,phase=_Phase.TouchBegan};
      a.TouchBegan(t); t.phase=_Phase.TouchEnded;a.TouchEnded(t);
    }
    static bool Near(int x,int y,int xx,int yy) => (long)(x-xx)*(x-xx)+(long)(y-yy)*(y-yy)<2500;
    static IEnumerable<Plant> Ready(Board b)=>b.mPlants.Where(p=>!p.mDead&&p.mVisible&&p.mSeedType==SeedType.Cobcannon&&p.mState==PlantState.CobcannonReady&&!p.NotOnGround());
    static (int X,int Y)? Source(LawnApp a,Board b,Plant p,int x,int y) {
      foreach(var off in new[]{(40,40),(120,40),(25,20),(55,20),(105,20),(135,20)}) {
        int sx=(int)((b.GridToPixelX(p.mPlantCol,p.mRow)+off.Item1)*Constants.S);
        int sy=(int)((b.GridToPixelY(p.mPlantCol,p.mRow)+off.Item2)*Constants.S);
        if(!Near(x,y,sx,sy)&&Hit(a,b,sx,sy,false,out var h)&&ReferenceEquals(h.mObject,p))return(sx,sy);
      }return null;
    }
    static bool Select(LawnApp a,Board b,Plant p,int x,int y) {
      if(b.mCursorObject.mCursorType==CursorType.CobcannonTarget&&ReferenceEquals(b.mCursorObject.mCobCannonPlantID,p))
        return !Near(x,y,b.mCobCannonMouseX,b.mCobCannonMouseY);
      if(b.mCursorObject.mCursorType!=CursorType.Normal)return false;
      var src=Source(a,b,p,x,y);if(!src.HasValue)return false;
      Mouse(a,b,src.Value.X,src.Value.Y);
      return b.mCursorObject.mCursorType==CursorType.CobcannonTarget&&ReferenceEquals(b.mCursorObject.mCobCannonPlantID,p);
    }
    static bool Point(LawnApp a,Board b,Coin c,out int x,out int y) {
      x=(int)((c.mPosX+c.mWidth/2.0)*Constants.S);y=(int)((c.mPosY+c.mHeight/2.0)*Constants.S);
      return x>=Constants.LAWN_XMIN*Constants.S&&y>=Constants.LAWN_YMIN*Constants.S&&Hit(a,b,x,y,false,out var h)&&ReferenceEquals(h.mObject,c);
    }
    static (int,int)? Blank(LawnApp a,Board b,int x,int y) {
      for(int r=10;r<=180;r+=10)
        foreach(var p in new[]{(x+r,y),(x-r,y),(x,y+r),(x,y-r),(x+r,y+r),(x-r,y-r)}) {
          int gx=b.PixelToGridX((int)(p.Item1*Constants.IS),(int)(p.Item2*Constants.IS));
          int gy=b.PixelToGridY((int)(p.Item1*Constants.IS)-47,(int)(p.Item2*Constants.IS));
          if(gx>=0&&gx<9&&gy>=0&&gy<6&&!Near(p.Item1,p.Item2,b.mCobCannonMouseX,b.mCobCannonMouseY)&&Hit(a,b,p.Item1,p.Item2,false,out var h)&&h.mObjectType==GameObjectType.None)return p;
        }return null;
    }
    void Action(string phase,Board b,Plant p,Coin c,int x,int y)
      =>Log(phase,new{tick=b.mMainCounter,x,y,cursor=b.mCursorObject.mCursorType.ToString(),source=p==null?null:(object)new{id=Id(p),row=p.mRow+1,col=p.mPlantCol+1,state=p.mState.ToString(),targetX=p.mTargetX,targetY=p.mTargetY},coin=c==null?null:Obj(c),sun=b.mSunMoney});
    static IEnumerable<Coin> NativeDrops(Board b)=>b.mCoins.Where(c=>!c.mDead&&!c.mIsBeingCollected&&c.mVisible&&(c.mType==CoinType.Sun||c.mType==CoinType.Smallsun||c.mType==CoinType.Silver||c.mType==CoinType.Gold||c.mType==CoinType.Diamond));
    void Diagnose(LawnApp a,Board b) {
      if(!primary&&Ready(b).Count()>=2&&b.mCursorObject.mCursorType==CursorType.Normal) {
        foreach(var coin in NativeDrops(b).ToArray()) {
          if(!Point(a,b,coin,out int x,out int y))continue;
          var p=Ready(b).FirstOrDefault(c=>Source(a,b,c,x,y).HasValue);
          if(p==null||Ready(b).Count(c=>Source(a,b,c,x,y).HasValue)<2)continue;
          firstCoin=Id(coin);
          RecordHit("normal-mouse-hit",a,b,x,y);
          RecordPress("normal-mouse-press-hit",a,b,x,y,false);
          if(!Select(a,b,p,x,y))throw new Exception("Selection failed");
          RecordHit("selected-mouse-hit",a,b,x,y); // public hover remains unchanged
          RecordPress("selected-mouse-press-hit",a,b,x,y,false);
          Mouse(a,b,x,y);Action("selected-mouse-click",b,p,coin,x,y);
          // Same native coin and same tick/point; no simulation step or reset.
          var q=Ready(b).FirstOrDefault(c=>ReferenceEquals(b.mCursorObject.mCobCannonPlantID,c))??Ready(b).FirstOrDefault(c=>Source(a,b,c,x,y).HasValue);
          if(q==null||!Select(a,b,q,x,y))throw new Exception("No cannon for touch");
          RecordPress("selected-touch-dispatch-hit",a,b,x,y,true); // actual touch-press dispatch
          RecordHit("selected-touch-explicit-hit",a,b,x,y,true); // comparison only
          Touch(a,b,x,y);Action("selected-touch-click",b,q,coin,x,y);
          var r=Ready(b).FirstOrDefault(c=>ReferenceEquals(b.mCursorObject.mCobCannonPlantID,c))??Ready(b).FirstOrDefault(c=>Source(a,b,c,x,y).HasValue);
          if(r==null||!Select(a,b,r,x,y))throw new Exception("No cannon for blank");
          var target=Blank(a,b,x,y)??throw new Exception("No nearby none hit");
          RecordHit("nearby-none-hit",a,b,target.Item1,target.Item2);
          RecordPress("nearby-none-press-hit",a,b,target.Item1,target.Item2,false);
          Mouse(a,b,target.Item1,target.Item2);Action("nearby-none-click",b,r,null,target.Item1,target.Item2);
          primary=true;blankFired=r.mState==PlantState.CobcannonFiring;return;
        }
      }
      if(primary&&!normalCollected&&b.mCursorObject.mCursorType==CursorType.Normal)
        foreach(var coin in NativeDrops(b).Where(c=>Id(c)!=firstCoin).ToArray()) {
          if(!Point(a,b,coin,out int x,out int y))continue;
          RecordHit("normal-click-control-hit",a,b,x,y);
          RecordPress("normal-click-control-press-hit",a,b,x,y,false);
          Mouse(a,b,x,y);Action("normal-click-control",b,null,coin,x,y);
          normalCollected=coin.mIsBeingCollected;
          if(normalCollected)Log("complete",new{primary,blankFired,normalCollected});
          return;
        }
    }

    static void Main(string[] args)
    {
        if (args.Length != 3 || (args[1] != "--isolated-pool-fixture" && args[1] != "--isolated-fog-fixture") || Directory.Exists(args[0]) || File.Exists(args[2]))
            throw new Exception("Supply a NEW disposable save path and --isolated-pool-fixture or --isolated-fog-fixture");
        using var game = new CobHitDiagnostic { fog = args[1] == "--isolated-fog-fixture", logPath = Path.GetFullPath(args[2]) };
        game.mGameConfig = new LawnGameConfig { mIronpythonEnabled = false, mStoragePath = Path.GetFullPath(args[0]) };
        var t = typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge", true);
        if (!(bool)t.GetMethod("StartV2", BindingFlags.Static | BindingFlags.NonPublic).Invoke(null,null))
            throw new Exception("Run with parent stdin/stdout pipes");
        game.Run();
    }
    void Click(LawnApp app, int x, int y)
    {
        var p = app.mScreenScales.InvMapTouch(new CGPoint(x,y)); var w = app.mWidgetManager;
        w.MouseMove((int)p.x,(int)p.y); w.MouseDown((int)p.x,(int)p.y,1); w.MouseUp((int)p.x,(int)p.y,1);
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);
        if(clock.Elapsed.TotalMinutes > 6) { Exit(); return; }
        var app = GlobalStaticVars.gLawnApp;
        if(app == null) return;
        if (fixtureReady && app.mGameScene == GameScenes.Playing && app.mBoard != null)
        {
            if (!fog) { Observe(app.mBoard); Diagnose(app,app.mBoard); }
            else if (!fogSpawnReported && app.mBoard.mCurrentWave >= 1)
            {
                int count = app.mBoard.mZombies.Count(z=>!z.mDead && z.mFromWave == 0);
                if (count > 0)
                {
                    // Test-only evidence of actual native enemy existence; no enemy
                    // positions or identity are passed to the production API.
                    Console.WriteLine($"FOGQA spawn {app.mBoard.mMainCounter} {count}");
                    fogSpawnReported = true;
                }
            }
        }
        if(started && !fixtureReady && app.mGameScene == GameScenes.Playing)
        {
            var b = app.mBoard;
            if (fog)
            {
                if (app.mGameMode != GameMode.SurvivalEndlessStage4 || !b.StageHasPool() ||
                    !b.StageIsNight() || !b.StageHasFog())
                    throw new Exception("Wrong fog fixture mode");
                // Do not seed plants, sun, enemy state or timing in this fixture.
                // The native level start is the entire board setup.
                fixtureReady = true;
                Console.WriteLine($"FOGQA initial {b.mMainCounter} {b.mSunMoney} {b.mPlants.Count}");
                return;
            }
            if (app.mGameMode != GameMode.SurvivalEndlessStage3 || !b.StageHasPool() || b.StageIsNight())
                throw new Exception("Wrong pool fixture mode");
            b.mSunMoney = 1500;
            b.AddPlant(2, 0, SeedType.Cobcannon, SeedType.None);
            b.AddPlant(2, 4, SeedType.Cobcannon, SeedType.None);
            fixtureReady = true;
            Console.Error.WriteLine("POOL TEST FIXTURE: natural simulation, initial sun 1500, two seeded cobs R1C3/R5C3; no clock or combat state edits thereafter");
            return;
        }
        if(clock.ElapsedMilliseconds < next) return;
        next = clock.ElapsedMilliseconds + 800;
        if(app.mGameScene == GameScenes.Loading) Click(app,401,437);
        else if(app.mGameScene == GameScenes.Menu && app.GetDialogCount() != 0 && app.mPlayerInfo == null)
        {
            if(!named) foreach(char c in (fog ? "FogQA" : "PoolQA")) app.mWidgetManager.KeyChar(new SexyChar(c));
            named = true;
            Click(app,389,380);
        }
        else if(!started && app.mGameScene == GameScenes.Menu && app.GetDialogCount() == 0 && app.mPlayerInfo != null)
        {
            // This is the synthetic precondition, not a script operation. Keep the
            // deliberately unpurchased upgrades locked to exercise rejection.
            app.mPlayerInfo.mFinishedAdventure = 1;
            app.mPlayerInfo.mHasUnlockedSurvivalMode = true;
            app.mPlayerInfo.mPurchases[7] = 1; // Cob cannon
            app.mPlayerInfo.mPurchases[8] = 1; // Imitater
            app.mPlayerInfo.mPurchases[21] = 3;
            app.KillGameSelector();
            started = true;
            app.PreNewGame(fog ? GameMode.SurvivalEndlessStage4 : GameMode.SurvivalEndlessStage3, false);
        }
    }
}
