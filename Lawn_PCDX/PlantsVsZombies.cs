using System;
using System.Collections.Generic;
using System.IO;
using Microsoft.Xna.Framework;
using Sexy;

namespace LAWN
{
    class PlantsVsZombies
    {
        static int Main()
        {
            var args = ParseCommandLineArguments();
            string workingDirectory = Directory.GetCurrentDirectory();
            Main game = new Main();
            game.Window.Title = String.Format
            ("PlantsVsZombies.Net v{0}", Lawn.LawnApp.AppVersionNumber);
            game.mGameConfig = new();
            game.mGameConfig.mStoragePath = (string)(args[(int)CommandLineArgumentType.Storage] ?? null);
            game.mGameConfig.mIronpythonPort = (short)(args[(int)CommandLineArgumentType.IronPyInteractivePort] ?? (short)8080);
            try
            {
                game.mResolvedStoragePath = Lawn.DesktopStoragePath.Prepare(game.mGameConfig.mStoragePath, workingDirectory);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
            {
                Console.Error.WriteLine("Cannot use the requested save directory: " + e.Message);
                return 2;
            }
            Directory.SetCurrentDirectory(AppContext.BaseDirectory);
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
                    case "-storage":
                        args[(int)CommandLineArgumentType.Storage] = arg[1];
                        break;
                    case "-ironpyport":
                        args[(int)CommandLineArgumentType.IronPyInteractivePort] = short.Parse(arg[1]);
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
                Console.WriteLine("  -storage: Save root (relative to the launch directory). Defaults to the program directory.");
                Console.WriteLine("  -ironpyport: Port to use for the IronPython interactive console. Defaults to 8080.");
                Environment.Exit(0);
            }
        }

        enum CommandLineArgumentType 
        {
            Storage,
            IronPyInteractivePort,
            NumArgs
        }
    }
}
