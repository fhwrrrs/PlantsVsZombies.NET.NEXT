using System;
using System.Collections.Generic;
using Sexy;

namespace Lawn
{
    public partial class LawnApp
    {
        internal const int BoardRecoveryDialogId = 60;
        private readonly HashSet<BoardSaveSource> unreadableRecoverySources = new();
        private string pendingBoardSaveError;
        private bool recoveryCanKeepPlaying;
        private bool boardSaveHandledForWindowExit;

        internal bool PrepareBoardSaveForWindowExit()
        {
            // Closing again from a recovery/continue choice is an explicit exit.
            // Never write the selected preview or the failed attempt on shutdown.
            if (BoardSaveChoicePending || mBoard == null || mBoard.TrySaveManually(out string error))
            {
                boardSaveHandledForWindowExit = true;
                return true;
            }
            BeginBoardRecovery("The game could not finish saving.", error, canKeepPlaying: true);
            return false;
        }
        internal bool BoardSaveChoicePending => GetDialog(37) != null || GetDialog(BoardRecoveryDialogId) != null;

        internal BoardSaveStore CurrentBoardSaveStore() => BoardSaveStoreFor(mGameMode);

#if PVZ_AVZ_PRIVATE_COMPAT
        internal BoardSaveStore PrivateNativeRingStore(GameMode mode) => BoardSaveStoreFor(mode);
#endif

        private BoardSaveStore BoardSaveStoreFor(GameMode mode) => new(applicationStoragePath,
            LawnCommon.GetSavedGameName(mode, (int)mPlayerInfo.mId));

        private static bool ExistsOrCannotBeRead(BoardSaveStore store, BoardSaveSource source) =>
            store.Probe(source) != BoardSaveReadStatus.Missing;

        private bool HasBoardSave(GameMode mode)
        {
            var store = BoardSaveStoreFor(mode);
            return ExistsOrCannotBeRead(store, BoardSaveSource.Normal)
                || ExistsOrCannotBeRead(store, BoardSaveSource.LastNormalCopy)
                || ExistsOrCannotBeRead(store, BoardSaveSource.Automatic);
        }

        internal void QueueBoardSaveError(string error)
        {
            Debug.Log(DebugType.Warn, "Board save failed: " + error);
            pendingBoardSaveError ??= error;
        }

        private void UpdateBoardRecovery()
        {
            if (pendingBoardSaveError != null && mBoard != null && GetDialogCount() == 0 && !mShutdown
                && mGameScene == GameScenes.Playing)
            {
                string error = pendingBoardSaveError;
                pendingBoardSaveError = null;
                BeginBoardRecovery("The game could not finish saving.", error, canKeepPlaying: true);
            }
            mBoard?.UpdateAutomaticSnapshot();
        }

        private bool TryArchiveCurrentBoard(out string error)
        {
            try
            {
                lock (saveStateLock)
                    CurrentBoardSaveStore().ArchiveForNewGame();
                error = null;
                return true;
            }
            catch (Exception e) when (BoardSaveStore.IsFileError(e))
            {
                error = e.Message;
                return false;
            }
        }

        private bool TryLoadSource(BoardSaveSource source, out string error, bool observePrivateNormal=false)
        {
            byte[] bytes;
            try { bytes = CurrentBoardSaveStore().Read(source); }
            catch (Exception e) when (BoardSaveStore.IsFileError(e))
            {
                error = e.Message;
                return false;
            }
            // Only replace the live board once the caller chose a snapshot and
            // the complete file could actually be opened.
#if PVZ_AVZ_PRIVATE_COMPAT
            bool observe=observePrivateNormal&&source==BoardSaveSource.Normal&&
                Lawn.MachineControl.GameBridge.PreparePrivateLegacyInitialLoad(this,CurrentBoardSaveStore(),bytes);
#endif
            MakeNewBoard(preserveStoredGame: true);
            bool loaded=mBoard.TryLoadBoardBytes(bytes, out error);
#if PVZ_AVZ_PRIVATE_COMPAT
            if(observe)Lawn.MachineControl.GameBridge.ObservePrivateLegacyInitialLoad(this,mBoard,bytes,loaded);
#endif
            if (loaded)
            {
                mBoardResult = BoardResult.None;
                mFirstTimeGameSelector = false;
                return true;
            }
            KillBoard(preserveStoredGame: true);
            mGameScene = GameScenes.Menu;
            return false;
        }

