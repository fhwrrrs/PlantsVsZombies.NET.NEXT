#if PVZ_MACHINE_CONTROL
using System;
using System.Globalization;
using System.Linq;
using Sexy.TodLib;

namespace Lawn.MachineControl;

// Game-thread only. Invoke the same seed-selector callbacks as the ordinary UI;
// never assign SeedPacket types, purchase status, unlock flags, or warning overrides.
internal static class DeckControl
{
    private static bool Number(string s, out int n) =>
        int.TryParse(s, NumberStyles.None, CultureInfo.InvariantCulture, out n);

    internal static object Request(LawnApp app, string command, bool boundPick = false)
    {
        var a = command.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        var chooser = app.mSeedChooserScreen;
        if (app.mGameScene != GameScenes.LevelIntro || chooser == null || app.mPlayerInfo == null ||
            chooser.mBoard?.mSeedBank == null || !(app.IsAdventureMode() || app.IsQuickPlayMode() || app.IsSurvivalMode()))
            return Protocol.Error("no-deck-chooser");

        int slots = chooser.mBoard.mSeedBank.mNumPackets;
        var bank = chooser.mChosenSeeds.Take((int)SeedType.SeedsInChooserCount)
            .Where(s => s != null && (s.mSeedState == ChosenSeedState.SEED_IN_BANK ||
                                       s.mSeedState == ChosenSeedState.SEED_FLYING_TO_BANK))
            .OrderBy(s => s.mSeedIndexInBank).ToArray();
        bool modal = app.GetDialogCount() != 0;
        var wm = app.mWidgetManager;
        bool dragging = wm.mActualDownButtons != 0 || wm.mDownButtons != 0 || wm.mLastDownWidget != null;
        bool ready = slots > 0 && chooser.mMouseVisible && !chooser.mDisabled && !chooser.mBoard.mPaused &&
            chooser.mChooseState == SeedChooserState.Normal && chooser.mSeedsInFlight == 0 &&
            !modal && !dragging;

        bool Allowed(SeedType seed) =>
            (int)seed >= 0 && (int)seed < chooser.mSeedPacketsWidget.mRows * 4 &&
            app.HasSeedType(seed) && !chooser.SeedNotAllowedToPick(seed) &&
            !chooser.SeedNotAllowedDuringTrial(seed);
        bool canImitate(SeedType seed) =>
            (int)seed >= 0 && (int)seed < 40 && Allowed(seed) &&
            app.HasSeedType(SeedType.Imitater);
        int Code(ChosenSeed seed) => seed.mSeedType == SeedType.Imitater
            ? 48 + (int)seed.mImitaterType : (int)seed.mSeedType;

        if (a.Length == 1 && a[0] == "deckstate")
        {
            return new { ok = true, ready, slots, selected = bank.Select(s => new {
                slot = s.mSeedIndexInBank + 1, seed = Code(s), locked = s.mCrazyDavePicked,
                settled = s.mSeedState == ChosenSeedState.SEED_IN_BANK
            }).ToArray(), available = Enumerable.Range(0, 88)
                .Where(s => s < 48 ? Allowed((SeedType)s) : canImitate((SeedType)(s - 48))).ToArray(),
                modal, flying = chooser.mSeedsInFlight, viewLawn = chooser.mChooseState == SeedChooserState.ViewLawn };
        }
        if (!ready)
            return Protocol.Error(modal ? "deck-modal" : dragging ? "user-dragging" : "deck-not-ready");

