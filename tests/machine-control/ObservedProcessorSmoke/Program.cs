using System;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// TEST-ONLY deterministic setup, never compiled into the shipping game.
// New disposable player, simulated post-adventure purchases, then ordinary
// seed chooser. Once playing, seed two real cob plants into the fixture and
// initialize a finite sun budget. Native plant updates mature the cobs.
// After setup the driver never changes the board, roster, RNG, clock or cards.
class ObservedProcessorSmoke : Sexy.Main
{
    readonly Stopwatch clock = Stopwatch.StartNew();
    long next;
    bool named, started, fixtureReady;
    bool fog, fogSpawnReported;
    readonly Dictionary<Plant, PlantState> cobState = new();
    readonly Dictionary<Projectile, int> projectiles = new();
    int projectileId;
    // Test-only read of the same public protocol identity, never write.
    static readonly PropertyInfo NativeId=typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic);
    void Observe(Board board)
    {
        foreach(var z in board.mZombies.Where(z=>!z.mDead&&z.mVisible&&z.mZombieType==ZombieType.Normal&&z.mPosX>=0&&z.mPosX<800))
            foreach(var p in board.mPlants.Where(p=>!p.mDead&&p.mVisible&&p.mSeedType==SeedType.Wallnut&&p.mRow==z.mRow))
                Console.WriteLine($"POOLQA geom {board.mMainCounter} {NativeId.GetValue(z)} {NativeId.GetValue(p)} {GameConstants.GetRectOverlap(z.GetZombieAttackRect(),p.GetPlantRect())}");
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
        if (args.Length != 2 || (args[1] != "--isolated-processor-fixture" && args[1] != "--isolated-fog-fixture") || Directory.Exists(args[0]))
            throw new Exception("Supply a NEW disposable save path and --isolated-pool-fixture or --isolated-fog-fixture");
        using var game = new ObservedProcessorSmoke { fog = args[1] == "--isolated-fog-fixture" };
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
            if (!fog) Observe(app.mBoard);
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
            for(int row=0;row<6;row++){
                if(row==2||row==3)b.AddPlant(6,row,SeedType.Lilypad,SeedType.None);
                b.AddPlant(6,row,SeedType.Wallnut,SeedType.None);
            }
            fixtureReady = true;
            Console.Error.WriteLine("POOL TEST FIXTURE: natural simulation, initial sun 1500, preformed wallnuts and two cobs; no clock or combat state edits thereafter");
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