        // Returns true if the start request is handled, either by a normal load
        // or by the recovery selector. No recovery source is loaded implicitly.
        private bool ContinueOrOfferRecovery(bool resumeBackground)
        {
            if (!HasBoardSave(mGameMode))
                return false;
            string error = null;
            if (ExistsOrCannotBeRead(CurrentBoardSaveStore(), BoardSaveSource.Normal)
                && TryLoadSource(BoardSaveSource.Normal, out error, observePrivateNormal: !resumeBackground))
            {
                if (resumeBackground)
                {
                    mBoard.Pause(false);
                    DoPauseDialog();
                }
                else
                {
                    DoContinueDialog();
                }
                return true;
            }
            BeginBoardRecovery(error == null ? "No normal save was found." : "The normal save could not be loaded.",
                error, canKeepPlaying: false, failedSource: BoardSaveSource.Normal);
            return true;
        }

        private void BeginBoardRecovery(string headline, string error, bool canKeepPlaying,
            BoardSaveSource? failedSource = null)
        {
            pendingBoardSaveError = null;
            unreadableRecoverySources.Clear();
            if (failedSource.HasValue)
                unreadableRecoverySources.Add(failedSource.Value);
            recoveryCanKeepPlaying = canKeepPlaying && mBoard != null;
            ShowBoardRecovery(headline, error);
        }

        private void ShowBoardRecovery(string headline, string error)
        {
            if (error != null)
                Debug.Log(DebugType.Warn, "Board recovery: " + error);
            var store = CurrentBoardSaveStore();
            bool Available(BoardSaveSource source) => !unreadableRecoverySources.Contains(source)
                && store.Probe(source) == BoardSaveReadStatus.Present;
            BoardSaveSource? normal = Available(BoardSaveSource.Normal) ? BoardSaveSource.Normal
                : Available(BoardSaveSource.LastNormalCopy) ? BoardSaveSource.LastNormalCopy : null;
            BoardSaveSource? automatic = Available(BoardSaveSource.Automatic) ? BoardSaveSource.Automatic : null;
            var dialog = new SaveRecoveryDialog(this, headline, normal, automatic, recoveryCanKeepPlaying);
            CenterDialog(dialog, dialog.mWidth, dialog.mHeight);
            AddDialog(BoardRecoveryDialogId, dialog);
            mWidgetManager.SetFocus(dialog);
        }

        internal void SelectBoardRecoverySource(BoardSaveSource source)
        {
            KillDialog(BoardRecoveryDialogId);
            KillNewOptionsDialog();
            if (TryLoadSource(source, out string error))
            {
                DoContinueDialog();
                return;
            }
            unreadableRecoverySources.Add(source);
            recoveryCanKeepPlaying &= mBoard != null;
            ShowBoardRecovery("That save could not be loaded.", error);
        }

        internal void SelectNewBoardAfterRecovery()
        {
            if (!TryArchiveCurrentBoard(out string error))
            {
                ShowBoardRecovery("Old files could not be protected.", error);
                return;
            }
            KillDialog(BoardRecoveryDialogId);
            KillNewOptionsDialog();
            mBoardResult = BoardResult.Restart;
            NewGame();
            if (mGameMode == GameMode.ChallengeZenGarden)
                mZenGarden.SetupForZenTutorial();
        }

        internal void CancelBoardRecovery()
        {
            KillDialog(BoardRecoveryDialogId);
            if (recoveryCanKeepPlaying && mBoard != null)
            {
                KillNewOptionsDialog();
                mBoard.Pause(false);
                return;
            }
            KillBoard(preserveStoredGame: true);
            ShowGameSelector();
        }

        private void ClearCompletedBoardSave()
        {
            try
            {
                lock (saveStateLock)
                    CurrentBoardSaveStore().ClearCompletedSlot();
            }
            catch (Exception e) when (BoardSaveStore.IsFileError(e))
            {
                Debug.Log(DebugType.Warn, "The finished slot could not be cleared: " + e.Message);
            }
        }
    }
}
