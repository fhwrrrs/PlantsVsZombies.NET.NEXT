using System;
using System.IO;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Reuse the existing disposable PoolSmoke setup. Only add a test-owned
// notification that the native chooser actually exists before first request.
sealed class FEUseCardPool : PoolSmoke
{
    bool ready;
    static void Main(string[] args)
    {
        if(args.Length!=2||args[1]!="--isolated-pool-fixture"||Directory.Exists(args[0]))
            throw new ArgumentException("new disposable save path and pool fixture only");
        using var game=new FEUseCardPool();
        game.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.GetFullPath(args[0])};
        var bridge=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)bridge.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))
            throw new Exception("parent pipes required");
        game.Run();
    }
    protected override void Update(GameTime time)
    {
        base.Update(time);
        var app=GlobalStaticVars.gLawnApp;
        if(!ready&&app?.mGameScene==GameScenes.LevelIntro&&app.mSeedChooserScreen!=null)
        {
            Console.WriteLine("FEQA_CHOOSER_READY");
            Console.Out.Flush();
            ready=true;
        }
    }
}
