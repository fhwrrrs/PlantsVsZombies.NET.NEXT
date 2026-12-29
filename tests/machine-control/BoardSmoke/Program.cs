using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using Lawn;
using Sexy;
using Microsoft.Xna.Framework;

// Test-only UI driver for loading/menu/profile entry. After 1-1 begins only stdio plays.
class BoardSmoke : Sexy.Main
{
    readonly Stopwatch clock = Stopwatch.StartNew();
    long next;
    bool named, started;
    static void Main(string[] args)
    {
        if ((args.Length != 1 && !(args.Length == 2 && args[1] == "v2")) || Directory.Exists(args[0])) throw new Exception("Supply a NEW disposable save path");
        using var game = new BoardSmoke();
        game.mGameConfig = new LawnGameConfig { mIronpythonEnabled = false, mStoragePath = Path.GetFullPath(args[0]) };
        var t = typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge", true);
        if (!(bool)t.GetMethod(args.Length == 2 ? "StartV2" : "Start", BindingFlags.Static | BindingFlags.NonPublic).Invoke(null,null))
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
        if(clock.Elapsed.TotalMinutes > 4) { Exit(); return; }
        if(clock.ElapsedMilliseconds < next) return;
        next = clock.ElapsedMilliseconds + 800;
        var app = GlobalStaticVars.gLawnApp;
        if(app == null) return;
        if(app.mGameScene == GameScenes.Loading) Click(app,401,437);
        else if(app.mGameScene == GameScenes.Menu && app.GetDialogCount() != 0 && app.mPlayerInfo == null)
        {
            if(!named) foreach(char c in "ControlQA") app.mWidgetManager.KeyChar(new SexyChar(c));
            named = true;
            Click(app,389,380);
        }
        else if(!started && app.mGameScene == GameScenes.Menu && app.GetDialogCount() == 0 && app.mPlayerInfo != null)
        { Click(app,565,89); started = app.mBoard != null; }
    }
}
