using System;
using System.IO;
using Sexy;
using Sexy.TodLib;

namespace Lawn
{
    internal static class GlobalMembersSaveGame
    {
        public static bool LawnLoadGame(Board mBoard, string theFilePath)
        {
            try
            {
                Sexy.Buffer b = new Sexy.Buffer();
                if (mBoard.mApp.IsLastStandPoolEndless())
                {
                    string path = Path.Combine(mBoard.mApp.applicationStoragePath, theFilePath);
                    using var input = File.OpenRead(path);
                    if (input.Length < 8 || input.Length > 16 * 1024 * 1024)
                        return false;
                    byte[] bytes = new byte[(int)input.Length];
                    input.ReadExactly(bytes);
                    b.SetLastStandSnapshotInput(bytes);
                    return mBoard.LoadFromFile(b);
                }
                GlobalStaticVars.gSexyAppBase.ReadBufferFromFile(theFilePath, ref b, false);
                mBoard.LoadFromFile(b);
            }
            catch (Exception ex)
            {
                string message = ex.Message;
                EffectSystem.gEffectSystem.EffectSystemFreeAll();
                return false;
            }
            return true;
        }

        public static bool LawnSaveGame(Board mBoard, string theFilePath)
        {
            LawnApp app = mBoard.mApp;
            if (app.IsLastStandPoolEndless())
                return SaveLastStandPoolEndless(mBoard, theFilePath);
            GlobalMembersSaveGame.SaveGameContext saveGameContext = new GlobalMembersSaveGame.SaveGameContext();
            saveGameContext.mFailed = false;
            saveGameContext.mReading = false;
            GlobalMembersSaveGame.SyncBoard(ref saveGameContext, mBoard);
            if (!app.WriteBufferToFile(theFilePath, saveGameContext.mBuffer))
            {
                return false;
            }
            try
            {
                Sexy.Buffer buffer = new Sexy.Buffer();
                mBoard.SaveToFile(buffer);
                GlobalStaticVars.gSexyAppBase.WriteBufferToFile(theFilePath, buffer);
            }
            catch (Exception ex)
            {
                string message = ex.Message;
            }
            return true;
        }

        // Only the new mode bypasses the legacy two-write path. Failure never truncates its previous save.
        private static bool SaveLastStandPoolEndless(Board board, string path)
        {
            string target = Path.Combine(board.mApp.applicationStoragePath, path);
            string temp = target + ".tmp-" + Guid.NewGuid().ToString("N");
            try
            {
                Sexy.Buffer buffer = new();
                if (!board.SaveToFile(buffer))
                    return false;
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    output.Write(buffer.GetLastStandSnapshotBytes());
                    output.Flush(flushToDisk: true);
                }
                File.Move(temp, target, overwrite: true);
                return true;
            }
            catch (Exception e) when (LawnApp.IsLastStandFileError(e))
            {
                Debug.Log(DebugType.Warn, "Cannot save Last Stand: Pool (Endless): " + e.Message);
                return false;
            }
            finally
            {
                try { File.Delete(temp); }
                catch (Exception e) when (LawnApp.IsLastStandFileError(e)) { }
            }
        }

        public static void SyncParticleEmitter(TodParticleSystem theParticleSystem, ref TodParticleEmitter theParticleEmitter, ref GlobalMembersSaveGame.SaveGameContext theContext)
        {
        }

        public static void SyncParticleSystem(Board theBoard, TodParticleSystem theParticleSystem, ref GlobalMembersSaveGame.SaveGameContext theContext)
        {
        }

        public static void SyncReanimation(Board theBoard, Reanimation theReanimation, ref GlobalMembersSaveGame.SaveGameContext theContext)
        {
        }

        public static void SyncBoard(ref GlobalMembersSaveGame.SaveGameContext theContext, Board mBoard)
        {
        }

        public static void FixBoardAfterLoad(Board mBoard)
        {
        }

        public const uint SAVE_FILE_VERSION = 2U;

        internal struct SaveFileHeader
        {
            public uint mMagicNumber;

            public uint mBuildVersion;

            public uint mBuildDate;
        }

        internal class SaveGameContext
        {
            public void SyncInt(ref int theInt)
            {
            }

            public void SyncUint(ref uint theUint)
            {
            }

            public void SyncReanimationDef(ref ReanimatorDefinition theDefinition)
            {
            }

            public void SyncParticleDef(ref TodParticleDefinition theDefinition)
            {
            }

            public void SyncTrailDef(ref TrailDefinition theDefinition)
            {
            }

            public void SyncImage(ref Image theImage)
            {
            }

            public Sexy.Buffer mBuffer = new Sexy.Buffer();

            public bool mFailed;

            public bool mReading;
        }
    }
}
