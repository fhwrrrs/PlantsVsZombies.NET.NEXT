using System;
using System.IO;
using Microsoft.Xna.Framework;
using Sexy;
using Lawn;

namespace Pvz.Astra.AndroidVk;

/// <summary>Launches the optional Vulkan game on the SDL-owned Android surface.</summary>
public static class AndroidLawnEntry
{
    public static void Run(string contentFolder, string saveFolder, string nativeLibFolder,
        Func<int,int,Rectangle> viewport, Action<string> log)
    {
        ArgumentNullException.ThrowIfNull(viewport);
        if (!File.Exists(Path.Combine(contentFolder, "Content", "resources.xml")))
            throw new InvalidDataException("Import a compatible DesktopGL/Android Content ZIP before starting.");
        Directory.CreateDirectory(saveFolder);
        AppContext.SetSwitch("Pvz.AndroidVulkan.Wsi", true);
        AppContext.SetData("Pvz.AndroidVulkan.ContentRoot", Path.GetFullPath(contentFolder));
        AndroidVulkanBridge.Start(log);
        AndroidVulkanBridge.viewport = viewport;
        AndroidVulkanBridge.NativeSdlPath = Path.Combine(nativeLibFolder, "libSDL2.so");
        try
        {
            using var game = new Main();
            var configPath = Path.Combine(saveFolder, "config.json");
            var config = game.SyncGameConfigFromJson(null, configPath, false) ?? new LawnGameConfig();
            config.mCustomConfigPath = configPath;
            config.mStoragePath = saveFolder;
            config.mIronpythonEnabled = false;
            config.mFullscreen = false; // Android owns the actual immersive surface.
            config.mLocale = Enum.Parse<Constants.LanguageIndex>(AndroidLanguagePolicy.Select(contentFolder, config.mLocale?.ToString()));
            game.mGameConfig = config;
            game.Run();
        }
        finally
        {
            AndroidVulkanBridge.Shutdown();
        }
    }
}
