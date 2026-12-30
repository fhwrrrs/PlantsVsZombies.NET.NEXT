using System;
using System.Runtime.InteropServices;

namespace Sexy;

// Only desktop window hosts use this policy. Never assume that inactive means
// minimized. If a platform cannot identify a visible window, fail closed.
internal sealed class DesktopWindowFocus
{
    private IntPtr window;
    private uint sdlId;
    private bool unavailable;
    [DllImport("user32")] private static extern IntPtr GetActiveWindow();
    [DllImport("user32")] private static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32")] private static extern bool IsIconic(IntPtr h);
#if DESKTOP_VULKAN
    // Native MonoGame ships its own SDL in mgruntime; never open a second SDL.
    private const string LinuxSdl="mgruntime";
#else
    private const string LinuxSdl="libSDL2-2.0.so.0";
#endif
    [DllImport(LinuxSdl,CallingConvention=CallingConvention.Cdecl)]
    private static extern IntPtr SDL_GetKeyboardFocus();
    [DllImport(LinuxSdl,CallingConvention=CallingConvention.Cdecl)]
    private static extern uint SDL_GetWindowFlags(IntPtr window);

    [DllImport(LinuxSdl,CallingConvention=CallingConvention.Cdecl)]
    private static extern uint SDL_GetWindowID(IntPtr window);
    [DllImport(LinuxSdl,CallingConvention=CallingConvention.Cdecl)]
    private static extern IntPtr SDL_GetWindowFromID(uint id);

#if !DESKTOP_VULKAN
    [DllImport("SDL2",CallingConvention=CallingConvention.Cdecl,EntryPoint="SDL_GetWindowFlags")]
    private static extern uint WinGlWindowFlags(IntPtr gameWindow);
#else
    [DllImport("user32")] private static extern bool IsWindow(IntPtr h);
#endif
    public bool CanPresent(IntPtr gameWindow,bool active)
    {
        if(gameWindow==IntPtr.Zero)return false;
        try {
            // DesktopGL exposes its own live SDL_Window*, even when it has
            // never held keyboard focus. Never borrow the currently focused window.
#if !DESKTOP_VULKAN
            const uint shown=4, hidden=8, minimized=64;
            if(OperatingSystem.IsWindows()||OperatingSystem.IsLinux()){
                uint flags=OperatingSystem.IsWindows()?WinGlWindowFlags(gameWindow):SDL_GetWindowFlags(gameWindow);
                return (flags&(shown|hidden|minimized))==shown;
            }
#else
            // NativeGameWindow.Handle is the platform native handle, not the
            // DesktopGL SDL pointer. On Windows test the HWND directly.
            if(OperatingSystem.IsWindows()&&IsWindow(gameWindow))
                return IsWindowVisible(gameWindow)&&!IsIconic(gameWindow);
#endif
            return Identified?CanAdvance():active;
        }
        catch(DllNotFoundException){return Identified?CanAdvance():active;}
        catch(EntryPointNotFoundException){return Identified?CanAdvance():active;}
    }

    public void Identify()
    {
        if(unavailable)return;
        try {
            IntPtr active=OperatingSystem.IsWindows()?GetActiveWindow():
                OperatingSystem.IsLinux()?SDL_GetKeyboardFocus():IntPtr.Zero;
            if(active!=IntPtr.Zero){
                if(OperatingSystem.IsLinux())sdlId=SDL_GetWindowID(active);
                else window=active;
            }
        }
        catch(DllNotFoundException){unavailable=true;}
        catch(EntryPointNotFoundException){unavailable=true;}
    }
    public bool Identified=>window!=IntPtr.Zero||sdlId!=0;
    public bool CanAdvance()
    {
        if(!Identified||unavailable)return false;
        if(OperatingSystem.IsWindows())return IsWindowVisible(window)&&!IsIconic(window);
        if(!OperatingSystem.IsLinux())return false;
        try {
            const uint shown=4, hidden=8, minimized=64;
            // Renderer changes may destroy and recreate a native window. SDL IDs
            // let us reject a stale handle instead of dereferencing a freed one.
            var current=SDL_GetWindowFromID(sdlId);
            return current!=IntPtr.Zero && (SDL_GetWindowFlags(current)&(shown|hidden|minimized))==shown;
        }
        catch(DllNotFoundException){unavailable=true;return false;}
        catch(EntryPointNotFoundException){unavailable=true;return false;}
    }
}
