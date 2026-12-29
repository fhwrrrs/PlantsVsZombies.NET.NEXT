using System;
using System.IO;
using System.Runtime.InteropServices;

namespace Sexy;

// Missing assets are a normal first-run condition for this resource-free build.
internal static class ReleaseStartupMessage
{
    [DllImport("user32", CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern int MessageBoxW(IntPtr window, string text, string title, uint style);
    [DllImport("mgruntime", EntryPoint = "SDL_ShowSimpleMessageBox", CallingConvention = CallingConvention.Cdecl)]
    private static extern int ShowSdl(uint flags, [MarshalAs(UnmanagedType.LPUTF8Str)] string title,
        [MarshalAs(UnmanagedType.LPUTF8Str)] string message, IntPtr window);

    internal static string InstalledLocale(string contentRoot, string requested)
    {
        // The GL loading screen consumes both the localized image and LawnStrings_<locale>.txt.
        // If there is no usable candidate, keep normal error handling rather than hiding a bad pack.
        string images = Path.Combine(contentRoot, "images", "480x800");
        bool Installed(string locale) => File.Exists(Path.Combine(contentRoot, "LawnStrings_" + locale + ".txt"))
            && (File.Exists(Path.Combine(images, locale, "pvz_logo.png"))
            || File.Exists(Path.Combine(images, locale, "pvz_logo.xnb")));
        if (Installed(requested)) return requested;
        foreach (var locale in new[] { "en", "fr", "de", "es", "it", "zh_cn" })
            if (Installed(locale)) return locale;
        return requested;
    }

    internal static void MissingContent(string path)
    {
        const string title = "PvZ NEXT";
        string text = "未找到游戏资源。请把自己已有的 GL 版 Content 文件夹放在游戏程序旁，再打开游戏。\n\n"
                    + "Place your own matching GL Content folder beside Lawn and reopen the game.\n\n"
                    + path;
        Console.Error.WriteLine(text);
        try
        {
            if (OperatingSystem.IsWindows()) MessageBoxW(IntPtr.Zero, text, title, 0x40);
            else if (OperatingSystem.IsLinux() && (!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DISPLAY")) ||
                     !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("WAYLAND_DISPLAY"))))
                ShowSdl(0x40, title, text, IntPtr.Zero);
        }
        catch (Exception e) when (e is DllNotFoundException or EntryPointNotFoundException) { }
    }
}
