using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// A real, fully loaded PCGL instance. Fixtures are constructed in RAM using
// production objects; never attach to or alter any running game.
class Combat : Sexy.Main
{
    int failures, count;
    bool ran;
    LawnApp a;
    static string Scratch;
    static int Main()
    {
        Scratch = Environment.GetEnvironmentVariable("PVZ_COMBAT_EMPTY_DIR");
        if (string.IsNullOrWhiteSpace(Scratch) || !Path.IsPathFullyQualified(Scratch) ||
            !Directory.Exists(Scratch) || Directory.EnumerateFileSystemEntries(Scratch).Any())
            throw new InvalidOperationException("Supply a NEW empty absolute PVZ_COMBAT_EMPTY_DIR.");
        Directory.CreateSymbolicLink(Path.Combine(Scratch, "Content"), Path.Combine(AppContext.BaseDirectory, "Content"));
        using var g = new Combat();
        g.mGameConfig = g.SyncGameConfigFromJson(null, Path.Combine(Scratch, "config.json"), false);
        g.mGameConfig.mStoragePath = Scratch;
        g.mGameConfig.mIronpythonEnabled = false;
        g.Run();
        return !g.ran || g.failures != 0 ? 1 : 0;
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);
        a = GlobalStaticVars.gLawnApp;
        if (ran || a?.mLoadingThreadCompleted != true || a.mTitleScreen?.mLoadingThreadComplete != true) return;
        ran = true;
        if (a.mProfileMgr.GetNumProfiles() != 0 || Path.GetFullPath(a.applicationStoragePath) != Scratch)
            throw new InvalidOperationException("Isolation check failed.");
        a.mPlayerInfo = a.mProfileMgr.AddProfile("CombatQA");
        a.mPlayerInfo.SetLevel(3);
        a.LoadingCompleted();
        a.KillGameSelector();
        Run("C01", Edges); Run("C02", Bounds); Run("C03", Peas);
        Run("C04", Armor); Run("C05", Controls); Run("E03", Pace); Run("E05", Reinforce);
        Console.WriteLine($"RESULT ran=7 assertions={count} failed={failures}");
        Exit();
    }
    void Run(string id, Action f)
    {
        try { f(); Console.WriteLine("PASS " + id); }
        catch(Exception ex) { ++failures; Console.WriteLine("FAIL " + id + ": " + ex); }
    }
    void Check(bool ok, string label)
    {
        ++count;
        if(!ok) throw new InvalidOperationException(label);
    }
    Board Start(GameMode mode = GameMode.Adventure, int level = 3)
    {
        a.mPlayerInfo.SetLevel(level);
        a.PreNewGame(mode,false,false); a.StartPlaying();
        var b = a.mBoard; b.RemoveAllZombies(); b.ProcessDeleteQueue(); return b;
    }
    static void Place(Zombie z, float x, int y)
    {
        z.mPosX=x; z.mX=(int)x; z.mPosY=y; z.mY=y;
    }
    void Edges()
    {
        (ZombieType t, int edge)[] groups = {
            (ZombieType.Normal,-100), (ZombieType.BackupDancer,-130), (ZombieType.Dancer,-130),
            (ZombieType.Snorkel,-130), (ZombieType.Gargantuar,-150), (ZombieType.RedeyeGargantuar,-150),
            (ZombieType.Polevaulter,-150), (ZombieType.Catapult,-175), (ZombieType.Football,-175), (ZombieType.Zamboni,-175) };
        var b=Start(); a.mGameMode=GameMode.PuzzleIZombie1;
        foreach (var bg in new[]{BackgroundType.Num1Day,BackgroundType.Num3Pool,BackgroundType.Num5Roof})
        foreach (var (type,threshold) in groups)
        {
            b.mBackground=bg;
            Zombie Make()=>b.AddZombieInRow(ZombieType.Normal,0,0);
            var z=Make(); z.mZombieType=type;
            int edge=threshold+Constants.BOARD_EXTRA_ROOM;
            Place(z,edge+0.75f,150); z.CheckForBoardEdge(); Check(!z.mDead,$"{bg}/{type} early");
            Place(z,edge,150); z.CheckForBoardEdge(); Check(z.mDead && a.mGameScene==GameScenes.Playing,$"{type} IZombie cleanup");
            var h=Make(); h.mZombieType=type; h.mHasHead=false; h.mBodyHealth=h.mBodyMaxHealth=10000;
            Place(h,edge+70.5f,150); h.CheckForBoardEdge(); Check(h.mBodyHealth==10000,$"{type} headless early");
            Place(h,edge+70,150); h.CheckForBoardEdge(); Check(h.mBodyHealth==8200,$"{type} headless damage {h.mBodyHealth}");
            var r=Make(); r.mMindControlled=true; r.mZombieType=type; Place(r,850+Constants.BOARD_EXTRA_ROOM,150);
            r.CheckForBoardEdge(); Check(!r.mDead,$"{type} reverse inclusive");
            r.mPosX+=0.25f; r.CheckForBoardEdge(); Check(r.mDead,$"{type} reverse exclusive");
            b.ProcessDeleteQueue();
        }
        b=Start(); a.mGameMode=GameMode.PuzzleIZombie1;
        var cross=b.AddZombieInRow(ZombieType.Normal,0,0);
        Place(cross,.25f,120); cross.mHasGroundTrack=false; cross.mVelX=.5f;
        cross.Update(); Check(!cross.mDead && cross.mPosX<0,"use the previous integer position this step");
        cross.Update(); Check(cross.mDead,"cleanup on the next step");
        b=Start(); var winner=b.AddZombieInRow(ZombieType.Normal,0,0);
        Place(winner,0.5f,120); winner.CheckForBoardEdge(); Check(a.mGameScene==GameScenes.Playing,"early normal loss");
        Place(winner,0f,120); winner.CheckForBoardEdge(); winner.CheckForBoardEdge();
        Check(a.mGameScene==GameScenes.ZombiesWon && a.mBoardResult==BoardResult.Lost,"loss and repeat");
    }
    void Bounds()
    {
        var b=Start(); int tested=0;
        foreach(Action load in new Action[]{Constants.Load320x480,Constants.Load480x800,Constants.Load600x1000})
        {
            load(); Check(b.GridToPixelX(0,0)==40+Constants.BOARD_EXTRA_ROOM,"lawn X origin");
            foreach(var type in new[]{ProjectileType.Pea,ProjectileType.Star,ProjectileType.Basketball})
            {
                float off=Constants.BOARD_EXTRA_ROOM;
                var seed=b.AddProjectile(400,210,1,0,type); int w=seed.mWidth;
                foreach(var (x,dead) in new[]{(off-w-.25f,true),(off-w,false),(off+800,false),(off+800.25f,true)})
                {
                    var p=b.AddProjectile(400,210,1,0,type); p.mPosX=x; p.mX=(int)x;
                    p.CheckForCollision(); Check(p.mDead==dead,$"{type} x={x}"); ++tested;
                }
            }
        }
        foreach(var (y,dead) in new[]{(39.75f,true),(40f,false),(600f,false),(600.25f,true)})
        {
            var p=b.AddProjectile(400,(int)y,1,0,ProjectileType.Star); p.mPosY=y; p.mShadowY=y;
            p.CheckForCollision(); Check(p.mDead==dead,$"star y={y}");
        }
        var z=b.AddZombieInRow(ZombieType.Normal,0,0); Place(z,360,40); int hp=z.mBodyHealth;
        foreach(var y in new[]{39,40})
        {
            var s=b.AddProjectile(400,y,1,0,ProjectileType.Star); s.mShadowY=y; s.mDamageRangeFlags=1;
            Check(s.FindCollisionTarget()==z,"collidable fixture");
            s.CheckForCollision(); Check(s.mDead && (z.mBodyHealth<hp)==(y==40),"clear before target " + y);
        }
        b=Start(GameMode.Adventure,44);
        var hill=b.AddZombieInRow(ZombieType.Normal,0,0); hill.mOnHighGround=true; Place(hill,375,100);
        var pea=b.AddProjectile(413,100,1,0,ProjectileType.Pea); pea.mDamageRangeFlags=1;
        pea.mShadowY=100; pea.mOnHighGround=false; hp=hill.mBodyHealth; pea.CheckForCollision();
        Check(pea.FindCollisionTarget()==hill && !pea.mDead && hp==hill.mBodyHealth,"low shot cannot hit elevated target");
        pea.mOnHighGround=true; pea.CheckForCollision(); Check(pea.mDead && hp>hill.mBodyHealth,"same shot from high ground hits");
        b=Start(); var torch=b.AddPlant(2,0,SeedType.Torchwood,SeedType.None);
        var tx=torch.GetPlantAttackRect(PlantWeapon.Primary).mX-18;
        var tz=b.AddZombieInRow(ZombieType.Normal,0,0); Place(tz,tx-25,150); hp=tz.mBodyHealth;
        var pt=b.AddProjectile(tx,150,1,0,ProjectileType.Pea); pt.mDamageRangeFlags=1; pt.mShadowY=150;
        Check(pt.PeaAboutToHitTorchwood(),"real torch overlap");
        pt.CheckForCollision(); Check(!pt.mDead && tz.mBodyHealth==hp,"torch gets priority over target");
        pt.mHitTorchwoodGridX=torch.mPlantCol; pt.CheckForCollision(); Check(pt.mDead && tz.mBodyHealth<hp,"no second torch interception");
        Console.WriteLine($"C02: {tested} horizontal samples across three layouts.");
    }
    void Peas()
    {
        foreach(var (hasPlant,n) in new[]{(true,0),(false,1),(true,1),(false,2)})
        {
            var b=Start(GameMode.ChallengeWarAndPeas);
            var xp=b.GridToPixelX(3,0)+20; var yp=b.GridToPixelY(3,0)+35;
            var plant=hasPlant?b.AddPlant(3,0,SeedType.Peashooter,SeedType.None):null;
            var friends=new List<Zombie>(); for(int i=0;i<n;i++)
            {
                var z=b.AddZombieInRow(ZombieType.Normal,0,0); z.mMindControlled=true;
                Place(z,xp-30+i,yp); friends.Add(z);
            }
            var p=b.AddProjectile(xp,yp,1,0,ProjectileType.ZombiePea);
            Check(p.FindCollisionTargetPlant()==plant,"plant target fixture");
            Check(friends.All(z=>GameConstants.GetRectOverlap(p.GetProjectileRect(),z.GetZombieRect())>=0),"ally overlap fixture");
            var hps=friends.Select(z=>z.mBodyHealth).ToArray(); int hp=plant?.mPlantHealth??0; p.CheckForCollision();
            Check(friends.Select(z=>z.mBodyHealth).SequenceEqual(hps),"hostile pea hit allied zombie");
            Check(p.mDead==hasPlant && (!hasPlant || (plant.mPlantHealth==hp-p.GetProjectileDef().mDamage && plant.mEatenFlashCountdown==25)),"plant-only impact");
        }
        var board=Start(GameMode.ChallengeWarAndPeas); var foe=board.AddZombieInRow(ZombieType.Normal,0,0);
        Place(foe,365,220); int before=foe.mBodyHealth;
        var ally=board.AddProjectile(405,220,1,0,ProjectileType.ZombiePeaMindControl); ally.mDamageRangeFlags=1;
        ally.CheckForCollision(); Check(ally.mDead && foe.mBodyHealth<before,"allied pea-head extension still fights hostiles");
    }
    void Armor()
    {
        var b=Start();
        foreach(var (sh,he,flags,es,eh,bodyLoss) in new[]{
            (5,40,0,0,20,0),(5,15,0,0,0,5),(40,40,0,20,40,0),
            (5,40,1,5,20,0),(40,40,2,20,20,0),(0,40,0,0,20,0),(5,0,0,0,0,15),(0,0,0,0,0,20)})
        {
            var z=b.AddZombieInRow(ZombieType.Normal,0,0);
            z.mShieldType=sh==0?ShieldType.None:ShieldType.Door; z.mShieldHealth=z.mShieldMaxHealth=sh;
            z.mHelmType=he==0?HelmType.None:HelmType.TrafficCone; z.mHelmHealth=z.mHelmMaxHealth=he;
            var hp=z.mBodyHealth; z.TakeDamage(20,(uint)flags);
            Check(z.mShieldHealth==es && z.mHelmHealth==eh && z.mBodyHealth==hp-bodyLoss,$"armor {sh},{he},{flags}: {z.mShieldHealth}/{z.mHelmHealth}/{hp-z.mBodyHealth}");
        }
    }
    void Controls()
    {
        var b=Start(); var z=b.AddZombieInRow(ZombieType.Zamboni,0,0); int off=Constants.BOARD_EXTRA_ROOM;
        Check(z.mPosX>=800+off && z.mPosX<=809+off,"ice machine spawn"); z.mPosX=off+600; z.UpdateZamboni();
        Check(Math.Abs(z.mVelX-.2f)<1e-6 && b.mIceMinX[0]==off+718 && b.mIceTimer[0]==3000,"ice at x600");
        z.mPosX=off+400; z.mVelX=.123f; z.UpdateZamboni(); Check(z.mVelX==.123f,"strict x400");
        z.mFlatTires=true; z.UpdateZamboni(); Check(Math.Abs(z.mVelX-.1225f)<1e-6,"flat tire");
        var normal=b.AddZombieInRow(ZombieType.Normal,2,0); normal.ApplyChill(false); Check(normal.mChilledCounter==1000,"chill");
        normal.ApplyChill(true); Check(normal.mChilledCounter==2000,"ice chill"); normal.ApplyButter(); Check(normal.mButteredCounter==400,"butter");
        var repeater=b.AddPlant(0,2,SeedType.Repeater,SeedType.None);
        Place(normal,600,240);
        for(int k=0;k<40;k++){
            repeater.mLaunchCounter=1; repeater.UpdateShooter();
            Check(repeater.mLaunchCounter>=repeater.mLaunchRate-14 && repeater.mLaunchCounter<=repeater.mLaunchRate,"shooter reset range");
        }
        repeater.mLaunchCounter=27; repeater.mShootingCounter=0; repeater.UpdateShooter();
        Check(repeater.mShootingCounter==0 && repeater.mLaunchCounter==26,"no early second shot");
        repeater.UpdateShooter(); Check(repeater.mShootingCounter==26 && repeater.mLaunchCounter==25,"repeater second shot at 25");
        foreach(var age in new[]{74,75}) {
            var p=b.AddProjectile(350,220,1,4,ProjectileType.Pea); p.mMotionType=ProjectileMotion.Puff; p.mProjectileAge=age;
            p.CheckForCollision(); Check(p.mDead==(age>=75),"puff lifetime");
        }
        foreach(var type in new[]{SeedType.Chomper,SeedType.Potatomine}) {TargetOrder(type,false);TargetOrder(type,true);}
    }
    void TargetOrder(SeedType plantType, bool modifierFirst)
    {
        var b=Start(); var p=b.AddPlant(4,0,plantType,SeedType.None);
        var r=p.GetPlantAttackRect(PlantWeapon.Primary);
        Zombie Spawn(bool modifier)
        {
            var t=b.AddZombieInRow(ZombieType.Normal,0,0);
            if(modifier) {
                if(plantType==SeedType.Chomper){t.mZombieType=ZombieType.Digger;t.mZombiePhase=ZombiePhase.DiggerWalking;}
                else {t.mZombieType=ZombieType.Polevaulter;t.mZombiePhase=ZombiePhase.ZombieNormal;}
                Place(t,780,140);
            } else {
                t.mZombieRect=new TRect(0,0,10,100); Place(t,r.mX-5,140);
            }
            return t;
        }
        var first=Spawn(modifierFirst); var second=Spawn(!modifierFirst);
        var target=p.FindTargetZombie(0,PlantWeapon.Primary);
        Check(modifierFirst?target==null:target==first,$"{plantType} candidate order {modifierFirst} -> {target?.mZombieType}");
    }
    void Pace()
    {
        foreach(var mode in new[]{GameMode.Adventure,GameMode.ChallengeSpeed})
        {
            var b=Start(mode); int steps=mode==GameMode.ChallengeSpeed?6:3;
            b.mSunCountDown=2000; b.mZombieCountDown=2000; b.mMainCounter=5;
            var p=b.mSeedBank.mSeedPackets[0]; p.mActive=false; p.mRefreshing=true; p.mPacketType=SeedType.Peashooter; p.mRefreshTime=750; p.mRefreshCounter=52;
            for(int i=0;i<3;i++) b.Update();
            Check(b.mMainCounter==5+steps && p.mRefreshCounter==52+steps && b.mZombieCountDown==2000-steps,$"{mode} steps/cooldown/spawn {b.mMainCounter}/{p.mRefreshCounter}/{b.mZombieCountDown}");
            b.Pause(true); b.Update(); Check(b.mMainCounter==5+steps && p.mRefreshCounter==52+steps,"pause"); b.Pause(false);
            b.TryToSaveGame(); Check(a.TryLoadGame(),"normal saved board read");
            a.GetDialog(Dialogs.DIALOG_CONTINUE).ButtonDepress(0);
            b=a.mBoard;
            Check(a.mGameScene==GameScenes.Playing && !b.mPaused && a.GetDialog(Dialogs.DIALOG_CONTINUE)==null,"continue button resumed the board");
            int t=b.mMainCounter, cd=b.mSeedBank.mSeedPackets[0].mRefreshCounter;
            b.Update(); Check(b.mMainCounter==t+steps/3 && b.mSeedBank.mSeedPackets[0].mRefreshCounter==cd+steps/3,"resumed pace");
        }
    }
    void Reinforce()
    {
        foreach(var (mode,level,expect) in new[]{
            (GameMode.Adventure,3,false),(GameMode.Adventure,16,true),
            (GameMode.Adventure,24,true),(GameMode.Adventure,36,true),(GameMode.Adventure,44,true),
            (GameMode.SurvivalEndlessStage3,3,true),(GameMode.ChallengeBeghouled,3,false)})
        {
            var b=Start(mode,level); bool continuous=a.IsContinuousChallenge();
            b.mTutorialState=TutorialState.Off; b.mMainCounter=100;
            b.mNumWaves=3; b.mCurrentWave=1; b.mZombiesInWave[1,0]=ZombieType.Invalid; b.mZombiesInWave[2,0]=ZombieType.Invalid;
            b.SpawnZombieWave(); Check(b.mRiseFromGraveCounter==0,$"{mode}/{level}: non-final");
            b.SpawnZombieWave(); Check(b.mRiseFromGraveCounter==(continuous?0:200),$"{mode}/{level}: scheduled {b.mRiseFromGraveCounter}");
            if(continuous) continue;
            // Age existing graves as they would be by the final flag. Keep one living wave zombie so the level cannot award itself.
            b.AddZombieInRow(ZombieType.Normal,0,0);
            foreach(var g in b.mGridItems) if(g.mGridItemType==GridItemType.Gravestone)g.mGridItemCounter=500;
            int n=b.mZombies.Count;
            for(int i=0;i<199;i++) b.UpdateZombieSpawning();
            Check(b.mRiseFromGraveCounter==1 && b.mZombies.Count==n,$"{mode}/{level}: early reinforcement");
            b.UpdateZombieSpawning();
            Check(b.mRiseFromGraveCounter==0 && (b.mZombies.Count>n)==expect,$"{mode}/{level}: arrival terrain {b.mBackground} spawned={b.mZombies.Count-n}");
        }
    }
}
