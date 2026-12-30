using System;
using Microsoft.Xna.Framework;
using Sexy;
using System.IO;

namespace LAWN
{
    class PlantsVsZombies
    {
        static int Main()
        {
            var args = ParseCommandLineArguments();
            string workingDirectory = Directory.GetCurrentDirectory();

#if DESKTOP_VULKAN
            var resources = Path.Combine(AppContext.BaseDirectory, "Content", "resources.xml");
            if (!File.Exists(resources))
            {
                Sexy.ReleaseStartupMessage.MissingContent(resources);
                return 2;
            }
            using Main game = new Main();
#else
            Main game = new Main();
#endif

            Lawn.LawnGameConfig config = game.SyncGameConfigFromJson(null, Path.Join(AppDomain.CurrentDomain.BaseDirectory, "config.json"), false);
            if (config.mCustomConfigPath is not null)
            {
                game.mResolvedCustomConfigPath = Path.GetFullPath(
                    Environment.ExpandEnvironmentVariables(config.mCustomConfigPath), workingDirectory);
                config = config + (game.SyncGameConfigFromJson(null, game.mResolvedCustomConfigPath, false)
                    - new Lawn.LawnGameConfig() { mCustomConfigPath = "" });
            }
            game.Window.Title = String.Format
            ("PlantsVsZombies.Net v{0}", Lawn.LawnApp.AppVersionNumber);
#if DESKTOP_VULKAN
            game.Window.Title += " (Vulkan)";
#endif
            game.mGameConfig = config;
            string cliStorage = (string)args[(int)CommandLineArgumentType.Storage];
            game.mStorageOverrideFromCommandLine = cliStorage != null;
            try
            {
#if PVZ_MACHINE_CONTROL
                if((string)args[(int)CommandLineArgumentType.MachineControl]=="stdio-v2-background-legacy-roster")
                {
                    if(!Console.IsInputRedirected||!Console.IsOutputRedirected||cliStorage==null||!Path.IsPathFullyQualified(cliStorage)||
                        Directory.Exists(cliStorage)||File.Exists(cliStorage))
                        throw new ArgumentException("Legacy exact roster needs a local parent and a NEW absolute dedicated save root.");
                }
#endif
                game.mResolvedStoragePath = Lawn.DesktopStoragePath.Prepare(cliStorage ?? config.mStoragePath, workingDirectory);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
            {
                Console.Error.WriteLine("Cannot use the requested save directory: " + e.Message);
                return 2;
            }
#if PVZ_MACHINE_CONTROL
            if (args[(int)CommandLineArgumentType.MachineControl] is string ctl &&
                !(ctl switch {"live-v1"=>Lawn.MachineControl.LiveBridge.Start(), "stdio-v2-background-legacy-roster"=>Lawn.MachineControl.GameBridge.StartLegacyExactRosterBackgroundV2(), "stdio-v2-background"=>Lawn.MachineControl.GameBridge.StartBackgroundV2(),
                    "stdio-v2"=>Lawn.MachineControl.GameBridge.StartV2(),_=>Lawn.MachineControl.GameBridge.Start()}))
            {
                Console.Error.WriteLine("Machine control needs redirected stdin and stdout from a local parent process.");
                return 2;
            }
#endif
            game.Run();
            return 0;
        }

        static object[] ParseCommandLineArguments()
        {
            string[] argstrs = Environment.GetCommandLineArgs()[1..];
            var args = new object[(int)CommandLineArgumentType.NumArgs];
            foreach (string argstr in argstrs)
            {
                string[] arg = argstr.Split('=', 2);
                if (arg.Length != 2) PrintHelpAndExit();
                switch (arg[0])
                {
#if PVZ_MACHINE_CONTROL
                case "-machine-control" when arg[1] is "live-v1" or "stdio-v1" or "stdio-v2" or "stdio-v2-background" or "stdio-v2-background-legacy-roster":
                    args[(int)CommandLineArgumentType.MachineControl] = arg[1];
                    break;
#endif
                case "-storage":
                    args[(int)CommandLineArgumentType.Storage] = arg[1];
                    break;
                case "-ironpyport":
                    args[(int)CommandLineArgumentType.IronPyInteractivePort] = int.Parse(arg[1]);
                    break;
                case "-help":
                default:
                    PrintHelpAndExit();
                    break;
                }
            }
            return args;

            static void PrintHelpAndExit()
            {
                Console.WriteLine($"Usage: {AppDomain.CurrentDomain.FriendlyName} [-storage=<path>] [-ironpyport=<port>]");
#if PVZ_MACHINE_CONTROL
                Console.WriteLine("  -machine-control=live-v1|stdio-v1|stdio-v2|stdio-v2-background: Enable bounded game inputs on inherited stdin/stdout only. Background mode requires explicit parent claim.");
#endif
                Console.WriteLine("  -machine-control=stdio-v2-background-legacy-roster: Explicit legacy AvZ exact spawn table compatibility; requires a new absolute -storage and local parent.");
                Console.WriteLine("  -storage: Save root (relative to the launch directory). Overrides JSON for this run; default is the program directory.");
                Console.WriteLine("  -ironpyport: Port to use for the IronPython interactive console. Defaults to 8080.");
                Environment.Exit(0);
            }
        }

        enum CommandLineArgumentType
        {
            Storage,
            IronPyInteractivePort,
            MachineControl,
            NumArgs
        }
    }
}
