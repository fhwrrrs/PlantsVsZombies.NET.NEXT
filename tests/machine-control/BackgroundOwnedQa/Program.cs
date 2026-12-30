using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Diagnostics;
using Microsoft.Xna.Framework;
using Lawn;
using Sexy;
class BackgroundQa : PoolSmoke {
    const string sdl="libSDL2-2.0.so.0";
    [DllImport(sdl)]static extern uint SDL_GetWindowID(IntPtr w);
    [DllImport(sdl)]static extern uint SDL_GetWindowFlags(IntPtr w);
    [DllImport(sdl)]static extern IntPtr SDL_GetKeyboardFocus();
    [DllImport(sdl)]static extern IntPtr SDL_CreateWindow(string name,int x,int y,int w,int h,uint flags);
    [DllImport(sdl)]static extern void SDL_ShowWindow(IntPtr w);
    [DllImport(sdl)]static extern void SDL_HideWindow(IntPtr w);
    [DllImport(sdl)]static extern void SDL_MinimizeWindow(IntPtr w);
    [DllImport(sdl)]static extern void SDL_RestoreWindow(IntPtr w);
    [DllImport(sdl)]static extern void SDL_DestroyWindow(IntPtr w);
    IntPtr target,other; int completedPresents,draws,phase,n,last=-2; GameScenes? lastScene; long next; static string folder; static StreamWriter log;
    static bool manual;
    static void Main(string[] args) {
        folder=args[0]; if(Directory.Exists(folder))throw new Exception("New disposable directory required");
        Directory.CreateDirectory(folder);
        manual=args[1]=="manual";
        using var game=new BackgroundQa();
        game.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.Combine(folder,"fresh")};
        var t=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        if(!(bool)t.GetMethod("StartBackgroundV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("pipe");
        log=new StreamWriter(Path.Combine(folder,"samples.csv")){AutoFlush=true};
        log.WriteLine("seconds,tick,active,window,flags,focus,draws,completedPresents,phase,scene,dialogs,chooserMouse,chooserDisabled,appCounter");
        try{game.Run();}finally{log.Dispose();if(game.other!=IntPtr.Zero)SDL_DestroyWindow(game.other);}
    }
    protected override void BeforeQaNewGame(LawnApp a){a.SetMusicVolume(.01);a.SetSfxVolume(.01);}
    void Blur(){if(other==IntPtr.Zero)other=SDL_CreateWindow("First-party independent SDL window",0,0,160,90,8);if(other==IntPtr.Zero)throw new Exception("second window");SDL_ShowWindow(other);if(SDL_GetKeyboardFocus()!=other)throw new Exception("second window not focused");}
    void Focus(){SDL_HideWindow(other);SDL_HideWindow(target);SDL_ShowWindow(target);if(SDL_GetKeyboardFocus()!=target)throw new Exception("target not focused");}
    protected override void Draw(GameTime t){base.Draw(t);draws++;}
    protected override void EndDraw(){base.EndDraw();completedPresents++;}
    protected override void Update(GameTime t){
        if(target==IntPtr.Zero){target=SDL_GetKeyboardFocus();if(target!=IntPtr.Zero)Blur();}
        base.Update(t);
        var a=GlobalStaticVars.gLawnApp;var b=a?.mBoard;
        int tick=a?.mGameScene==GameScenes.Playing?b?.mMainCounter??-1:-1;
        if(target!=IntPtr.Zero&&!ExactServiceOnly&&(tick!=last||a?.mGameScene!=lastScene||Stopwatch.GetTimestamp()>next)){
            last=tick;lastScene=a?.mGameScene;next=Stopwatch.GetTimestamp()+Stopwatch.Frequency;
            log.WriteLine(FormattableString.Invariant($"{Stopwatch.GetTimestamp()/(double)Stopwatch.Frequency:F6},{tick},{IsActive},{SDL_GetWindowID(target)},{SDL_GetWindowFlags(target)},{SDL_GetWindowID(SDL_GetKeyboardFocus())},{draws},{completedPresents},{phase},{a?.mGameScene},{a?.GetDialogCount()},{a?.mSeedChooserScreen?.mMouseVisible},{a?.mSeedChooserScreen?.mDisabled},{a?.mAppCounter}"));
        }
        if(!manual&&tick>=0&&target!=IntPtr.Zero){
            if(phase==0&&tick>=350){phase++;Focus();}
            else if(phase==1&&tick>=420){phase++;Blur();}
            else if(phase==2&&tick>=500){phase++;SDL_HideWindow(target);}
            else if(phase==3&&tick>=850){phase++;SDL_ShowWindow(target);SDL_HideWindow(other);Blur();SDL_MinimizeWindow(target);}
            else if(phase==4&&tick>=1000){phase++;SDL_RestoreWindow(target);Focus();}
        }
        var cmd=Path.Combine(folder,"cmd"+n);
        if(!File.Exists(cmd))return;var op=File.ReadAllText(cmd).Trim();if(op=="")return;
        if(op=="focus")Focus();else if(op=="blur")Blur();else if(op=="hide")SDL_HideWindow(target);else if(op=="space"){a.mWidgetManager.KeyDown(KeyCode.Space);a.mWidgetManager.KeyUp(KeyCode.Space);}
        else if(op=="exit")Exit();
        File.WriteAllText(Path.Combine(folder,"ack"+n++),op);
    }
}
