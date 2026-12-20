using Sexy;

namespace Lawn
{
    internal sealed class SaveRecoveryDialog : LawnDialog
    {
        private readonly BoardSaveSource? normalSource;
        private readonly BoardSaveSource? automaticSource;
        private readonly DialogButton normalButton;
        private readonly DialogButton automaticButton;
        private readonly DialogButton newButton;

        private static int ExtraHeight => (int)Constants.InvertAndScale(90f);

        internal SaveRecoveryDialog(LawnApp app, string headline, BoardSaveSource? normal,
            BoardSaveSource? automatic, bool canKeepPlaying)
            : base(app, null, LawnApp.BoardRecoveryDialogId, true, "Save recovery",
                headline + "\nOld files will be kept.",
                canKeepPlaying ? "Keep playing" : "Back", 3)
        {
            normalSource = normal;
            automaticSource = automatic;
            normalButton = GameButton.MakeButton(0, this, "Last normal save");
            automaticButton = GameButton.MakeButton(1, this, "Latest auto snapshot");
            newButton = GameButton.MakeButton(2, this, "Start new game");
            normalButton.SetDisabled(!normal.HasValue);
            automaticButton.SetDisabled(!automatic.HasValue);
            mTallBottom = true;
            mMinWidth = (int)Constants.InvertAndScale(360f);
            CalcSize(35, 30);
        }

        public override int GetPreferredHeight(int width) => base.GetPreferredHeight(width) + ExtraHeight;

        public override void Resize(int x, int y, int width, int height)
        {
            base.Resize(x, y, width, height);
            if (normalButton == null)
                return; // A base constructor can resize before these buttons exist.
            int w = width * 2 / 3;
            int h = mLawnYesButton.mHeight;
            int gap = 4;
            int bx = (width - w) / 2;
            int by = mLawnYesButton.mY - (h + gap) * 3;
            normalButton.Resize(bx, by, w, h);
            automaticButton.Resize(bx, by + h + gap, w, h);
            newButton.Resize(bx, by + (h + gap) * 2, w, h);
        }

        public override void AddedToManager(WidgetManager manager)
        {
            base.AddedToManager(manager);
            AddWidget(normalButton);
            AddWidget(automaticButton);
            AddWidget(newButton);
        }

        public override void RemovedFromManager(WidgetManager manager)
        {
            RemoveWidget(normalButton);
            RemoveWidget(automaticButton);
            RemoveWidget(newButton);
            base.RemovedFromManager(manager);
        }

        public override void Dispose()
        {
            normalButton.Dispose();
            automaticButton.Dispose();
            newButton.Dispose();
            base.Dispose();
        }

        public override bool BackButtonPress()
        {
            mApp.CancelBoardRecovery();
            return true;
        }

        public override void ButtonDepress(int id)
        {
            if (id == 0 && normalSource.HasValue)
                mApp.SelectBoardRecoverySource(normalSource.Value);
            else if (id == 1 && automaticSource.HasValue)
                mApp.SelectBoardRecoverySource(automaticSource.Value);
            else if (id == 2)
                mApp.SelectNewBoardAfterRecovery();
            else if (id == mLawnYesButton.mId)
                mApp.CancelBoardRecovery();
        }
    }
}
