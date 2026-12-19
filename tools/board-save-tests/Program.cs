using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using Lawn;

class Program
{
    static void Check(bool value, string message)
    {
        if (!value) throw new InvalidOperationException(message);
    }

    static void FilesystemError(Action action)
    {
        try { action(); }
        catch (Exception e) when (BoardSaveStore.IsFileError(e)) { return; }
        throw new InvalidOperationException("Expected an I/O error");
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct RLimit { public ulong Soft, Hard; }
    [DllImport("libc", SetLastError = true)] private static extern int getrlimit(int resource, out RLimit limit);
    [DllImport("libc", SetLastError = true)] private static extern int setrlimit(int resource, ref RLimit limit);
    [DllImport("libc")] private static extern IntPtr signal(int number, IntPtr handler);

    static void KernelFileLimit(string temp)
    {
        // Make writes fail partway through in this test process only, while leaving
        // the host's actual disk space, all other processes and user files alone.
        Check(OperatingSystem.IsLinux() && RuntimeInformation.ProcessArchitecture == Architecture.X64,
            "Kernel file-limit test requires Linux x64");
        const int resourceFileSize = 1;
        const int signalFileSize = 25;
        var store = new BoardSaveStore(temp, "docs/userdata/game2_11.dat");
        var tiny = Enumerable.Repeat((byte)'g', 512).ToArray();
        var large = new byte[100_000];
        foreach (var source in Enum.GetValues<BoardSaveSource>())
            store.Write(source, tiny);
        Check(getrlimit(resourceFileSize, out var original) == 0, "read per-process file limit");
        var limited = original;
        limited.Soft = Math.Min(original.Soft, 16 * 1024UL);
        var previousHandler = signal(signalFileSize, (IntPtr)1); // SIG_IGN
        try
        {
            Check(setrlimit(resourceFileSize, ref limited) == 0, "apply per-process file limit");
            foreach (var source in Enum.GetValues<BoardSaveSource>())
            {
                FilesystemError(() => store.Write(source, large));
                Check(store.Read(source).SequenceEqual(tiny), "OS write error preserved original");
            }
            Check(!Directory.EnumerateFiles(temp, "*.tmp-*", SearchOption.AllDirectories).Any(),
                "no temporary files left by partial kernel writes");
        }
        finally
        {
            setrlimit(resourceFileSize, ref original);
            signal(signalFileSize, previousHandler);
        }
        Console.WriteLine("All previous snapshots survived the Linux kernel write failure.");
    }

    static void Main(string[] args)
    {
        string temp = Directory.CreateTempSubdirectory("pvz-board-save-test-").FullName;
        try
        {
            string requested = Path.Combine(temp, "relative=save");
            Check(DesktopStoragePath.Prepare("relative=save", temp) == requested, "relative storage");
            Check(DesktopStoragePath.Prepare(requested, temp) == requested, "absolute storage");
            File.WriteAllText(Path.Combine(temp, "not-a-directory"), "test");
            FilesystemError(() => DesktopStoragePath.Prepare("not-a-directory", temp));
            Check(DesktopStoragePath.Prepare(null, temp) == AppContext.BaseDirectory, "default storage");

            string slot = Path.Combine("docs", "userdata", "game1_11.dat");
            var store = new BoardSaveStore(requested, slot);
            var normal = BoardSaveSource.Normal;
            var copy = BoardSaveSource.LastNormalCopy;
            var auto = BoardSaveSource.Automatic;
            Check(store.Probe(normal) == BoardSaveReadStatus.Missing, "missing");
            var old = Enumerable.Repeat((byte)'o', 512).ToArray();
            var state = Enumerable.Repeat((byte)'s', 128).ToArray();
            store.Write(normal, old);
            store.Write(copy, old);
            store.Write(auto, state);
            Check(store.Read(normal).SequenceEqual(old) && store.Read(auto).SequenceEqual(state), "slot isolation");
            store.Write(normal, state);
            Check(store.Read(normal).Length == state.Length && store.Read(copy).SequenceEqual(old), "atomic shrink without stale tail");

            File.Move(store.PathFor(normal), store.PathFor(normal) + ".protected-test");
            Directory.CreateDirectory(store.PathFor(normal));
            FilesystemError(() => store.Write(normal, old)); // same-FS replace cannot replace a directory with a file
            FilesystemError(() => store.ArchiveForNewGame());
            Check(store.Read(copy).SequenceEqual(old) && store.Read(auto).SequenceEqual(state), "failed write/archive preserves previous files");
            Check(!Directory.EnumerateFiles(Path.GetDirectoryName(store.PathFor(normal)), "*.tmp-*").Any(), "remove failed temporary file");
            Directory.Delete(store.PathFor(normal));
            File.Move(store.PathFor(normal) + ".protected-test", store.PathFor(normal));

            store.ArchiveForNewGame();
            Check(store.Probe(normal) == BoardSaveReadStatus.Missing && store.Probe(copy) == BoardSaveReadStatus.Missing
                && store.Probe(auto) == BoardSaveReadStatus.Missing, "archive leaves no active sources");
            string archive = Directory.GetDirectories(Path.Combine(requested, "docs", "board-recovery", "archive")).Single();
            foreach ((BoardSaveSource source, byte[] expected) in new[] { (normal, state), (copy, old), (auto, state) })
            {
                Check(File.ReadAllBytes(Path.Combine(archive, Path.GetFileName(store.PathFor(source)))).SequenceEqual(expected),
                    "archive retained exact original content");
                store.Write(source, expected);
            }
            store.ClearCompletedSlot();
            Check(!File.Exists(store.PathFor(normal)) && !File.Exists(store.PathFor(copy)) && !File.Exists(store.PathFor(auto)),
                "keep finished snapshots out of the next game");
            Check(Directory.GetFiles(archive).Length == 3, "do not clear previously archived sources");
            if (args.Contains("--linux-file-limit"))
                KernelFileLimit(temp);
        }
        finally { Directory.Delete(temp, recursive: true); }

        var clock = new ActiveSnapshotClock();
        for (int i = 0; i < ActiveSnapshotClock.TicksPerMinute - 1; i++)
            Check(!clock.Tick(active: true, stable: true), "not before one full minute");
        for (int i = 0; i < 1250; i++)
            Check(!clock.Tick(active: false, stable: true), "pause does not advance clock");
        Check(!clock.Tick(active: true, stable: false), "held unsafe state defers due snapshot");
        Check(!clock.Tick(active: false, stable: true), "still no snapshot while paused");
        Check(clock.Tick(active: true, stable: true), "first stable boundary saves");
        Check(!clock.Tick(active: true, stable: true), "does not immediately save again");
        Console.WriteLine("Board save filesystem tests and active snapshot clock passed.");
    }
}
