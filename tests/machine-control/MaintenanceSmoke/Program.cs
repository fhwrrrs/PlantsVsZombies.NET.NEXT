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
partial class MaintenanceSmoke : Sexy.Main
{
    readonly Stopwatch clock = Stopwatch.StartNew();
    long next;
    bool named, started, fixtureReady;
    bool privateTerminalSpawn,privateTerminalProof;
    bool privateStartupSunReported;
    bool fog, fogSpawnReported, low;
    readonly Dictionary<Plant, PlantState> cobState = new();
    readonly Dictionary<Projectile, int> projectiles = new();
    int projectileId;
    bool privateSpawnReported;
    bool originalHudPixelsProof;
    [System.Runtime.InteropServices.DllImport("libSDL2-2.0.so.0")] static extern IntPtr SDL_GL_GetCurrentWindow();
    [System.Runtime.InteropServices.DllImport("libSDL2-2.0.so.0")] static extern void SDL_GL_GetDrawableSize(IntPtr window,out int w,out int h);
    [System.Runtime.InteropServices.DllImport("libSDL2-2.0.so.0")] static extern void SDL_GetWindowSize(IntPtr window,out int w,out int h);
    bool originalHudDrawableReported;
    bool privateModsSaveProof;
    bool privateRosterPrepared,privateRosterSpawnReported,privateFlagWavelengthStarted;
    int privateModsCapture=-1;
    bool privateModsRestoredSaveProof;
    static bool PrivateMod(Board b,int mask)
    {
        var bridge=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        var method=bridge.GetMethod("PrivateScopedFlag",BindingFlags.Static|BindingFlags.NonPublic);
        return method!=null&&(bool)method.Invoke(null,new object[]{b,mask});
    }
    void ObservePrivateMods(LawnApp app)
    {
        if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MODS_FIXTURE")!="1")return;
        var b=app.mBoard;
        bool ro=PrivateMod(b,1),fogless=PrivateMod(b,2),loot=PrivateMod(b,4);
        if(b.mMainCounter>=50&&!privateModsSaveProof)
        {
            privateModsSaveProof=true;
            app.mPlayerInfo.mMusicVolume=.37;
            app.mPlayerInfo.SaveDetails();app.mProfileMgr.Save();
            b.SaveGame("userdata/phase49-board.dat");
            b.TryToSaveGame();
            Console.WriteLine($"POOLQA mods-save {b.mMainCounter} {ro}");
        }
        if(b.mMainCounter>=1000&&privateModsSaveProof&&!ro&&!privateModsRestoredSaveProof)
        {
            privateModsRestoredSaveProof=true;app.mPlayerInfo.mMusicVolume=.43;
            app.mPlayerInfo.SaveDetails();app.mProfileMgr.Save();
            b.SaveGame("userdata/phase49-restored.dat");
            Console.WriteLine($"POOLQA mods-restored-save {b.mMainCounter}");
        }
        int diamonds=b.mCoins.Count(c=>!c.mDead&&c.mType==CoinType.Diamond);
        int sun=b.mCoins.Count(c=>!c.mDead&&(c.mType==CoinType.Sun||c.mType==CoinType.Smallsun||c.mType==CoinType.Largesun));
        int yetis=b.mZombies.Count(z=>!z.mDead&&z.mZombieType==ZombieType.Yeti&&z.mBodyHealth>0);
        if(b.mMainCounter%10==0)Console.WriteLine($"POOLQA mods-native {b.mMainCounter} {ro} {fogless} {loot} {diamonds} {sun} {yetis} {b.mGridCelFog.Cast<int>().Sum()}");
    }
    readonly Dictionary<Plant,(int id,bool asleep,PlantState state)> ashPlants=new();
    int ashId;
    void ObserveAsh(Board b)
    {
        if(Environment.GetEnvironmentVariable("PVZ_DSL_ASH_QA")!="1")return;
        foreach(var p in b.mPlants.Where(p=>!p.mDead&&(p.mSeedType==SeedType.Cherrybomb||p.mSeedType==SeedType.Jalapeno||p.mSeedType==SeedType.Iceshroom||p.mSeedType==SeedType.Doomshroom||p.mSeedType==SeedType.InstantCoffee||p.mSeedType==SeedType.Imitater)))
        {
            if(!ashPlants.TryGetValue(p,out var old))
            {
                old=(++ashId,p.mIsAsleep,p.mState);ashPlants[p]=old;
                Console.WriteLine($"POOLQA ash-created {old.id} {p.mSeedType} {p.mRow+1} {p.mPlantCol+1} {b.mMainCounter} {p.mIsAsleep} {p.mState}");
            }
            if(old.asleep!=p.mIsAsleep||old.state!=p.mState)
            {
                Console.WriteLine($"POOLQA ash-state {old.id} {b.mMainCounter} {p.mIsAsleep} {p.mState}");
                ashPlants[p]=(old.id,p.mIsAsleep,p.mState);
            }
        }
        foreach(var p in ashPlants.Keys.Where(p=>p.mDead||!b.mPlants.Contains(p)).ToArray())
        {
            Console.WriteLine($"POOLQA ash-dead {ashPlants[p].id} {b.mMainCounter} {p.mSeedType} {p.mRow+1} {p.mPlantCol+1}");
            if(p.mSeedType==SeedType.Iceshroom)Console.WriteLine($"POOLQA ash-freeze {b.mMainCounter} {b.mIceTrapCounter}");
            if(p.mSeedType==SeedType.Doomshroom){int crater=b.mGridItems.Count(g=>g.mGridItemType==GridItemType.Crater&&g.mGridX==p.mPlantCol&&g.mGridY==p.mRow);Console.WriteLine($"POOLQA ash-crater {b.mMainCounter} {crater} {b.mDoomsUsed}");}
            ashPlants.Remove(p);
        }
    }
    void Observe(Board board)
    {
        if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MAID_FIXTURE")=="1")
        {
            var dancer=board.mZombies.FirstOrDefault(z=>!z.mDead&&z.mZombieType==ZombieType.Dancer);
            if(dancer!=null)Console.WriteLine(FormattableString.Invariant($"POOLQA maid {board.mMainCounter} {dancer.GetDancerFrame()} {(int)dancer.mZombiePhase} {dancer.mPosX} {dancer.mSummonCounter} {board.mZombies.Count(z=>!z.mDead&&z.mZombieType==ZombieType.BackupDancer)}"));
        }

        if(Environment.GetEnvironmentVariable("PVZ_AVZ_ORIGINAL_EXTRAS_QA")=="1")
        {
            foreach(var z in board.mZombies.Where(z=>!z.mDead&&!z.IsDeadOrDying()&&z.mBodyHealth>0&&z.mFromWave>=0))
            {
                var id=typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(z);
                Console.WriteLine(FormattableString.Invariant($"POOLQA native-extras {board.mMainCounter} {id} {(int)z.mZombieType} {z.mZombieRect.mHeight} {z.mZombieRect.mY} {z.mZombieAttackRect.mY} {(z.mIsEating?1:0)}"));
            }
        }
        if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_DETAIL_QA")=="1")
        {
            foreach(var z in board.mZombies.Where(z=>!z.mDead&&!z.IsDeadOrDying()&&z.mBodyHealth>0&&z.mFromWave==0))
            {
                var id=typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(z);
                var re=z.mBodyReanimID;
                var a=z.mZombieAttackRect;var h=z.mZombieRect;
                Console.WriteLine(FormattableString.Invariant($"POOLQA native-detail {board.mMainCounter} {id} {(int)z.mZombieType} {(int)z.mZombiePhase} {z.mPhaseCounter} {z.mChilledCounter} {z.mIceTrapCounter} {z.mButteredCounter} {z.mPosY} {re?.mAnimTime??-1} {a.mX} {a.mWidth} {h.mX} {h.mWidth}"));
            }
        }
        if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MOTION_FIXTURE")=="1")
        {
            foreach(var z in board.mZombies.Where(z=>!z.mDead&&z.mFromWave==0))
                Console.WriteLine(FormattableString.Invariant($"POOLQA motion {board.mMainCounter} {(int)z.mZombieType} {z.mRow} {z.mPosX} {z.mIsEating} {z.mChilledCounter} {z.mIceTrapCounter}"));
        }
        if(!privateSpawnReported&&Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_FIXTURE")=="1"&&board.mCurrentWave==1)
        {
            privateSpawnReported=true;
            var native=board.mZombies.Where(z=>!z.mDead&&z.mFromWave==0).Select(z=>(int)z.mZombieType).OrderBy(v=>v).ToArray();
            Console.WriteLine($"POOLQA private-spawn {board.mMainCounter} {string.Join(",",native)}");
        }
        foreach (var p in board.mPlants.Where(p => !p.mDead && p.mSeedType == SeedType.Cobcannon))
        {
            if(Environment.GetEnvironmentVariable("PVZ_COB_COUNTDOWN_QA")=="1"&&p.mRow==0&&p.mPlantCol==2&&p.mState==PlantState.CobcannonArming&&board.mMainCounter%100==0)
                Console.WriteLine($"POOLQA countdown {board.mMainCounter} {p.mStateCountdown}");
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
                if(Environment.GetEnvironmentVariable("PVZ_DSL_COB_QA")=="1")Console.WriteLine($"POOLQA dslprojectile {id} {board.mMainCounter} {p.mProjectileAge}");
            }
        }
        foreach (var p in projectiles.Keys.Where(p => p.mDead || !board.mProjectiles.Contains(p)).ToArray())
        {
            Console.WriteLine($"POOLQA impact {projectiles[p]}"); // removed/dead after actual simulation
            if(Environment.GetEnvironmentVariable("PVZ_DSL_COB_QA")=="1")Console.WriteLine($"POOLQA dsldisposed {projectiles[p]} {board.mMainCounter} {p.mProjectileAge}");
            projectiles.Remove(p);
        }
    }
    static void Main(string[] args)
    {
        if (args.Length != 2 || (args[1] != "--isolated-maintenance-fixture" && args[1] != "--isolated-maintenance-low" && args[1] != "--isolated-fog-fixture") || Directory.Exists(args[0]))
            throw new Exception("Supply a NEW disposable save path and --isolated-pool-fixture or --isolated-fog-fixture");
        using var game = new MaintenanceSmoke { fog = args[1] == "--isolated-fog-fixture",low=args[1]=="--isolated-maintenance-low" };
        game.mGameConfig = new LawnGameConfig { mIronpythonEnabled = false, mStoragePath = Path.GetFullPath(args[0]) };
        if(Environment.GetEnvironmentVariable("PVZ_ORIGINAL_HUD_QA")=="1")
        {
            string size=Environment.GetEnvironmentVariable("PVZ_ORIGINAL_HUD_QA_SIZE")??"800x480";
            game.mGameConfig.mScreenSize=size switch{"800x480"=>new TPoint(800,480),"1280x720"=>new TPoint(1280,720),"1200x720"=>new TPoint(1200,720),"1024x768"=>new TPoint(1024,768),_=>throw new Exception("unknown isolated HUD window size")};
            // Ensure the actual offscreen SDL GL drawable is created at the
            // test size, rather than merely resizing logical PP after startup.
            var initial=game.mGameConfig.mScreenSize.Value;
            GraphicsState.mGraphicsDeviceManager.PreferredBackBufferWidth=initial.x;
            GraphicsState.mGraphicsDeviceManager.PreferredBackBufferHeight=initial.y;
        }
        if(Environment.GetEnvironmentVariable("PVZ_REPLAY_CHECKPOINT_QA")=="1")game.replayQaRoot=Path.GetFullPath(args[0]);
#if PVZ_REPLAY_QA
        if(game.replayQaRoot==null)throw new InvalidOperationException("RNG QA build requires isolated replay fixture");
        RandomNumbers.QaBegin(139243,Environment.GetEnvironmentVariable("PVZ_REPLAY_SPLIT_PARTICLE_RNG")=="1"); RngJournalSmoke(); game.InitViewer();
#endif
        var t = typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge", true);
        bool privateAvz=Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_FIXTURE")=="1";
        var starter=t.GetMethod(privateAvz?"StartPrivateAvzV2":"StartV2",BindingFlags.Static|BindingFlags.NonPublic);
        if(starter==null||!(bool)starter.Invoke(null,privateAvz?new object[]{Path.GetFullPath(args[0])}:null))
            throw new Exception("Run with parent stdin/stdout pipes");
        if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MAID_FIXTURE")=="1")
        {
            var enable=t.GetMethod("EnablePrivateMaidForFixture",BindingFlags.Static|BindingFlags.NonPublic);
            if(enable==null||!(bool)enable.Invoke(null,null))throw new InvalidOperationException("explicit isolated private maid fixture is not authorized");
        }
        if((Environment.GetEnvironmentVariable("PVZ_AVZ_TEMPORAL_STRATEGY_QA")=="1"||Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MODS_FIXTURE")=="1"||Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_ROSTER_QA")=="1"||Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_WAVELENGTH_FIXTURE")=="1")&&Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MODS_DISABLED")!="1")
        {
            var enable=t.GetMethod("EnablePrivateScenarioForFixture",BindingFlags.Static|BindingFlags.NonPublic);
            if(enable==null||!(bool)enable.Invoke(null,null))throw new InvalidOperationException("isolated private scenario not authorized");
        }
        if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_WAVELENGTH_FIXTURE")=="1")
        {
            var enable=t.GetMethod("EnablePrivateWavelengthForFixture",BindingFlags.Static|BindingFlags.NonPublic);
            if(enable==null||!(bool)enable.Invoke(null,null))throw new InvalidOperationException("isolated forced wavelength profile not authorized");
        }
        game.Run();
    }
    void Click(LawnApp app, int x, int y)
    {
        // The isolated HUD size test supplies the same logical UI targets at
        // every window size; map them through the real inverse touch path.
        var sc=app.mScreenScales;
        var point=Environment.GetEnvironmentVariable("PVZ_ORIGINAL_HUD_QA")=="1"?
            new CGPoint(x*sc.mScaleFactor+sc.mTransX,y*sc.mScaleFactor+sc.mTransY):new CGPoint(x,y);
        var p = sc.InvMapTouch(point); var w = app.mWidgetManager;
        w.MouseMove((int)p.x,(int)p.y); w.MouseDown((int)p.x,(int)p.y,1); w.MouseUp((int)p.x,(int)p.y,1);
    }

    protected override void Draw(GameTime t)
    {
#if PVZ_REPLAY_QA
        if(ViewerHoldDraw())return;
#endif
        // Separate QA-only fully sized render target. SDL offscreen default
        // framebuffer may report a resized drawable while clipping readback.
        // Never infer a physical window pixel result from this surface.
        var physical=GraphicsDevice.PresentationParameters;
        using var hudProofTarget=Environment.GetEnvironmentVariable("PVZ_ORIGINAL_HUD_QA_TARGET")=="1"&&fixtureReady&&!originalHudPixelsProof?
            new Microsoft.Xna.Framework.Graphics.RenderTarget2D(GraphicsDevice,physical.BackBufferWidth,physical.BackBufferHeight,false,
                Microsoft.Xna.Framework.Graphics.SurfaceFormat.Color,Microsoft.Xna.Framework.Graphics.DepthFormat.None):null;
        if(hudProofTarget!=null)GraphicsDevice.SetRenderTarget(hudProofTarget);
        try{base.Draw(t);}
        finally{if(hudProofTarget!=null)GraphicsDevice.SetRenderTarget(null);}
        ReplayQaDraw();
        if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MODS_FIXTURE")=="1"&&fixtureReady&&GlobalStaticVars.gLawnApp?.mBoard is Board b)
        {
            int mode=PrivateMod(b,2)?1:0;
            if(b.mMainCounter>=100&&mode!=privateModsCapture)
            {
                privateModsCapture=mode;
                int width=GraphicsDevice.PresentationParameters.BackBufferWidth,height=GraphicsDevice.PresentationParameters.BackBufferHeight;
                var data=new Microsoft.Xna.Framework.Color[width*height];
                GraphicsDevice.GetBackBufferData(data);
                long sumR=0,sumG=0,sumB=0,count=0;
                for(int y=height/3;y<height*2/3;y++)for(int x=width*3/4;x<width*9/10;x++){var c=data[y*width+x];sumR+=c.R;sumG+=c.G;sumB+=c.B;count++;}
                Console.WriteLine($"POOLQA mods-pixels {b.mMainCounter} {mode} {sumR} {sumG} {sumB} {count}");
            }
        }
        if(Environment.GetEnvironmentVariable("PVZ_ORIGINAL_HUD_QA")=="1"&&fixtureReady&&!originalHudPixelsProof&&GlobalStaticVars.gLawnApp?.mBoard is Board actualBoard)
        {
            var app=GlobalStaticVars.gLawnApp;var pp=GraphicsDevice.PresentationParameters;
            int width=pp.BackBufferWidth,height=pp.BackBufferHeight;
            if(!originalHudDrawableReported&&OperatingSystem.IsLinux())
            {
                try
                {
                    var window=SDL_GL_GetCurrentWindow();if(window!=IntPtr.Zero){SDL_GL_GetDrawableSize(window,out int dw,out int dh);SDL_GetWindowSize(window,out int ww,out int wh);Console.WriteLine($"POOLQA original-hud-drawable {width} {height} {ww} {wh} {dw} {dh}");originalHudDrawableReported=true;}
                }
                catch(Exception ex){Console.WriteLine($"POOLQA original-hud-drawable-unavailable {ex.GetType().Name}");originalHudDrawableReported=true;}
            }
            if(width>0&&height>0&&width*height<=4000000)
            {
                var hudPixels=new Microsoft.Xna.Framework.Color[width*height];
                if(hudProofTarget!=null)hudProofTarget.GetData(hudPixels);else GraphicsDevice.GetBackBufferData(hudPixels);
                (int x,int y,int w,int h,int count,int nearest) Find(byte r,byte g,byte b)
                {
                    int left=width,top=height,right=-1,bottom=-1,count=0,nearest=999;
                    for(int y=0;y<height;y++)for(int x=0;x<width;x++)
                    {
                        var p=hudPixels[y*width+x];int distance=Math.Max(Math.Abs(p.R-r),Math.Max(Math.Abs(p.G-g),Math.Abs(p.B-b)));
                        nearest=Math.Min(nearest,distance);if(distance>3)continue;
                        left=Math.Min(left,x);top=Math.Min(top,y);right=Math.Max(right,x);bottom=Math.Max(bottom,y);++count;
                    }
                    return (left,top,right-left+1,bottom-top+1,count,nearest);
                }
                var grid=Find(253,7,249);var literal=Find(3,252,19);
                if(grid.count<20||literal.count<20)
                {
                    var sc=app.mScreenScales.Scale(new TRect(12,15,19,13));
                    int px=Math.Clamp(sc.mX+sc.mWidth/2,0,width-1),py=Math.Clamp(sc.mY+sc.mHeight/2,0,height-1);
                    var color=hudPixels[py*width+px];var g=GlobalStaticVars.g;var cl=g.mClipRect;var scissor=GraphicsDevice.ScissorRectangle;var vp=GraphicsDevice.Viewport;int first=-1;for(int q=0;q<width;q++){var c=hudPixels[py*width+q];if(c.R+c.G+c.B>20){first=q;break;}}
                    Console.WriteLine($"POOLQA original-hud-debug {actualBoard.mMainCounter} {width} {height} grid={grid.count}/{grid.nearest}@{grid.x},{grid.y},{grid.w},{grid.h} literal={literal.count}/{literal.nearest}@{literal.x},{literal.y},{literal.w},{literal.h} expectedLiteral={px},{py} RGB={color.R},{color.G},{color.B} clip={cl.mX},{cl.mY},{cl.mWidth},{cl.mHeight} trans={g.mTransX},{g.mTransY} scissor={scissor.X},{scissor.Y},{scissor.Width},{scissor.Height} hard={g.IsHardWareClipping()} viewport={vp.X},{vp.Y},{vp.Width},{vp.Height} firstNonBlack={first}");
                }
                if(grid.count>=20&&literal.count>=20)
                {
                    var pos=actualBoard.GetAbsPos();int bx=actualBoard.GridToPixelX(2,1)+40,by=actualBoard.GridToPixelY(2,1)+40;
                    // Independently compute actual native widget point and both
                    // scaled endpoints. The red/green pixel observations above
                    // do not use the SDK's claimed mapping.
                    int x0=(int)pos.x+(int)(bx*Constants.S),y0=(int)pos.y+(int)(by*Constants.S);
                    int x1=(int)pos.x+(int)((bx+20)*Constants.S),y1=(int)pos.y+(int)((by+15)*Constants.S);
                    var expectedGrid=app.mScreenScales.Scale(new TRect(x0,y0,x1-x0,y1-y0));
                    var expectedLiteral=app.mScreenScales.Scale(new TRect(12,15,19,13));
                    Console.WriteLine(FormattableString.Invariant($"POOLQA original-hud-pixels {width} {height} {app.mScreenScales.mScaleFactor} {app.mScreenScales.mTransX} {app.mScreenScales.mTransY} {grid.x} {grid.y} {grid.w} {grid.h} {grid.count} {expectedGrid.mX} {expectedGrid.mY} {expectedGrid.mWidth} {expectedGrid.mHeight} {literal.x} {literal.y} {literal.w} {literal.h} {literal.count} {expectedLiteral.mX} {expectedLiteral.mY} {expectedLiteral.mWidth} {expectedLiteral.mHeight}"));
                    Console.WriteLine($"POOLQA original-hud-surface {(hudProofTarget!=null?"render-target":"default-framebuffer")}");
                    originalHudPixelsProof=true;
                }
            }
        }
        if(Environment.GetEnvironmentVariable("PVZ_HUD_QA")!="1"||!fixtureReady)return;
        int w=GraphicsDevice.PresentationParameters.BackBufferWidth,h=GraphicsDevice.PresentationParameters.BackBufferHeight;
        if(w<=0||h<=0||w*h>4000000)return;
        var pixels=new Microsoft.Xna.Framework.Color[w*h];
        try{GraphicsDevice.GetBackBufferData(pixels);}
        catch(Exception ex){Console.WriteLine($"POOLQA hudcapture-unsupported {ex.GetType().Name}");return;}
        int magenta=pixels.Count(p=>p.R>=250&&p.G<=5&&p.B>=250);
        int green=pixels.Count(p=>p.R<=5&&p.G>=250&&p.B>=12&&p.B<=22);
        int blue=pixels.Count(p=>p.R>=12&&p.R<=22&&p.G<=5&&p.B>=250);
        Console.WriteLine($"POOLQA hudpixels {GlobalStaticVars.gLawnApp.mBoard.mMainCounter} {w} {h} {magenta} {green} {blue}");
    }
    protected override void Update(GameTime t)
    {
        if(ReplayQaBeforeUpdate())return;
        base.Update(t);
        if(ExactServiceOnly)return;
        if(clock.Elapsed.TotalMinutes > 6) { Exit(); return; }
        var app = GlobalStaticVars.gLawnApp;
        if(app == null) return;
        if(Environment.GetEnvironmentVariable("PVZ_PRIVATE_TERMINAL_QA")=="1"&&app.mBoard is Board terminal)
        {
            if(fixtureReady&&!privateTerminalSpawn&&app.mGameScene==GameScenes.Playing&&terminal.mMainCounter>=20)
            {
                // Isolated one-time near-house placement of a real normal zombie;
                // natural subsequent updates, not a synthetic BoardResult or death call.
                privateTerminalSpawn=true;
                var z=terminal.AddZombieInRow(ZombieType.Normal,0,0);
                z.mPosX=1f;z.mX=1;
                Console.WriteLine($"POOLQA terminal-initial {terminal.mMainCounter} {z.mPosX} {z.mVelX}");
            }
            if(!privateTerminalProof&&app.mGameScene==GameScenes.ZombiesWon&&app.mBoardResult==BoardResult.Lost)
            {
                privateTerminalProof=true;
                Console.WriteLine($"POOLQA terminal-native {terminal.mMainCounter} {terminal.mChallenge.mSurvivalStage} {terminal.mCurrentWave} {terminal.mSunMoney} {terminal.GetSurvivalFlagsCompleted()} {app.mGameScene} {app.mBoardResult}");
            }
        }

        if(!privateStartupSunReported&&Environment.GetEnvironmentVariable("PVZ_STARTUP_SUN_QA")=="1"&&app.mGameScene==GameScenes.LevelIntro&&app.mSeedChooserScreen!=null&&app.mBoard is Board chooserBoard)
        {
            privateStartupSunReported=true;
            Console.WriteLine($"POOLQA startup-native {chooserBoard.mMainCounter} {chooserBoard.mChallenge.mSurvivalStage} {chooserBoard.mSunMoney}");
        }

        if(started&&!fixtureReady&&!privateRosterPrepared&&app.mGameScene==GameScenes.LevelIntro&&app.mBoard?.mCutScene?.mPlacedZombies==true&&
            Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_ROSTER_QA")=="1"&&app.mSeedChooserScreen!=null)
        {
            var board=app.mBoard;privateRosterPrepared=true;
            // Isolated test-only starting condition: high round, never a real save.
            board.mChallenge.mSurvivalStage=1000;board.InitZombieWaves();
            board.RemoveCutsceneZombies();board.ProcessDeleteQueue();
            board.mCutScene.mPlacedZombies=false;board.mCutScene.PlaceStreetZombies();
            Console.WriteLine($"POOLQA private-roster-ready {board.mChallenge.mSurvivalStage} {board.mNumWaves}");
        }
        if(started && !fixtureReady && app.mGameScene==GameScenes.LevelIntro && app.GetDialogCount()==1 && clock.ElapsedMilliseconds>next)
        {
            foreach(int id in new[]{16,28}) if(app.GetDialog(id) is LawnDialog d && d.mLawnYesButton is {mVisible:true,mDisabled:false} yes)
            {
                var pos=yes.GetAbsPos();int x=(int)pos.x+yes.mWidth/2,y=(int)pos.y+yes.mHeight/2;
                var wm=app.mWidgetManager;wm.MouseMove(x,y);wm.MouseDown(x,y,1);wm.MouseUp(x,y,1);
                Console.WriteLine($"POOLQA ordinary warning acknowledged {id}");next=clock.ElapsedMilliseconds+300;return;
            }
        }
        if (fixtureReady && app.mGameScene == GameScenes.Playing && app.mBoard != null)
        {
            if(ReplayQaAfterUpdate(app))return;
            if(!privateFlagWavelengthStarted&&app.mBoard.mMainCounter>=10&&Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_FLAG_WAVELENGTH_QA")=="1")
            {
                // Let actual chooser verification bind wave0 first. Then set
                // the starting wave once in this explicitly disposable fixture.
                app.mBoard.mCurrentWave=8;privateFlagWavelengthStarted=true;
                Console.WriteLine("POOLQA forced-wavelength-test-start wave8");
            }
            if(privateRosterPrepared&&!privateRosterSpawnReported&&app.mBoard.mCurrentWave==1)
            {
                privateRosterSpawnReported=true;
                var types=app.mBoard.mZombies.Where(z=>!z.mDead&&z.mFromWave==0).Select(z=>(int)z.mZombieType).OrderBy(x=>x).ToArray();
                Console.WriteLine($"POOLQA private-roster-spawn {app.mBoard.mMainCounter} {string.Join(",",types)}");
            }
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_REJECT_QA")=="1"&&app.mBoard.mMainCounter<=20)
            {
                var b=app.mBoard;
                foreach(var kind in b.mSeedBank.mSeedPackets.Take(b.mSeedBank.mNumPackets).Select(p=>p.mPacketType==SeedType.Imitater?p.mImitaterType:p.mPacketType).Distinct().Where(k=>(int)k>=0&&(int)k<48))
                {
                    var cells=new System.Text.StringBuilder();
                    for(int row=0;row<6;row++)for(int col=0;col<9;col++)
                        cells.Append("0123456789ABCD"[(int)b.CanPlantAt(col,row,kind)]);
                    Console.WriteLine($"POOLQA reject-native {b.mMainCounter} {(int)kind} {cells}");
                }
            }
            ObservePrivateMods(app);
            ObserveAsh(app.mBoard);
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_ORIGINAL_FULL_PLANTS_QA")=="1")
            {
                foreach(var p in app.mBoard.mPlants.Where(p=>!p.mDead&&!p.mSquished&&p.mPlantHealth>0))
                {
                    var id=typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(p);
                    var rect=p.GetPlantRect();
                    Console.WriteLine(FormattableString.Invariant($"POOLQA native-plant-details {app.mBoard.mMainCounter} {id} {(int)p.mSeedType} {p.mRow} {p.mPlantCol} {p.mPlantHealth} {p.mPlantMaxHealth} {(p.mIsAsleep?1:0)} {p.mX} {p.mY} {rect.mX} {rect.mY} {rect.mWidth} {rect.mHeight} {(int)p.mState} {p.mStateCountdown} {(int)p.mOnBungeeState}"));
                }
            }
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
                // Normal fog fixture leaves all game state untouched. The ash QA mode
                // alone sets a finite disposable starting budget before observations.
                if(Environment.GetEnvironmentVariable("PVZ_DSL_ASH_QA")=="1")b.mSunMoney=1500; // isolated finite setup only
                if(Environment.GetEnvironmentVariable("PVZ_QA_ASH_OVERLAP_FIXTURE")=="1"){
                    // Synthetic isolated starting formation only; from here the
                    // Squash must naturally find/attack the nearby zombie.
                    // Match an established survival round with the Ice card ready.
                    // Set its starting cooldown only; native card use/receipt is not faked.
                    var ice=b.mSeedBank.mSeedPackets.Take(b.mSeedBank.mNumPackets).Single(p=>p.mPacketType==SeedType.Iceshroom);
                    ice.mRefreshCounter=ice.mRefreshTime;
                    var squash=b.AddPlant(8,0,SeedType.Squash,SeedType.None);
                    var target=b.AddZombieInRow(ZombieType.Normal,0,0);
                    target.mPosX=squash.mX+65;target.mX=(int)target.mPosX;
                    Console.WriteLine($"POOLQA ash-overlap-start {b.mMainCounter} {squash.mX} {target.mPosX}");
                }
                if(Environment.GetEnvironmentVariable("PVZ_COBSTATE_FOG_QA")=="1"){
                    // Independent disposable setup only. Use actual displayed
                    // fog visibility to choose one clear and one obscured cob.
                    var visibility=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.OrdinaryGridVisibility",true);
                    var clear=(bool[])visibility.GetMethod("CaptureColumns",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{app,b});
                    int shown=Enumerable.Range(0,8).First(i=>clear[i]&&clear[i+1]);
                    int obscured=Enumerable.Range(0,8).Last(i=>!clear[i]&&!clear[i+1]);
                    foreach(var col in new[]{shown,obscured}){
                        b.AddPlant(col,2,SeedType.Lilypad,SeedType.None);
                        b.AddPlant(col+1,2,SeedType.Lilypad,SeedType.None);
                        var cob=b.AddPlant(col,2,SeedType.Cobcannon,SeedType.None);
                        Console.WriteLine($"POOLQA cobstate test-only seed row=3 col={col+1} actual-visible={col==shown} nativePhase={cob.mState}");
                    }
                }
                if(Environment.GetEnvironmentVariable("PVZ_AVZ_ORIGINAL_FULL_PLANTS_QA")=="1")
                {
                    // Disposable setup only: real owner plants deep in fog,
                    // plus a genuine native BungeeLiftTarget witness that
                    // remains alive but is excluded by ordinary VisiblePlant.
                    b.AddPlant(8,4,SeedType.Tallnut,SeedType.None);
                    b.AddPlant(8,5,SeedType.Puffshroom,SeedType.None);
                    var held=b.AddPlant(0,5,SeedType.Peashooter,SeedType.None);
                    var thief=b.AddZombieInRow(ZombieType.Bungee,5,0);
                    thief.mTargetCol=0;thief.mRow=5;
                    thief.BungeeStealTarget();
                    if(thief.mTargetPlantID!=held)throw new Exception("native bungee did not grab expected plant");
                    thief.BungeeLiftTarget();
                    thief.mZombiePhase=ZombiePhase.BungeeRising;thief.mAltitude=0;
                    if(held.mOnBungeeState!=PlantOnBungeeState.RisingWithBungee)throw new Exception("native bungee did not lift expected plant");
                    Console.WriteLine($"POOLQA native-plant-lift {typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(held)}");
                }
                if(Environment.GetEnvironmentVariable("PVZ_DSL_EFFECT_HIDDEN_QA")=="1"){
                    var visibility=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.OrdinaryGridVisibility",true);
                    var clear=(bool[])visibility.GetMethod("CaptureColumns",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{app,b});
                    int col=Array.FindLastIndex(clear,x=>!x);if(col<0)throw new Exception("no genuinely hidden native fog cell");
                    var ice=b.AddPlant(col,0,SeedType.Iceshroom,SeedType.None);
                    if(ice.mIsAsleep)throw new Exception("night ash fixture unexpectedly sleeping");
                    Console.WriteLine($"POOLQA hidden-effect-fixture {col+1} visible={clear[col]}");
                }
                if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MODS_FIXTURE")=="1")
                {
                    b.AddPlant(2,0,SeedType.Peashooter,SeedType.None);
                    b.AddPlant(1,1,SeedType.Sunshroom,SeedType.None);
                    var yeti=b.AddZombieInRow(ZombieType.Yeti,0,0);yeti.mPosX=450;yeti.mX=450;yeti.mBodyHealth=1;
                    b.SaveGame("userdata/phase49-baseline.dat");
                    app.mProfileMgr.Save();
                }
                if(Environment.GetEnvironmentVariable("PVZ_AVZ_TEMPORAL_STRATEGY_QA")=="1")
                {
                    // One-time disposable initial state; no ongoing mutation.
                    b.mSunMoney=1500;
                    var basePlant=b.AddPlant(0,4,SeedType.Peashooter,SeedType.None);
                    var shell=b.AddPlant(0,4,SeedType.Pumpkinshell,SeedType.None);
                    var jack=b.AddZombieInRow(ZombieType.JackInTheBox,5,0);
                    jack.mPosX=700+Constants.BOARD_EXTRA_ROOM;jack.mX=(int)jack.mPosX;
                    // Exercise real native popping transition in a controlled initial state.
                    jack.mPhaseCounter=0;jack.UpdateZombieJackInTheBox();
                    var eater=b.AddZombieInRow(ZombieType.Normal,4,0);
                    eater.mPosX=shell.mX+40;eater.mX=(int)eater.mPosX;
                    int loops=0;
                    while(shell.mPlantHealth>=1900&&loops++<1000)eater.EatPlant(shell);
                    if(shell.mPlantHealth<=0||shell.mPlantHealth>=1900||basePlant.mPlantHealth<=0)
                        throw new Exception("native bite setup did not create a worn live shell");
                    eater.StopEating();eater.mPosX=1000+Constants.BOARD_EXTRA_ROOM;eater.mX=(int)eater.mPosX;
                    Console.WriteLine($"POOLQA temporal-initial-jack {jack.mZombiePhase} {jack.mPhaseCounter} shell={shell.mPlantHealth} base={basePlant.mPlantHealth} bites={loops}");
                }
                if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_ZAMBONI_QA")=="1")
                {
                    // Initial empty-lawn trajectory fixture only. Native
                    // movement and ice simulation proceed normally thereafter.
                    int[] rows={0,1,4};float[] lawn={790f,620f,435f};
                    for(int i=0;i<rows.Length;i++)
                    {
                        var z=b.AddZombieInRow(ZombieType.Zamboni,rows[i],0);
                        z.mPosX=lawn[i]+Constants.BOARD_EXTRA_ROOM;z.mX=(int)z.mPosX;
                    }
                    var damaged=b.AddZombieInRow(ZombieType.Zamboni,5,0);
                    damaged.mPosX=900+Constants.BOARD_EXTRA_ROOM;damaged.mX=(int)damaged.mPosX;
                    damaged.TakeDamage(10,1U<<(int)DamageFlags.Spike);
                    if(!damaged.mFlatTires)throw new Exception("native spike did not produce flat tires");
                    Console.WriteLine($"POOLQA zamboni-flat-id {typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(damaged)}");
                }
                if(Environment.GetEnvironmentVariable("PVZ_GRID_CENTER_QA")=="1")
                    for(int row=0;row<(b.StageHas6Rows()?6:5);row++)for(int col=0;col<9;col++)
                        Console.WriteLine($"POOLQA gridcenter {row+1} {col+1} {b.GridToPixelX(col,row)+40} {b.GridToPixelY(col,row)+40}");
                fixtureReady = true;
                Console.WriteLine($"FOGQA initial {b.mMainCounter} {b.mSunMoney} {b.mPlants.Count}");
                return;
            }
            if (app.mGameMode != GameMode.SurvivalEndlessStage3 || !b.StageHasPool() || b.StageIsNight())
                throw new Exception("Wrong pool fixture mode");
            b.mSunMoney = low?25:1500;
            if(Environment.GetEnvironmentVariable("PVZ_DSL_ASH_STORED_QA")=="1"){if(low)throw new Exception("wrong stored ice fixture");var stored=b.AddPlant(0,1,SeedType.Iceshroom,SeedType.None);if(!stored.mIsAsleep)throw new Exception("expected ordinary daytime dormant ice");}
            b.AddPlant(2, 0, SeedType.Cobcannon, SeedType.None);
            b.AddPlant(2, 4, SeedType.Cobcannon, SeedType.None);
            // One-time preformed, worn defense fixture; no post-start HP edits.
            b.AddPlant(2,1,SeedType.Wallnut,SeedType.None).mPlantHealth=100;
            b.AddPlant(3,1,SeedType.Peashooter,SeedType.None);
            b.AddPlant(3,1,SeedType.Pumpkinshell,SeedType.None).mPlantHealth=100;
            if(Environment.GetEnvironmentVariable("PVZ_HELD_REMOVAL_AMBIGUOUS_QA")=="1")
            {
                // Deliberately malformed initial cell only, for a private
                // read-only fail-closed ambiguity test. No battle mutation.
                var first=b.AddPlant(0,1,SeedType.Sunflower,SeedType.None);
                var second=b.AddPlant(0,1,SeedType.Sunflower,SeedType.None);
                if(ReferenceEquals(first,second)||first.mDead||second.mDead)throw new Exception("ambiguous fixture did not create two live objects");
            }
            if(Environment.GetEnvironmentVariable("PVZ_LAYER_SHOVEL_QA")=="1"){
                b.AddPlant(4,1,SeedType.Peashooter,SeedType.None);
                b.AddPlant(4,1,SeedType.Pumpkinshell,SeedType.None);
                foreach(var p in b.mPlants)Console.WriteLine($"POOLQA plantpos {typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(p)} {p.mX} {p.mY}");
            }
            b.AddPlant(1,5,SeedType.Garlic,SeedType.None).mPlantHealth=100;
            // The original long initial ice recharge is 3500+1 updates.
            // A legal prebuilt defense keeps the test alive, not a timer edit.
            for(int row=0;row<6;row++)for(int col=5;col<=6;col++)
            {
                if(row==0&&Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MAID_FIXTURE")=="1")continue;
                if((row!=2&&row!=3)&&Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MOTION_NEAR")=="1")continue;
                if(row==2||row==3)b.AddPlant(col,row,SeedType.Lilypad,SeedType.None);
                b.AddPlant(col,row,SeedType.Peashooter,SeedType.None);
            }
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_ORIGINAL_COORD_QA")=="1")
            {
                // Test the original 520px lawn-space threshold on opposite
                // sides using true native entities and the native board origin.
                for(int i=0;i<2;i++)
                {
                    var z=b.AddZombieInRow(ZombieType.Normal,i,0);
                    z.mPosX=Constants.BOARD_EXTRA_ROOM+(i==0?519f:521f);z.mX=(int)z.mPosX;
                }
            }
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_DETAIL_QA")=="1")
            {
                // Isolated initial game state only. Exercise actual native
                // initialized Jack countdown, body animation and chill/butter.
                var types=new[]{ZombieType.JackInTheBox,ZombieType.Gargantuar,ZombieType.Normal,ZombieType.Football,ZombieType.Pail};
                int[] rows={0,1,4,5,0};
                for(int i=0;i<types.Length;i++)
                {
                    var z=b.AddZombieInRow(types[i],rows[i],0);z.mPosX=1150;z.mX=1150;
                    if(i==2)z.ApplyChill(false);
                    if(i==3)z.ApplyButter();
                    if(i==4&&!z.HitIceTrap())throw new Exception("native ice trap setup refused");
                }
            }
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_ORIGINAL_EXTRAS_QA")=="1")
            {
                // Separate actual chewing witness; initial isolated QA only.
                // Use native EatPlant rather than writing mIsEating. The
                // ordinary board advances and determines its own later state.
                var plant=b.AddPlant(8,4,SeedType.Wallnut,SeedType.None);
                var eater=b.AddZombieInRow(ZombieType.Normal,4,0);
                eater.mPosX=plant.mX+20;eater.mX=(int)eater.mPosX;
                eater.EatPlant(plant);
                if(!eater.mIsEating)throw new Exception("native chew setup refused");
                Console.WriteLine($"POOLQA extras-eater {typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(eater)}");
            }
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_ARMOR_QA")=="1")
            {
                // Dedicated initially off-screen entities. Use actual native
                // constructor and native damage, never write an armor observation.
                var types=new[]{ZombieType.Normal,ZombieType.TrafficCone,ZombieType.Pail,ZombieType.Door,ZombieType.Football,ZombieType.Gargantuar};
                for(int i=0;i<types.Length;i++)
                {
                    var z=b.AddZombieInRow(types[i],i,0);z.mPosX=1150;z.mX=1150;
                    if(types[i] is ZombieType.Door or ZombieType.Football)z.TakeDamage(123,0);
                    Console.WriteLine($"POOLQA armor-native type={(int)types[i]} id={typeof(GameObject).GetProperty("ControlId",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(z)} helm={z.mHelmHealth} shield={z.mShieldHealth}");
                }
            }
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MOTION_FIXTURE")=="1")
            {
                var types=new[]{ZombieType.Normal,ZombieType.TrafficCone,ZombieType.Pail,ZombieType.Door};
                var rows=new[]{0,1,4,5};
                for(int i=0;i<4;i++)
                {
                    var z=b.AddZombieInRow(types[i],rows[i],0);
                    z.mPosX=Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MOTION_NEAR")=="1"?850:1150;z.mX=(int)z.mPosX;
                }
                var bitten=b.AddPlant(2,0,SeedType.Wallnut,SeedType.None);
                var eater=b.AddZombieInRow(ZombieType.Normal,0,0);
                eater.mPosX=bitten.mX+40;eater.mX=(int)eater.mPosX;
                var chilled=b.AddZombieInRow(ZombieType.Normal,1,0);chilled.mPosX=1000;chilled.mX=1000;chilled.mChilledCounter=300;
                var frozen=b.AddZombieInRow(ZombieType.Normal,4,0);frozen.mPosX=1000;frozen.mX=1000;frozen.mIceTrapCounter=300;
            }
            if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MAID_FIXTURE")=="1")
            {
                var dancer=b.AddZombieInRow(ZombieType.Dancer,0,0);
                if(Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_MAID_MISSING_QA")=="1")
                {
                    // One-time test setup of a regular dancer with missing
                    // followers. Nothing edits its counters/phase afterward.
                    dancer.mPosX=650;dancer.mX=650;dancer.mZombiePhase=ZombiePhase.DancerDancingLeft;
                }
                Console.WriteLine($"POOLQA maid-seeded {dancer.mPosX} {dancer.mZombiePhase}");
            }
            if(Environment.GetEnvironmentVariable("PVZ_GRID_CENTER_QA")=="1")
                for(int row=0;row<(b.StageHas6Rows()?6:5);row++)for(int col=0;col<9;col++)
                    Console.WriteLine($"POOLQA gridcenter {row+1} {col+1} {b.GridToPixelX(col,row)+40} {b.GridToPixelY(col,row)+40}");
            fixtureReady = true;
            Console.Error.WriteLine($"POOL TEST FIXTURE: natural simulation, initial sun {b.mSunMoney}, two seeded cobs and worn defensive plants, normal first aid purchased; no clock or combat state edits thereafter");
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
            app.mPlayerInfo.mPurchases[21] = Environment.GetEnvironmentVariable("PVZ_AVZ_PRIVATE_ROSTER_QA")=="1"?4:3;
            app.mPlayerInfo.mPurchases[29] = 1; // normal Wall-nut First Aid purchase
            app.KillGameSelector();
            started = true;
            app.PreNewGame(fog ? GameMode.SurvivalEndlessStage4 : GameMode.SurvivalEndlessStage3, false);
        }
    }
}
