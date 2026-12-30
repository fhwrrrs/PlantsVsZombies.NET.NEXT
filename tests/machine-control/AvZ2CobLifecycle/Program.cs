using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;
// Independent fixture inherits ordinary PoolSmoke setup. UI pause/resume uses
// the normal Space key; no direct pause flag, wave/tick or cooldown writes.
class NativeLifecycleQa : PoolSmoke
{
    readonly Stopwatch clock=Stopwatch.StartNew();
    int firstWave=-1, lastReport=-1;
    long pausedAt=-1;
    bool resumed;
    bool PauseCase=>Environment.GetEnvironmentVariable("PVZ_QA_COB_LIFECYCLE")=="epoch-pause";
    static void Main(string[] args)
    {
        if(args.Length!=2||args[1]!="--isolated-pool-fixture"||Directory.Exists(args[0])||!Path.IsPathFullyQualified(args[0]))
            throw new ArgumentException("new disposable absolute save path required");
        using var game=new NativeLifecycleQa();
        game.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=args[0]};
        var bridge=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)bridge.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))
            throw new Exception("parent controller pipes required");
        game.Run();
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);
        if(ExactServiceOnly)return;
        var a=GlobalStaticVars.gLawnApp;var b=a?.mBoard;
        if(a?.mGameScene!=GameScenes.Playing||b==null)return;
        int tick=b.mMainCounter;
        if(b.mCurrentWave==1&&firstWave<0)firstWave=tick;
        if(tick%20==0&&lastReport!=tick){
            lastReport=tick;
            Console.WriteLine($"POOLQA lifecycle-clock {tick} {b.mCurrentWave} {b.mPaused} {b.mProjectiles.Count(p=>!p.mDead&&p.mProjectileType==ProjectileType.Cobbig)}");
        }
        if(!PauseCase||resumed||firstWave<0)return;
        if(pausedAt<0&&tick>=firstWave+35){
            if(!a.CanPauseNow())throw new InvalidOperationException("ordinary pause unexpectedly unavailable");
            a.mWidgetManager.KeyDown(KeyCode.Space);a.mWidgetManager.KeyUp(KeyCode.Space);
            if(!b.mPaused)throw new InvalidOperationException("ordinary Space did not pause board");
            pausedAt=clock.ElapsedMilliseconds;
            Console.WriteLine($"POOLQA lifecycle-pause {tick}");
        }
        else if(pausedAt>=0&&clock.ElapsedMilliseconds-pausedAt>=1500){
            a.mWidgetManager.KeyDown(KeyCode.Space);a.mWidgetManager.KeyUp(KeyCode.Space);
            if(b.mPaused)throw new InvalidOperationException("ordinary Space did not resume board");
            resumed=true;
            Console.WriteLine($"POOLQA lifecycle-resume {b.mMainCounter}");
        }
    }
}
