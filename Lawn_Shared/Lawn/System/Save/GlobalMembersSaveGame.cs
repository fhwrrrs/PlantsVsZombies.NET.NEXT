using System;
using System.IO;
using Sexy;

namespace Lawn
{
    internal static class GlobalMembersSaveGame
    {
        internal static bool TryReadBoard(Board board, byte[] data, out string error)
        {
            try
            {
                var buffer = new Sexy.Buffer { Data = data, StrictReads = true };
                if (!board.LoadFromFile(buffer))
                    throw new InvalidDataException("The board serializer rejected this save.");
                if (board.mApp.IsLastStandPoolEndless() && !buffer.AtEnd())
                    throw new InvalidDataException("Unexpected trailing data in Last Stand: Pool (Endless) board.");
                error = null;
                return true;
            }
            catch (Exception exception) when (exception is not OutOfMemoryException)
            {
                error = exception.Message;
                return false;
            }
        }

        internal static bool TryWriteBoard(Board board, BoardSaveStore store, BoardSaveSource source, out string error)
        {
            lock (board.mApp.saveStateLock)
            {
                try
                {
                    var buffer = Sexy.Buffer.CreateBoardWriter();
                    if (!board.SaveToFile(buffer))
                        throw new InvalidDataException("The board could not be serialized.");
                    byte[] snapshot = buffer.GetWrittenBytes();
                    store.Write(source, snapshot);
                    if (source == BoardSaveSource.Normal)
                    {
                        try { store.Write(BoardSaveSource.LastNormalCopy, snapshot); }
                        catch (Exception e) when (BoardSaveStore.IsFileError(e))
                        {
                            error = "The normal save succeeded, but its recovery copy could not be updated: " + e.Message;
                            return false;
                        }
                    }
                    error = null;
                    return true;
                }
                catch (Exception e) when (e is not OutOfMemoryException)
                {
                    error = e.Message;
                    return false;
                }
            }
        }
    }
}
