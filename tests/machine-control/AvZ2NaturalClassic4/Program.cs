using System;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Text.Json;
using Lawn;
using Sexy.TodLib;
using Sexy;
using Microsoft.Xna.Framework;

// TEST-ONLY: isolated natural fog survival on the exact layered formation
// decoded at runtime from user-authorized public reference. No enemy roster,
// game clock or RNG writes; disposable save before first native fight.
class NaturalClassic4 : Sexy.Main
{
    readonly Stopwatch clock = Stopwatch.StartNew();
    long next;
    bool named, started, fixtureReady;
    bool fog, fogSpawnReported;
    static byte[] formation;
    int lastNaturalWave=-1;
    readonly Dictionary<Plant, PlantState> cobState = new();
    readonly Dictionary<Projectile, int> projectiles = new();
    int projectileId;
    int lastWave=-1;
    int lastStage=-1;
    void Observe(Board board)
    {
        if(lastWave!=board.mCurrentWave||lastStage!=board.mChallenge.mSurvivalStage){lastWave=board.mCurrentWave;lastStage=board.mChallenge.mSurvivalStage;Console.WriteLine($"POOLQA wave {lastWave} {lastStage} {board.mMainCounter}");}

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
                Console.WriteLine(FormattableString.Invariant($"POOLQA projectile {id} {p.mCobTargetRow + 1} {p.mCobTargetX}"));
            }
        }
        foreach (var p in projectiles.Keys.Where(p => p.mDead || !board.mProjectiles.Contains(p)).ToArray())
        {
            Console.WriteLine($"POOLQA impact {projectiles[p]}"); // removed/dead after actual simulation
            projectiles.Remove(p);
        }
    }
    static void Main(string[] args)
    {
        if (args.Length != 3 || args[1] != "--isolated-fog-fixture" || Directory.Exists(args[0]))
            throw new Exception("Supply NEW disposable save path, --isolated-fog-fixture and read-only layered fixture file");
        formation=File.ReadAllBytes(args[2]);
        if(formation.Length!=108)throw new Exception("expected 54 layered words");
        using var game = new NaturalClassic4 { fog = args[1] == "--isolated-fog-fixture" };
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
        if(clock.Elapsed.TotalMinutes > 20) { Exit(); return; }
        var app = GlobalStaticVars.gLawnApp;
        if(app == null) return;
        // A real tester explicitly chose to continue this disposable prebuilt
        // formation. Respond to only its known ordinary warning dialogs by
        // widget mouse input, never changing the game's warning flags.
        if(started && !fixtureReady && app.mGameScene==GameScenes.LevelIntro && app.GetDialogCount()==1 && clock.ElapsedMilliseconds>next)
        {
            foreach(int id in new[]{16,28}) if(app.GetDialog(id) is LawnDialog d && d.mLawnYesButton is {mVisible:true,mDisabled:false} yes)
            {
                var pos=yes.GetAbsPos();int x=(int)pos.x+yes.mWidth/2,y=(int)pos.y+yes.mHeight/2;
                var wm=app.mWidgetManager;
                wm.MouseMove(x,y);wm.MouseDown(x,y,1);wm.MouseUp(x,y,1);
                Console.WriteLine($"POOLQA ordinary warning acknowledged {id}");next=clock.ElapsedMilliseconds+300;return;
            }
        }
        if (fixtureReady && app.mGameScene == GameScenes.Playing && app.mBoard != null)
        {
            Observe(app.mBoard);
            if(lastNaturalWave!=app.mBoard.mCurrentWave){lastNaturalWave=app.mBoard.mCurrentWave;Console.WriteLine($"C4QA wave {lastNaturalWave} {app.mBoard.mMainCounter}");}
            if (fog && !fogSpawnReported && app.mBoard.mCurrentWave >= 1)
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
                if(b.mMainCounter>30||b.mPlants.Count!=0||b.mZombies.Any(z=>!z.mDead))throw new Exception("not clean setup");
                // Explicit offline QA fixture only: decode test-only formation and
                // set finite budget before script actions. No enemy/time/RNG edit.
                b.mSunMoney=5000;
                int baseCount=0, mainCount=0, shells=0, ladders=0;
                for(int i=0;i<54;i++){
                    int r=i/9,c=i%9,w=formation[i*2]|formation[i*2+1]<<8;
                    int id=(w>>10)-1,baseLayer=(w>>6)&3;
                    if(baseLayer!=0){if(baseLayer!=1||(r!=2&&r!=3))throw new Exception("bad fixture base");
                      b.AddPlant(c,r,SeedType.Lilypad,SeedType.None);baseCount++;}
                    if(id>=0){if((w&256)==0||(w&512)!=0||id>47)throw new Exception("bad fixture main");
                      b.AddPlant(c,r,(SeedType)id,SeedType.None);mainCount++;}
                    if((w&16)!=0){b.AddPlant(c,r,SeedType.Pumpkinshell,(w&8)!=0?SeedType.Imitater:SeedType.None);shells++;}
                    if((w&1)!=0){if((w&16)==0)throw new Exception("bad ladder");b.AddALadder(c,r);ladders++;}
                }
                var live=b.mPlants.Where(p=>!p.mDead).ToArray();
                if(baseCount!=12||mainCount!=19||shells!=14||ladders!=10||live.Length!=45||live.Count(p=>p.mSeedType==SeedType.Cobcannon)!=4)throw new Exception("wrong prebuilt layout");
                var actualLadders=b.mGridItems.Where(g=>!g.mDead&&g.mGridItemType==GridItemType.Ladder).Select(g=>g.mGridY*9+g.mGridX).OrderBy(i=>i).ToArray();
                var expectedLadders=Enumerable.Range(0,54).Where(i=>(formation[2*i]&1)!=0).ToArray();
                if(!actualLadders.SequenceEqual(expectedLadders))throw new Exception("native ladder mismatch");
                var expectedLayers=new List<(int row,int col,int type,int imitator)>();
                for(int i=0;i<54;i++){
                    int r=i/9,c=i%9,w=formation[i*2]|formation[i*2+1]<<8,id=(w>>10)-1;
                    if(((w>>6)&3)!=0)expectedLayers.Add((r,c,16,-1));
                    if(id>=0)expectedLayers.Add((r,c,id,-1));
                    if((w&16)!=0)expectedLayers.Add((r,c,30,(w&8)!=0?48:-1));
                }
                if(live.Any(p=>p.mIsAsleep)||!live.Select(p=>(p.mRow,p.mPlantCol,(int)p.mSeedType,(int)p.mImitaterType)).OrderBy(p=>p).SequenceEqual(expectedLayers.OrderBy(p=>p)))throw new Exception("native layers differ from supplied array");
                fixtureReady = true;
                Console.WriteLine($"C4QA fixture native {b.mMainCounter} sun={b.mSunMoney} main={mainCount} base={baseCount} shells={shells} ladders={ladders} exact=true");
                Console.WriteLine("C4QA exact native layout "+JsonSerializer.Serialize(live.Select(p=>new {r=p.mRow+1,c=p.mPlantCol+1,type=(int)p.mSeedType,imitater=(int)p.mImitaterType,asleep=p.mIsAsleep})));
                Console.WriteLine("C4QA exact native ladders "+JsonSerializer.Serialize(actualLadders));
                return;
            }
            throw new Exception("unsupported fixture mode");
        }
        if(clock.ElapsedMilliseconds < next) return;
        next = clock.ElapsedMilliseconds + 800;
        if(app.mGameScene == GameScenes.Loading) Click(app,401,437);
        else if(app.mGameScene == GameScenes.Menu && app.GetDialogCount() != 0 && app.mPlayerInfo == null)
        {
            if(!named) foreach(char c in (fog ? "FogQA" : "Classic4QA")) app.mWidgetManager.KeyChar(new SexyChar(c));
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
            app.mPlayerInfo.mPurchases[21] = 4;
            app.KillGameSelector();
            started = true;
            app.PreNewGame(fog ? GameMode.SurvivalEndlessStage4 : GameMode.SurvivalEndlessStage3, false);
        }
    }
}
