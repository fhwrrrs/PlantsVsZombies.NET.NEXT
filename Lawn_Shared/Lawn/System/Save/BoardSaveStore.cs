using System;
using System.Collections.Generic;
using System.IO;

namespace Lawn
{
    internal enum BoardSaveSource { Normal, LastNormalCopy, Automatic }
    internal enum BoardSaveReadStatus { Missing, Unreadable, Present }

    // All three sources contain the unchanged Board payload. Old files with unused
    // bytes after the existing end marker remain readable.
    internal sealed class BoardSaveStore
    {
        internal const int MaximumBytes = 64 * 1024 * 1024;
        private readonly string normal;
        private readonly string recoveryFolder;
        public BoardSaveStore(string storageRoot, string slot)
        {
            normal = Path.Combine(storageRoot, slot);
            recoveryFolder = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(normal), "..", "board-recovery"));
        }

        internal string PathFor(BoardSaveSource source) => source switch
        {
            BoardSaveSource.Normal => normal,
            BoardSaveSource.LastNormalCopy => Path.Combine(recoveryFolder, Path.GetFileName(normal) + ".lastgood"),
            BoardSaveSource.Automatic => Path.Combine(recoveryFolder, Path.GetFileName(normal) + ".autosave"),
            _ => throw new ArgumentOutOfRangeException(nameof(source))
        };

        internal static bool IsFileError(Exception error) =>
            error is IOException or InvalidDataException or UnauthorizedAccessException or System.Security.SecurityException;

        public BoardSaveReadStatus Probe(BoardSaveSource source)
        {
            try
            {
                return (File.GetAttributes(PathFor(source)) & (FileAttributes.Directory | FileAttributes.ReparsePoint)) == 0
                    ? BoardSaveReadStatus.Present : BoardSaveReadStatus.Unreadable;
            }
            catch (Exception e) when (e is FileNotFoundException or DirectoryNotFoundException)
            {
                return BoardSaveReadStatus.Missing;
            }
            catch (Exception e) when (IsFileError(e))
            {
                return BoardSaveReadStatus.Unreadable;
            }
        }

        public byte[] Read(BoardSaveSource source)
        {
            if (Probe(source) != BoardSaveReadStatus.Present)
                throw new IOException("The selected save is missing or not a readable regular file.");
            using var input = new FileStream(PathFor(source), FileMode.Open, FileAccess.Read, FileShare.Read);
            if (input.Length is < 16 or > MaximumBytes)
                throw new InvalidDataException("The selected board save has an invalid size.");
            byte[] bytes = new byte[(int)input.Length];
            input.ReadExactly(bytes);
            return bytes;
        }

        public void Write(BoardSaveSource source, byte[] bytes)
        {
            if (bytes.Length is < 16 or > MaximumBytes)
                throw new InvalidDataException("The serialized board has an invalid size.");
            string target = PathFor(source);
#if PVZ_AVZ_PRIVATE_COMPAT
            if(Lawn.MachineControl.GameBridge.PrivateSavePathReadOnly(target)){Console.WriteLine("PVZ_PRIVATE_SAVE suppressed board store");return;}
#endif
            string folder = Path.GetDirectoryName(target);
            Directory.CreateDirectory(folder);
            string temp = target + ".tmp-" + Guid.NewGuid().ToString("N");
            try
            {
                using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    try
                    {
                        output.Write(bytes);
                        output.Flush(flushToDisk: true);
                    }
                    catch (ArgumentOutOfRangeException e)
                    {
                        // The OS may map a filesystem size/rlimit error to this type.
                        throw new IOException("The filesystem rejected the snapshot length.", e);
                    }
                }
                File.Move(temp, target, overwrite: true);
            }
            finally
            {
                try { File.Delete(temp); }
                catch (Exception e) when (IsFileError(e)) { /* best effort; not an active save */ }
            }
        }

        // An explicit new game keeps originals out of the active slot, without
        // mutating or overwriting them. Restore any files moved before a failure.
        public void ArchiveForNewGame()
        {
#if PVZ_AVZ_PRIVATE_COMPAT
            if(Lawn.MachineControl.GameBridge.PrivateSavePathReadOnly(normal))throw new IOException("Private debug save is read-only");
#endif
            var present = new List<string>();
            foreach (var source in Enum.GetValues<BoardSaveSource>())
            {
                var status = Probe(source);
                if (status == BoardSaveReadStatus.Unreadable)
                    throw new IOException("Cannot safely archive the previous games. The slot is still active.");
                if (status == BoardSaveReadStatus.Present)
                    present.Add(PathFor(source));
            }
            if (present.Count == 0)
                return;
            string archive = Path.Combine(recoveryFolder, "archive", Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(archive);
            var moved = new List<(string original, string archived)>();
            try
            {
                foreach (string path in present)
                {
                    string dest = Path.Combine(archive, Path.GetFileName(path));
                    File.Move(path, dest, overwrite: false);
                    moved.Add((path, dest));
                }
            }
            catch (Exception e) when (IsFileError(e))
            {
                bool rollbackFailed = false;
                foreach ((string original, string archived) in moved)
                {
                    try { File.Move(archived, original, overwrite: false); }
                    catch (Exception undo) when (IsFileError(undo)) { rollbackFailed = true; }
                }
                if (rollbackFailed)
                    throw new IOException("Some originals remain in the recovery subdirectory. No new game was started.", e);
                throw;
            }
        }

        public void ClearCompletedSlot()
        {
#if PVZ_AVZ_PRIVATE_COMPAT
            if(Lawn.MachineControl.GameBridge.PrivateSavePathReadOnly(normal)){Console.WriteLine("PVZ_PRIVATE_SAVE suppressed completed-slot deletion");return;}
#endif
            foreach (var source in Enum.GetValues<BoardSaveSource>())
            {
                try { File.Delete(PathFor(source)); }
                catch (DirectoryNotFoundException) { }
            }
        }
    }

    internal sealed class ActiveSnapshotClock
    {
        internal const int TicksPerMinute = 6000; // All game hosts have a 10 ms update.
        private int activeTicks;
        public bool Tick(bool active, bool stable)
        {
            if (!active)
                return false;
            if (activeTicks < TicksPerMinute)
                activeTicks++;
            if (activeTicks < TicksPerMinute || !stable)
                return false;
            activeTicks = 0;
            return true;
        }
    }
}
