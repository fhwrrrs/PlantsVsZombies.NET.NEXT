using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Diagnostics;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// QA-only, not referenced by the game.  The generator can ONLY create a new
// disposable checkpoint; player mode ONLY loads its copy, then observes.
class LatePool : Sexy.Main {
  bool make,named,opened,planted,written,loaded;
  string kind,root; long next;
  int pickedSeed=-1, previous=-1, peak=0, projectileCount=0, hits=0;
  readonly HashSet<Projectile> seen=new();
  readonly HashSet<Zombie> seenZ=new();
  readonly Stopwatch watch=Stopwatch.StartNew();
  static readonly (int,int)[] cells={(1,5),(2,5),(3,1),(4,1),(3,3),(4,3),(3,5),(4,5),(3,7),(4,7),(5,5),(6,5)};
  static void Main(string[] args){
    if(args.Length!=3||!(args[0]=="create"||args[0]=="play")||!(args[1]=="slow"||args[1]=="variable"||args[1]=="top"||args[1]=="fast"))throw new ArgumentException();
    var root=Path.GetFullPath(args[2]); var prefix=Path.TrimEndingDirectorySeparator(Path.GetFullPath(Path.GetTempPath()))+Path.DirectorySeparatorChar;
    if(!root.StartsWith(prefix+"pvz-wave2000-",StringComparison.Ordinal)||Path.GetFileName(root)!="isolated")throw new ArgumentException("fresh QA temp root only");
    bool make=args[0]=="create";
    if(make ? Directory.Exists(root) : !File.Exists(Path.Combine(root,"qa-generated-checkpoint-"+args[1])))throw new Exception("missing/invalid dedicated save");
    using var g=new LatePool{make=make,kind=args[1],root=root};
    g.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=root};
    var br=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
    if(!(bool)br.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("parent pipes required");
    g.Run();
  }
  static string Classify(bool[] a){
    if(a[32]&&a[23])return "slow";
    if(a[32]&&!a[23]&&!(a[12]&&(a[7]||a[4])))return "variable";
    if(!a[32]&&!a[23]&&a[12]&&(a[7]||a[4]))return "fast";
    if(!a[32]&&!a[23]&&!a[7]&&!a[4]&&!a[12])return "top";
    return "other";
  }
  static void Click(LawnApp a,int x,int y){var p=a.mScreenScales.InvMapTouch(new CGPoint(x,y));var m=a.mWidgetManager;m.MouseMove((int)p.x,(int)p.y);m.MouseDown((int)p.x,(int)p.y,1);m.MouseUp((int)p.x,(int)p.y,1);}
  static string Roster(Board b)=>string.Join(",", Enumerable.Range(0,b.mZombieAllowed.Length).Where(i=>b.mZombieAllowed[i]).Select(i=>$"{i}:{(ZombieType)i}"));
  static string Types(IEnumerable<Zombie> z)=>string.Join(",",z.GroupBy(x=>x.mZombieType).OrderBy(x=>(int)x.Key).Select(x=>$"{x.Key}:{x.Count()}"));
  void Generate(LawnApp a,Board b){
    if(written)return;
    if(!planted){
      if(b.mCurrentWave!=0||!b.StageHasPool()||b.StageIsNight())throw new Exception("not a fresh white pool");
      foreach(var (r,c) in cells){
        if(r==3||r==4){b.AddPlant(c-1,r-1,SeedType.Lilypad,SeedType.None);b.AddPlant(c,r-1,SeedType.Lilypad,SeedType.None);}
        b.AddPlant(c-1,r-1,SeedType.Cobcannon,SeedType.None);
      }
      planted=true;return;
    }
    var guns=b.mPlants.Where(p=>!p.mDead&&p.mSeedType==SeedType.Cobcannon).ToArray();
    if(guns.Length!=12)throw new Exception("formation changed");
    if(guns.Any(p=>p.mState!=PlantState.CobcannonReady))return;
    if(b.mCurrentWave!=0||b.mZombies.Any(z=>!z.mDead))throw new Exception("early wave before fixture can mature");
    // Only when manufacturing an explicitly synthetic save, not a live game.
    // Pick an engine-generated roster; never insert an enemy or hand-set allowed bits.
    b.mChallenge.mSurvivalStage=99;
    for(int i=1;i<=512;i++){
      b.mBoardRandSeed=i;Array.Clear(b.mZombieAllowed);b.mChallenge.InitZombieWavesSurvival();
      if(Classify(b.mZombieAllowed)==kind){pickedSeed=i;break;}
    }
    if(pickedSeed<0)throw new Exception("no eligible roster");
    b.InitZombieWaves();
    if(Classify(b.mZombieAllowed)!=kind||b.mNumWaves!=20)throw new Exception("native regeneration mismatch");
    // 99 earlier 20-wave rounds, and 19 waves of this round, already elapsed.
    // Natural refresh warning will be raised by the game after load. No live
    // health/resource/cooldown modifications; the twelve cobs matured normally.
    b.mCurrentWave=19;b.mTotalSpawnedWaves=19;b.mZombieCountDownStart=b.mZombieCountDown=160;
    if(b.GetSurvivalFlagsCompleted()!=199)throw new Exception("wrong flags");
    a.WriteCurrentUserConfig();
    var slot=$"docs/userdata/game{a.mPlayerInfo.mId}_{(int)a.mGameMode}.dat";
    b.SaveGame(slot);
    if(!File.Exists(Path.Combine(a.applicationStoragePath,slot)))throw new IOException("no native save");
    File.WriteAllText(Path.Combine(root,"qa-generated-checkpoint-"+kind),"isolated QA save; synthetic initial state, not player progress.");
    Console.WriteLine($"LATEQA CREATED category={kind} seed={pickedSeed} ready={guns.Length} stage=99 current=19 flags={b.GetSurvivalFlagsCompleted()} sun={b.mSunMoney} roster={Roster(b)} native={slot}");
    written=true;Exit();
  }
  void Observe(LawnApp a,Board b){
    if(b==null)return;
    if(!loaded){
      if(a.GetDialog(37) is LawnDialog cont){
        if(b.mCurrentWave!=19||b.mChallenge.mSurvivalStage!=99||Classify(b.mZombieAllowed)!=kind||b.mPlants.Count(p=>!p.mDead&&p.mSeedType==SeedType.Cobcannon&&p.mState==PlantState.CobcannonReady)!=12)throw new Exception("reloaded slot disagrees");
        Console.WriteLine($"LATEQA RELOADED {kind} flags={b.GetSurvivalFlagsCompleted()} tick={b.mMainCounter} slots={b.mSeedBank.mNumPackets} seed={b.mBoardRandSeed} roster={Roster(b)}");
        loaded=true;cont.ButtonDepress(0);
      }return;
    }
    var alive=b.mZombies.Where(z=>!z.mDead&&!z.IsDeadOrDying()).ToArray();peak=Math.Max(peak,alive.Length);
    foreach(var z in alive)seenZ.Add(z);
    // Independently record body HP of ordinary, on-screen giga giants only.
    // Enabled solely in a disposable QA observer, not in the production SDK.
    if(Environment.GetEnvironmentVariable("PVZ_LATE_GIGA_QA")=="1"){
      var visible=alive.Where(z=>(int)z.mZombieType==32&&z.mVisible&&z.mBodyHealth>0&&z.IsOnBoard()&&
        z.mRow>=0&&z.mRow<6&&z.mPosX>=0&&z.mPosX<800&&z.mPosY>=0&&z.mPosY<600&&
        z.mZombieHeight!=ZombieHeight.DraggedUnder&&z.mZombieHeight!=ZombieHeight.GettingBungeeDropped).ToArray();
      if(visible.Length>0)Console.WriteLine($"LATEQA GIGAH {b.mMainCounter} {string.Join(' ',Enumerable.Range(0,6).Select(row=>visible.Where(z=>z.mRow==row).Sum(z=>(long)z.mBodyHealth)))}");
    }
    if(Environment.GetEnvironmentVariable("PVZ_LATE_HAMMER_QA")=="1")
    {
      foreach(var z in alive.Where(z=>(int)z.mZombieType==32&&z.mVisible&&z.mBodyHealth>0&&z.IsOnBoard()&&
        z.mPosX>=0&&z.mPosX<800&&z.mPosY>=0&&z.mPosY<600&&z.mZombiePhase==ZombiePhase.GargantuarSmashing))
      {
        var reanim=z.mBodyReanimID;
        if(reanim is {mActive:true,mDead:false,mFrameCount:>0}&&float.IsFinite(reanim.mAnimTime)&&reanim.mAnimTime>=0&&reanim.mAnimTime<=1)
          Console.WriteLine(FormattableString.Invariant($"LATEQA HAMMER {b.mMainCounter} {typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(z)} {z.mRow+1} {reanim.mAnimTime:R}"));
      }
    }
    foreach(var p in b.mProjectiles.Where(p=>p.mProjectileType==ProjectileType.Cobbig))if(seen.Add(p)){projectileCount++;Console.WriteLine($"LATEQA FLIGHT {projectileCount} tick={b.mMainCounter} row={p.mCobTargetRow+1} x={p.mCobTargetX}");}
    foreach(var p in seen.Where(p=>p.mDead||!b.mProjectiles.Contains(p)).ToArray()){hits++;seen.Remove(p);}
    if(b.mCurrentWave!=previous){Console.WriteLine($"LATEQA WAVE {b.mCurrentWave} tick={b.mMainCounter} alive={alive.Length} actual={Types(alive)}");previous=b.mCurrentWave;}
    if(a.mGameScene==GameScenes.ZombiesWon||b.mChallenge.mSurvivalStage>99||b.mNextSurvivalStageCounter>0||(b.mCurrentWave==20&&b.mBoardFadeOutCounter>=0)){
      Console.WriteLine($"LATEQA TERMINAL outcome={(a.mGameScene==GameScenes.ZombiesWon?"lost":"stage-transition")} scene={a.mGameScene} stage={b.mChallenge.mSurvivalStage} wave={b.mCurrentWave} flags={b.GetSurvivalFlagsCompleted()} tick={b.mMainCounter} peak={peak} seen={seenZ.Count} actual={Types(seenZ)} flights={projectileCount} disposed={hits} cobs={b.mPlants.Count(p=>!p.mDead&&p.mSeedType==SeedType.Cobcannon)} elapsed={watch.Elapsed.TotalSeconds:F2}");
      written=true;Exit();
    }
  }
  protected override void Update(GameTime t){
    base.Update(t);var a=GlobalStaticVars.gLawnApp;if(a==null||written)return;
    if(watch.Elapsed.TotalMinutes>5){Console.WriteLine("LATEQA TIMEOUT");Exit();return;}
    if(opened && make && a.mSeedChooserScreen!=null){
      // Accept just the genuine one-time "not recommended" information for a
      // mushroom selected first, or the no-sun-producer deck advisory.
      if(a.GetDialog(16) is LawnDialog info && info.mDialogLines=="Grayed out plants are not recommended!")info.KeyDown(KeyCode.Return);
      if(a.GetDialog(28) is LawnDialog advisory && advisory.mLawnYesButton!=null && a.mSeedChooserScreen.mSeedsInBank==10)advisory.KeyDown(KeyCode.Return);
    }
    if(opened){if(make&&a.mGameScene==GameScenes.Playing)Generate(a,a.mBoard);else if(!make)Observe(a,a.mBoard);return;}
    if(watch.ElapsedMilliseconds<next)return;next=watch.ElapsedMilliseconds+400;
    if(a.mGameScene==GameScenes.Loading)Click(a,401,437);
    else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()!=0&&a.mPlayerInfo==null){
      if(!make)throw new Exception("isolated user not restored");
      if(!named)foreach(char c in "WaveTest")a.mWidgetManager.KeyChar(new SexyChar(c));named=true;Click(a,389,380);
    }else if(a.mGameScene==GameScenes.Menu&&a.GetDialogCount()==0&&a.mPlayerInfo!=null){
      if(make){a.mPlayerInfo.mFinishedAdventure=1;a.mPlayerInfo.mHasUnlockedSurvivalMode=true;a.mPlayerInfo.mPurchases[7]=1;a.mPlayerInfo.mPurchases[8]=1;a.mPlayerInfo.mPurchases[21]=4;a.WriteCurrentUserConfig();}
      a.KillGameSelector();opened=true;a.PreNewGame(GameMode.SurvivalEndlessStage3,!make);
    }
  }
}
