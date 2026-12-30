using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Diagnostics;
using Microsoft.Xna.Framework;
using Lawn;
using Sexy;
class FocusQa : PoolSmoke {
    const string sdl="libSDL2-2.0.so.0";
    [DllImport(sdl)]static extern IntPtr SDL_GetWindowFromID(uint id);
    [DllImport(sdl)]static extern uint SDL_GetWindowID(IntPtr w);
    [DllImport(sdl)]static extern uint SDL_GetWindowFlags(IntPtr w);
    [DllImport(sdl)]static extern IntPtr SDL_GetKeyboardFocus();
    [DllImport(sdl)]static extern IntPtr SDL_CreateWindow(string name,int x,int y,int w,int h,uint flags);
    [DllImport(sdl)]static extern void SDL_ShowWindow(IntPtr w);
    [DllImport(sdl)]static extern void SDL_HideWindow(IntPtr w);
    [DllImport(sdl)]static extern void SDL_DestroyWindow(IntPtr w);
    static IntPtr other;
    static bool plain;
    static readonly int[] deck={1,16,34,47,35,14,62,0,3};
    static readonly MethodInfo deckRequest=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.DeckControl").GetMethod("Request",BindingFlags.Static|BindingFlags.NonPublic);
    static int picked;
    static string folder; static StreamWriter w; static int n; static uint windowId; static long next;
    static void Main(string[] a){
        folder=a[0];Directory.CreateDirectory(folder);
        using var game=new FocusQa();
        game.mGameConfig=new LawnGameConfig{mIronpythonEnabled=false,mStoragePath=Path.Combine(folder,"fresh")};
        var b=typeof(LawnApp).Assembly.GetType("Lawn.MachineControl.GameBridge",true);
        plain=a[1]=="plain";
        if(a[1]=="private"){
            if(!(bool)b.GetMethod("StartPrivateAvzV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{game.mGameConfig.mStoragePath}))throw new Exception("private precondition");
        }else if(!plain && !(bool)b.GetMethod("StartV2",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null))throw new Exception("pipe");
        w=new StreamWriter(Path.Combine(folder,"samples.csv")){AutoFlush=true};
        w.WriteLine("time,IsActive,tick,paused,dialogs,scene,windowID,flags,keyboardFocusWindowId,uiKeySpace,logicalRate");
        try{game.Run();}finally{w.Dispose();}
    }
    protected override void BeforeQaNewGame(LawnApp a){a.SetMusicVolume(.01);a.SetSfxVolume(.01);}
    protected override void Update(GameTime time){
        base.Update(time);
        var a=GlobalStaticVars.gLawnApp; var b=a?.mBoard;
        // No stdio host is opened in plain mode. Use standard native chooser
        // button validation for fixture setup only; stop touching inputs once Playing.
        if(plain && a?.mSeedChooserScreen!=null && a.mGameScene==GameScenes.LevelIntro && picked<=deck.Length){
            string k=picked<deck.Length?"deckpick "+deck[picked]:"deckstart";
            var reply=deckRequest.Invoke(null,new object[]{a,k});
            if((bool)reply.GetType().GetProperty("ok").GetValue(reply))picked++;
        }
        var focused=SDL_GetKeyboardFocus(); if(windowId==0 && focused!=IntPtr.Zero)windowId=SDL_GetWindowID(focused); var h=SDL_GetWindowFromID(windowId);
        if(Stopwatch.GetTimestamp()>next){
            next=Stopwatch.GetTimestamp()+Stopwatch.Frequency/10;
            w.WriteLine($"{Stopwatch.GetTimestamp()/(double)Stopwatch.Frequency:F6},{IsActive},{b?.mMainCounter??-1},{b?.mPaused},{a?.GetDialogCount()},{a?.mGameScene},{(h!=IntPtr.Zero?SDL_GetWindowID(h):0)},{(h!=IntPtr.Zero?SDL_GetWindowFlags(h):0)},{(focused==IntPtr.Zero?0:SDL_GetWindowID(focused))},{a?.mWidgetManager?.mKeyDown[32]},{TargetElapsedTime.TotalMilliseconds}");
        }
        string cmd=Path.Combine(folder,"cmd"+n);
        if(!File.Exists(cmd))return;
        string op=File.ReadAllText(cmd).Trim();
        if(op=="")return;
        n++;
        if(op=="blur"){
            if(other==IntPtr.Zero)other=SDL_CreateWindow("First-party focus fixture",0,0,160,90,8);
            if(other==IntPtr.Zero)throw new Exception("second native window unavailable");
            SDL_ShowWindow(other);
            if(SDL_GetKeyboardFocus()!=other)throw new Exception("second window did not get SDL keyboard focus");
        }else if(op=="hide"){
            SDL_HideWindow(h);
        }else if(op=="focus"){
            SDL_HideWindow(other); SDL_HideWindow(h); SDL_ShowWindow(h);
            if(SDL_GetKeyboardFocus()!=h)throw new Exception("game did not get real SDL keyboard focus");
        }else if(op=="space"||op=="escape"||op=="return"){
            var key=op=="space"?KeyCode.Space:op=="escape"?KeyCode.Escape:KeyCode.Return;
            a.mWidgetManager.KeyDown(key);a.mWidgetManager.KeyUp(key);
        }else if(op=="debugFast"){a.ToggleFastMo();
        }else if(op=="debugSlow"){a.ToggleSlowMo();
        }else if(op=="exit"){if(other!=IntPtr.Zero)SDL_DestroyWindow(other);Exit();}
        File.WriteAllText(Path.Combine(folder,"ack"+(n-1)),op);
    }
}
