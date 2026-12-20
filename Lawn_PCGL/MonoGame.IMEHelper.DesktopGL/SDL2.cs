using System;
using System.IO;
using System.Runtime.InteropServices;

namespace MonoGame.IMEHelper
{
    internal static class Sdl
    {
        public static IntPtr NativeLibrary = GetNativeLibrary();

        private static IntPtr GetNativeLibrary()
        {
#if ANDROID_VULKAN_BRIDGE
            return System.Runtime.InteropServices.NativeLibrary.Load(Sexy.AndroidVulkanBridge.NativeSdlPath);
#else
            if (CurrentPlatform.OS == OS.Windows)
                return FuncLoader.LoadLibraryExt("SDL2.dll");
            else if (CurrentPlatform.OS == OS.Linux)
                return FuncLoader.LoadLibraryExt("libSDL2-2.0.so.0");
            else if (CurrentPlatform.OS == OS.MacOSX)
                return FuncLoader.LoadLibraryExt("libSDL2-2.0.0.dylib");
            else
                return FuncLoader.LoadLibraryExt("sdl2");
#endif
        }

#if ANDROID_VULKAN_BRIDGE
        // Android uses bionic, not the desktop Linux glibc libdl.so.2. The
        // runtime already knows how to resolve symbols from this loaded SDL2.
        private static T Resolve<T>(string symbol) where T:Delegate =>
            Marshal.GetDelegateForFunctionPointer<T>(
                System.Runtime.InteropServices.NativeLibrary.GetExport(NativeLibrary,symbol));

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        internal delegate int d_sdl_istextinputactive();
        public static d_sdl_istextinputactive IsTextInputActive =
            Resolve<d_sdl_istextinputactive>("SDL_IsTextInputActive");
#else
        private static T Resolve<T>(string symbol) where T:Delegate =>
            FuncLoader.LoadFunction<T>(NativeLibrary,symbol);
#endif

        [StructLayout(LayoutKind.Sequential)]
        public struct Rectangle
        {
            public int X;
            public int Y;
            public int Width;
            public int Height;
        }

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        internal delegate void d_sdl_starttextinput();
        public static d_sdl_starttextinput StartTextInput = Resolve<d_sdl_starttextinput>("SDL_StartTextInput");

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        internal delegate void d_sdl_stoptextinput();
        public static d_sdl_stoptextinput StopTextInput = Resolve<d_sdl_stoptextinput>("SDL_StopTextInput");

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        internal delegate void d_sdl_settextinputrect(ref Rectangle rect);
        public static d_sdl_settextinputrect SetTextInputRect = Resolve<d_sdl_settextinputrect>("SDL_SetTextInputRect");
    }
}
