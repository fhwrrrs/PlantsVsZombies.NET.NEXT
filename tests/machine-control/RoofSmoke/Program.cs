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
class RoofSmoke : Sexy.Main
{
    readonly Stopwatch clock = Stopwatch.StartNew();
    long next;
    bool named, started, fixtureReady;
    bool lowSun;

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
                Console.WriteLine(FormattableString.Invariant($"POOLQA projectile {id} {p.mCobTargetRow + 1} {p.mCobTargetX} {board.mMainCounter} {p.mProjectileAge}"));
            }
        }
        foreach (var p in projectiles.Keys.Where(p => p.mDead || !board.mProjectiles.Contains(p)).ToArray())
        {
            Console.WriteLine($"POOLQA impact {projectiles[p]} {board.mMainCounter} {p.mProjectileAge}"); // removed/dead after actual simulation
            projectiles.Remove(p);
        }
    }
    static void Main(string[] args)
    {
        if (args.Length != 2 || (args[1] != "--isolated-roof-fixture" && args[1] != "--isolated-roof-low-sun") || Directory.Exists(args[0]))
            throw new Exception("Supply a NEW disposable save path and --isolated-roof-fixture");
        using var game = new RoofSmoke { lowSun = args[1]=="--isolated-roof-low-sun" };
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
            Observe(app.mBoard);
        }
        if(started && !fixtureReady && app.mGameScene == GameScenes.Playing)
        {
            var b = app.mBoard;
            if (app.mGameMode != GameMode.SurvivalEndlessStage5 || !b.StageHasRoof())
                throw new Exception("Wrong roof fixture mode");
            b.mSunMoney = lowSun?100:1500;
            foreach(var (col,row) in new[]{(0,0),(1,0),(5,4),(6,4)})
                if(b.GetFlowerPotAt(col,row)==null)b.AddPlant(col,row,SeedType.Flowerpot,SeedType.None);
            b.AddPlant(0,0,SeedType.Cobcannon,SeedType.None);
            b.AddPlant(5,4,SeedType.Cobcannon,SeedType.None);
            if(Environment.GetEnvironmentVariable("PVZ_GRID_CENTER_QA")=="1")
                for(int row=0;row<(b.StageHas6Rows()?6:5);row++)for(int col=0;col<9;col++)
                    Console.WriteLine($"POOLQA gridcenter {row+1} {col+1} {b.GridToPixelX(col,row)+40} {b.GridToPixelY(col,row)+40}");
            fixtureReady = true;
            Console.WriteLine(FormattableString.Invariant($"POOLQA scale {Constants.S:R} {Constants.IS:R} {Constants.LAWN_XMIN}"));
            Console.Error.WriteLine($"ROOF TEST FIXTURE: natural roof simulation, initial sun {b.mSunMoney}, preformed potted cobs R1C1/R5C6; no clock or combat state edits thereafter");
            return;
        }
        if(clock.ElapsedMilliseconds < next) return;
        next = clock.ElapsedMilliseconds + 800;
        if(app.mGameScene == GameScenes.Loading) Click(app,401,437);
        else if(app.mGameScene == GameScenes.Menu && app.GetDialogCount() != 0 && app.mPlayerInfo == null)
        {
            if(!named) foreach(char c in "RoofQA") app.mWidgetManager.KeyChar(new SexyChar(c));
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
            app.PreNewGame(GameMode.SurvivalEndlessStage5, false);
        }
    }
}