        if (a.Length == 2 && a[0] == "deckpick" && Number(a[1], out int code))
        {
            if (code < 0 || code >= 88) return Protocol.Error("invalid-card");
            if (chooser.mSeedsInBank >= slots) return Protocol.Error("deck-full");
            bool imitate = code >= 48;
            var seedType = (SeedType)(imitate ? code - 48 : code);
            var card = chooser.mChosenSeeds[(int)(imitate ? SeedType.Imitater : seedType)];
            if (!Allowed(seedType) || (imitate && !canImitate(seedType)))
                return Protocol.Error("card-unavailable");
            if (card.mSeedState != (imitate ? ChosenSeedState.SEED_PACKET_HIDDEN : ChosenSeedState.SEED_IN_CHOOSER))
                return Protocol.Error("card-already-selected");
            int before = chooser.mSeedsInBank;
            // A fresh player gets a one-time *informational*, one-button notice
            // when a legal but discouraged card is picked (e.g. daytime Puff).
            // This never authorizes a Play/repick decision or another id-16 dialog.
            var owner = GameBridge.Instance;
            bool eligibleNotice = boundPick && !imitate && owner?.BackgroundEngaged == true &&
                app.mPlayerInfo.mNeedsGrayedPlantWarning && chooser.SeedNotRecommendedToPick(seedType) != 0;
            var board = chooser.mBoard;
            var player = app.mPlayerInfo;
            int[] prefix = eligibleNotice ? bank.Select(Code).ToArray() : null;
            bool StillSamePick() => owner.BackgroundEngaged && ReferenceEquals(app.mPlayerInfo, player) &&
                ReferenceEquals(app.mSeedChooserScreen, chooser) && ReferenceEquals(app.mBoard, board) &&
                app.mGameScene == GameScenes.LevelIntro && board.mCurrentWave == 0 &&
                board.mCutScene.mSeedChoosing && board.mCutScene.mPlacedZombies && !GameBridge.HasLocalCapture(app) &&
                chooser.mSeedsInBank == before && chooser.mSeedsInFlight == 0 &&
                card.mSeedState == ChosenSeedState.SEED_IN_CHOOSER &&
                chooser.mChosenSeeds.Where(s => s?.mSeedState == ChosenSeedState.SEED_IN_BANK)
                    .OrderBy(s => s.mSeedIndexInBank).Select(Code).SequenceEqual(prefix);
            bool acknowledged = false;
            if (imitate)
            {
                // Native dialog + native selection callback, not a manual assignment
                // of imitater state. All restrictions are checked before the callback.
                if (chooser.mImitaterButton.mDisabled || chooser.mImitaterButton.mBtnNoDraw)
                    return Protocol.Error("imitater-unavailable");
                var dialog = new ImitaterDialog();
                app.AddDialog(dialog.mId, dialog);
                dialog.Resize((chooser.mWidth - dialog.mWidth) / 2, (chooser.mHeight - dialog.mHeight) / 2,
                    dialog.mWidth, dialog.mHeight);
                wm.SetFocus(dialog);
                dialog.SeedSelected(seedType);
            }
            else
            {
                chooser.SeedSelected(seedType);
                // One synchronous native UI transaction, no simulated mouse,
                // no global keys, no handoff window between validation and OK.
                if (eligibleNotice && !player.mNeedsGrayedPlantWarning && StillSamePick() &&
                    app.GetDialogCount() == 1 && app.GetDialog(16) is LawnDialog d &&
                    d.GetType() == typeof(LawnDialog) && d.mIsModal && d.mId == 16 &&
                    d.mDialogHeader == TodStringFile.TodStringTranslate("[DIALOG_WARNING]") &&
                    d.mDialogLines == TodStringFile.TodStringTranslate("[NOT_RECOMMENDED_FOR_LEVEL]") &&
                    d.mLawnNoButton == null && d.mLawnYesButton is {mId:1000,mVisible:true,mDisabled:false} ok &&
                    ok.mLabel == TodStringFile.TodStringTranslate("[DIALOG_BUTTON_OK]"))
                {
                    d.ButtonDepress(ok.mId); // same guarded handler as the native OK button
                    if (app.GetDialogCount() != 0 || board.mPaused || !StillSamePick() ||
                        !chooser.mMouseVisible || chooser.mDisabled || chooser.mChooseState != SeedChooserState.Normal ||
                        !Allowed(seedType)) return Protocol.Error("deck-changed-after-notice");
                    chooser.SeedSelected(seedType); // previous call provably did not mutate the deck
                    acknowledged = true;
                }
            }
            if (chooser.mSeedsInBank != before + 1)
                return Protocol.Error(app.GetDialogCount() != 0 ? "deck-modal" : "card-not-picked");
            if (acknowledged) return new { ok = true, result = "card-picked", slot = before + 1, seed = code,
                acknowledgedNotice = "NOT_RECOMMENDED_FOR_LEVEL" };
            return new { ok = true, result = "card-picked", slot = before + 1, seed = code };
        }

        if (a.Length == 2 && a[0] == "deckremove" && Number(a[1], out int slot))
        {
            if (slot < 1 || slot > chooser.mSeedsInBank) return Protocol.Error("invalid-slot");
            var card = bank.FirstOrDefault(s => s.mSeedIndexInBank == slot - 1);
            if (card == null || card.mSeedState != ChosenSeedState.SEED_IN_BANK)
                return Protocol.Error("card-not-present");
            if (card.mCrazyDavePicked) return Protocol.Error("card-locked");
            int before = chooser.mSeedsInBank;
            chooser.ClickedSeedInBank(ref card);
            if (chooser.mSeedsInBank != before - 1) return Protocol.Error("card-not-removed");
            return new { ok = true, result = "card-removed", slot };
        }

        if (a.Length == 1 && a[0] == "deckstart")
        {
            if (chooser.mSeedsInBank != slots || bank.Length != slots ||
                bank.Where((s, i) => s.mSeedIndexInBank != i).Any() || chooser.mStartButton.mDisabled)
                return Protocol.Error("deck-incomplete");
            // Native warning path remains in effect. The controller must stop on any
            // resulting modal and let the human make the warning decision.
            chooser.ButtonDepress(100);
            if (app.GetDialogCount() != 0) return Protocol.Error("deck-modal");
            if (chooser.mMouseVisible) return Protocol.Error("deck-not-started");
            return new { ok = true, result = "deck-started" };
        }
        return Protocol.Error("invalid-deck-command");
    }
}
#endif
