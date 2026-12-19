using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using Sexy;

namespace Lawn
{
    public partial class LawnApp
    {
        internal bool IsLastStandPoolEndless() => mGameMode == GameMode.ChallengeLastStandPoolEndless;
        internal bool UsesLastStandRules() => mGameMode == GameMode.ChallengeLastStand || IsLastStandPoolEndless();

        internal static string LastStandPoolEndlessName => Constants.Language switch
        {
            Constants.LanguageIndex.zh_cn => "坚不可摧：泳池无尽",
            Constants.LanguageIndex.fr => "Dernier rempart : piscine sans fin",
            Constants.LanguageIndex.de => "Letztes Gefecht: Pool (Endlos)",
            Constants.LanguageIndex.es => "Última resistencia: piscina sin fin",
            Constants.LanguageIndex.it => "Ultima resistenza: piscina infinita",
            _ => "Last Stand: Pool (Endless)"
        };

        private readonly Dictionary<uint, int> lastStandPoolBest = new();
        private static string LastStandPoolScorePath(string storage, uint id) => Path.Combine(storage,
            GlobalStaticVars.GetDocumentsDir(), "userdata",
            "last-stand-pool-endless-" + id.ToString(CultureInfo.InvariantCulture) + ".score");

        internal int GetLastStandPoolBest()
        {
            if (mPlayerInfo == null)
                return 0;
            uint id = mPlayerInfo.mId;
            if (lastStandPoolBest.TryGetValue(id, out int score))
                return score;
            score = 0;
            try
            {
                using var input = new FileStream(LastStandPoolScorePath(applicationStoragePath, id),
                    FileMode.Open, FileAccess.Read, FileShare.Read);
                Span<byte> bytes = stackalloc byte[8];
                if (input.Length == bytes.Length)
                {
                    input.ReadExactly(bytes);
                    if (bytes[..4].SequenceEqual("LSE1"u8))
                        score = Math.Max(0, BinaryPrimitives.ReadInt32LittleEndian(bytes[4..]));
                }
            }
            catch (Exception error) when (BoardSaveStore.IsFileError(error))
            {
                if (error is not FileNotFoundException and not DirectoryNotFoundException)
                    Debug.Log(DebugType.Warn, "Cannot read the separate Last Stand endless score: " + error.Message);
            }
            lastStandPoolBest[id] = score;
            return score;
        }

        internal void RecordLastStandPoolBest(int completed)
        {
            if (!IsLastStandPoolEndless() || mPlayerInfo == null || completed <= GetLastStandPoolBest())
                return;
            uint id = mPlayerInfo.mId;
            string target = LastStandPoolScorePath(applicationStoragePath, id);
            string temp = target + ".tmp-" + Guid.NewGuid().ToString("N");
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                Span<byte> bytes = stackalloc byte[8];
                "LSE1"u8.CopyTo(bytes);
                BinaryPrimitives.WriteInt32LittleEndian(bytes[4..], completed);
                using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    output.Write(bytes);
                    output.Flush(flushToDisk: true);
                }
                File.Move(temp, target, overwrite: true);
                lastStandPoolBest[id] = completed;
            }
            catch (Exception error) when (BoardSaveStore.IsFileError(error))
            {
                // Failure of the optional score never suppresses the round or board save.
                Debug.Log(DebugType.Warn, "Cannot write the separate Last Stand endless score: " + error.Message);
            }
            finally
            {
                try { File.Delete(temp); }
                catch (Exception error) when (BoardSaveStore.IsFileError(error)) { }
            }
        }

        internal void DeleteLastStandPoolBest(uint id)
        {
            lastStandPoolBest.Remove(id);
            try { File.Delete(LastStandPoolScorePath(applicationStoragePath, id)); }
            catch (Exception error) when (BoardSaveStore.IsFileError(error))
            {
                Debug.Log(DebugType.Warn, "Cannot delete the separate Last Stand endless score: " + error.Message);
            }
        }
    }
}
