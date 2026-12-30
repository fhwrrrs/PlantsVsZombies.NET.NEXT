using System;
using Microsoft.Xna.Framework;
using Sexy;
using Sexy.TodLib;

namespace Lawn
{
    public/*internal*/ class MiniGamesWidget : Widget
    {
        public MiniGamesWidget(LawnApp theApp, MiniGamesWidgetListener theListener)
        {
            mApp = theApp;
            mListener = theListener;
            mWidth = 0;
            mHeight = AtlasResources.IMAGE_MINI_GAME_FRAME.mHeight + 20;
            mMode = MiniGameMode.Games;
        }

        public void SwitchMode(MiniGameMode mode)
        {
            mMode = mode;
            SizeToFit();
        }

        private static readonly (GameMode Mode, string Name)[] AppendedEndless =
        [
            (GameMode.SurvivalEndlessStage1, "[SURVIVAL_DAY_ENDLESS]"),
            (GameMode.SurvivalEndlessStage2, "[SURVIVAL_NIGHT_ENDLESS]"),
            (GameMode.SurvivalEndlessStage4, "[SURVIVAL_FOG_ENDLESS]"),
            (GameMode.SurvivalEndlessStage5, "[SURVIVAL_ROOF_ENDLESS]")
        ];

        internal static bool IsAppendedEndless(GameMode mode) =>
            Array.Exists(AppendedEndless, entry => entry.Mode == mode);

        private bool CanPlayOriginalMiniGames =>
            mApp.mPlayerInfo?.mHasUnlockedMinigames == true && !mApp.IsIceDemo();

        private int ExtraCount => mMode == MiniGameMode.Games && mApp.mPlayerInfo != null && mListener is GameSelector ? AppendedEndless.Length : 0;
        private int NormalSlotCount => GetModeLevelCount() + (GetDrawPadlock() ? 1 : 0);


        public int GetModeLevelCount()
        {
            if (mApp.mPlayerInfo == null)
            {
                return 0;
            }
            switch (mMode)
            {
            case MiniGameMode.Games:
                return CanPlayOriginalMiniGames
                    ? Math.Clamp(mApp.mPlayerInfo.mMiniGamesUnlocked, 0, (int)GameMode.MiniGameCount) : 0;
            case MiniGameMode.IZombie:
                if (mApp.mPlayerInfo.mIZombieUnlocked < (int)GameMode.PuzzleIZombieCount)
                {
                    return mApp.mPlayerInfo.mIZombieUnlocked;
                }
                return (int)GameMode.PuzzleIZombieCount;
            case MiniGameMode.Vasebreaker:
                if (mApp.mPlayerInfo.mVasebreakerUnlocked < (int)GameMode.ScaryPotterCount)
                {
                    return mApp.mPlayerInfo.mVasebreakerUnlocked;
                }
                return (int)GameMode.ScaryPotterCount;
            default:
                return -1;
            }
        }

        public bool GetDrawPadlock()
        {
            if (mApp.mPlayerInfo == null)
            {
                return false;
            }
            switch (mMode)
            {
            case MiniGameMode.Games:
                return GetModeLevelCount() < (int)GameMode.MiniGameCount;
            case MiniGameMode.IZombie:
                if (mApp.mPlayerInfo.mIZombieUnlocked != (int)GameMode.PuzzleIZombieCount)
                {
                    return true;
                }
                break;
            case MiniGameMode.Vasebreaker:
                if (mApp.mPlayerInfo.mVasebreakerUnlocked != (int)GameMode.ScaryPotterCount)
                {
                    return true;
                }
                break;
            }
            return false;
        }

        internal bool HasLastStandPoolEndlessEntry()
        {
            if (mMode != MiniGameMode.Games || mListener is not GameSelector ||
                mApp.mPlayerInfo?.mHasUnlockedMinigames != true || mApp.IsIceDemo())
                return false;
            int count = GetModeLevelCount();
            for (int i = 1; i <= count; i++)
                if (GetGameModeMiniGames(i) == (int)GameMode.ChallengeLastStand)
                    return true;
            return false;
        }

        private int LastStandPoolEndlessTile() => NormalSlotCount;
        private int ExtraStart => NormalSlotCount + (HasLastStandPoolEndlessEntry() ? 1 : 0);
        private int TilePitch => mMode == MiniGameMode.Games ? CompactPitch : AtlasResources.IMAGE_MINI_GAME_FRAME.mWidth + 10;

        public bool HasBeenBeaten(int index)
        {
            return mApp.HasBeatenChallenge((GameMode)GetGameMode(index + 1));
        }

        // A single pitch shared by rendering, mouse selection and scrolling keeps each four-card tail together.
        private static int Compact(int pixels) => (pixels * 3 + 2) / 4;
        private static int FrameWidth => Compact(AtlasResources.IMAGE_MINI_GAME_FRAME.mWidth);
        private static int FrameHeight => Compact(AtlasResources.IMAGE_MINI_GAME_FRAME.mHeight);
        private static int CompactPitch => FrameWidth + 8;

        private static void DrawCompact(Graphics g, Image image, int x, int y, int w, int h)
        {
            g.DrawImage(image, new TRect(x, y, w, h), new TRect(0, 0, image.GetWidth(), image.GetHeight()));
        }

        private void DrawGames(Graphics g)
        {
            int modeLevelCount = GetModeLevelCount();
            bool drawPadlock = GetDrawPadlock();
            int normalSlots = modeLevelCount + (drawPadlock ? 1 : 0);
            int slotCount = normalSlots + ExtraCount + (HasLastStandPoolEndlessEntry() ? 1 : 0);
            for (int i = 0; i < slotCount; i++)
            {
                int x = 6 + i * CompactPitch;
                bool isLastStand = HasLastStandPoolEndlessEntry() && i == LastStandPoolEndlessTile();
                bool isEndless = i >= ExtraStart;
                bool locked = drawPadlock && i == modeLevelCount;
                if (locked)
                {
                    g.SetColorizeImages(true);
                    g.SetColor(new Color(100, 100, 100));
                }
                if (isLastStand)
                    DrawEndlessThumbnail(g, x, AtlasResources.IMAGE_QUICKPLAY_BACKGROUND3_THUMB);
                else if (isEndless)
                    DrawAppendedEndlessThumbnail(g, x, i - ExtraStart);
                else
                {
                    var image = GetImageForMode(i + 1);
                    if (image != null)
                        DrawCompact(g, image, x + Compact(Constants.QuickPlayWidget_Thumb_X),
                            Compact(Constants.QuickPlayWidget_Thumb_Y) + 2, Compact(image.mWidth), Compact(image.mHeight));
                }
                g.SetColorizeImages(false);
                if (locked)
                {
                    var padlock = AtlasResources.IMAGE_LOCK_BIG;
                    DrawCompact(g, padlock, x + (FrameWidth - Compact(padlock.mWidth)) / 2,
                        Compact(50), Compact(padlock.mWidth), Compact(padlock.mHeight));
                }
                DrawCompact(g, AtlasResources.IMAGE_MINI_GAME_FRAME, x, 0, FrameWidth, FrameHeight);
                if (!locked)
                {
                    if (!isEndless && !isLastStand && HasBeenBeaten(i))
                    {
                        var trophy = AtlasResources.IMAGE_MINIGAME_TROPHY;
                        DrawCompact(g, trophy, x + 3, 4, Compact(trophy.mWidth), Compact(trophy.mHeight));
                    }
                    string name = isLastStand ? LawnApp.LastStandPoolEndlessName :
                        isEndless ? AppendedEndless[i - ExtraStart].Name : GetLevelName(i + 1);
                    TodCommon.TodDrawString(g, name, x + FrameWidth / 2, FrameHeight - 6,
                        Resources.FONT_DWARVENTODCRAFT12, SexyColor.White, FrameWidth - 8, DrawStringJustification.Center);
                    if (isLastStand && mApp.GetLastStandPoolBest() > 0)
                    {
                        string streak = TodCommon.TodReplaceNumberString("[LONGEST_STREAK]", "{STREAK}", mApp.GetLastStandPoolBest());
                        TodCommon.TodDrawString(g, streak, x + FrameWidth / 2, FrameHeight + 30,
                            Resources.FONT_BRIANNETOD12, new SexyColor(249, 223, 144), FrameWidth - 8, DrawStringJustification.Center);
                    }
                }
            }
        }

        private static void DrawAppendedEndlessThumbnail(Graphics g, int x, int index)
        {
            Image image = AppendedEndless[index].Mode switch
            {
                GameMode.SurvivalEndlessStage1 => AtlasResources.IMAGE_QUICKPLAY_BACKGROUND1_THUMB,
                GameMode.SurvivalEndlessStage2 => AtlasResources.IMAGE_QUICKPLAY_BACKGROUND2_THUMB,
                GameMode.SurvivalEndlessStage4 => AtlasResources.IMAGE_QUICKPLAY_BACKGROUND4_THUMB,
                GameMode.SurvivalEndlessStage5 => AtlasResources.IMAGE_QUICKPLAY_BACKGROUND5_THUMB,
                _ => null
            };
            DrawEndlessThumbnail(g, x, image);
        }

        private static void DrawEndlessThumbnail(Graphics g, int x, Image image)
        {
            if (image == null)
                return;
            var slot = AtlasResources.IMAGE_MINIGAMES_ZOMBOTANY;
            int w = Compact(slot.mWidth), h = Compact(slot.mHeight);
            int sw = Math.Min(image.mWidth, Math.Max(1, image.mHeight * w / h));
            int sh = Math.Min(image.mHeight, Math.Max(1, sw * h / w));
            g.DrawImage(image, new TRect(x + Compact(Constants.QuickPlayWidget_Thumb_X),
                Compact(Constants.QuickPlayWidget_Thumb_Y) + 2, w, h),
                new TRect((image.mWidth - sw) / 2, (image.mHeight - sh) / 2, sw, sh));
        }

        public override void Draw(Graphics g)
        {
            if (mMode == MiniGameMode.Games)
            {
                DrawGames(g);
                return;
            }
            int num = 10;
            int modeLevelCount = GetModeLevelCount();
            bool drawPadlock = GetDrawPadlock();
            for (int i = 0; i < modeLevelCount; i++)
            {
                DrawBackgroundThumbnailForLevel(g, num + Constants.QuickPlayWidget_Thumb_X, Constants.QuickPlayWidget_Thumb_Y, i + 1);
                num += AtlasResources.IMAGE_MINI_GAME_FRAME.mWidth + 10;
            }
            num = 10;
            for (int j = 0; j < modeLevelCount; j++)
            {
                g.DrawImage(AtlasResources.IMAGE_MINI_GAME_FRAME, num, 0);
                if (HasBeenBeaten(j))
                {
                    g.DrawImage(AtlasResources.IMAGE_MINIGAME_TROPHY, num + 3, 6);
                }
                string levelName = GetLevelName(j + 1);
                g.SetFont(Resources.FONT_DWARVENTODCRAFT12);
                g.SetColor(Color.White);
                var aClipRect = g.mClipRect;
                g.ClearClipRect();
                g.WriteWordWrapped(new TRect(num + 15, AtlasResources.IMAGE_MINI_GAME_FRAME.mHeight, AtlasResources.IMAGE_MINI_GAME_FRAME.mWidth - 30, 100), levelName, 5, 0);
                g.mClipRect = aClipRect;
                num += AtlasResources.IMAGE_MINI_GAME_FRAME.mWidth + 10;
            }
            if (drawPadlock)
            {
                g.SetColorizeImages(true);
                g.SetColor(new Color(100, 100, 100));
                DrawBackgroundThumbnailForLevel(g, num + Constants.QuickPlayWidget_Thumb_X, Constants.QuickPlayWidget_Thumb_Y, modeLevelCount + 1);
                g.SetColorizeImages(false);
                g.DrawImage(AtlasResources.IMAGE_LOCK_BIG, num + 95 - AtlasResources.IMAGE_LOCK_BIG.mWidth / 2, 50);
                g.DrawImage(AtlasResources.IMAGE_MINI_GAME_FRAME, num, 0);
            }
        }

#if PVZ_MACHINE_CONTROL
        // Describe the cards actually drawn, using the same pitch, unlocks and order as MouseUp.
        internal (int mode, int x, int y, bool locked)[] ControlCards()
        {
            var result=new System.Collections.Generic.List<(int,int,int,bool)>();
            for(int i=0;i<ExtraStart+ExtraCount;i++){
                int mode=i< GetModeLevelCount()?GetGameMode(i+1):
                    i==LastStandPoolEndlessTile() && HasLastStandPoolEndlessEntry()?(int)GameMode.ChallengeLastStandPoolEndless:
                    i>=ExtraStart && i<ExtraStart+ExtraCount?(int)AppendedEndless[i-ExtraStart].Mode:-1;
                result.Add((mode,i*TilePitch+TilePitch/2,(mMode==MiniGameMode.Games?FrameHeight:AtlasResources.IMAGE_MINI_GAME_FRAME.mHeight)/2,mode<0));
            }
            return result.ToArray();
        }
#endif
        public override void MouseUp(int x, int y, int theClickCount)
        {
            if (y > (mMode == MiniGameMode.Games ? FrameHeight : AtlasResources.IMAGE_MINI_GAME_FRAME.mHeight))
            {
                return;
            }
            if (x < 0 || y < 0)
                return;
            int num = x / TilePitch;
            int extra = num - ExtraStart;
            if (extra >= 0 && extra < ExtraCount && mListener is GameSelector endlessSelector)
            {
                endlessSelector.EndlessSurvivalStageSelected(AppendedEndless[extra].Mode);
                return;
            }
            if (num == LastStandPoolEndlessTile() && HasLastStandPoolEndlessEntry() && mListener is GameSelector selector)
            {
                selector.LastStandPoolEndlessSelected();
                return;
            }
            if (num == GetModeLevelCount() && GetDrawPadlock())
            {
                DisplayLockedMessage();
                return;
            }
            if (num >= GetModeLevelCount())
            {
                return;
            }
            int gameMode = GetGameMode(num + 1);
            mListener.MiniGamesStageSelected(gameMode - 1);
        }

        public void DisplayLockedMessage()
        {
            switch (mMode)
            {
            case MiniGameMode.Games:
                if (!CanPlayOriginalMiniGames)
                {
                    mApp.LawnMessageBox(49, "[MODE_LOCKED]", "[QUICKPLAY_LOCKED_MESSAGE]", "[DIALOG_BUTTON_OK]", "", 3, null);
                    return;
                }
                if (!mApp.HasFinishedAdventure())
                {
                    mApp.LawnMessageBox(49, "[MODE_LOCKED]", "[FINISH_ADVENTURE_TOOLTIP]", "[DIALOG_BUTTON_OK]", "", 3, null);
                    return;
                }
                mApp.LawnMessageBox(49, "[MODE_LOCKED]", "[ONE_MORE_CHALLENGE_TOOLTIP]", "[DIALOG_BUTTON_OK]", "", 3, null);
                return;
            case MiniGameMode.IZombie:
                if (!mApp.HasFinishedAdventure() && mApp.mPlayerInfo.mIZombieUnlocked == 3)
                {
                    mApp.LawnMessageBox(49, "[MODE_LOCKED]", "[FINISH_ADVENTURE_TOOLTIP]", "[DIALOG_BUTTON_OK]", "", 3, null);
                    return;
                }
                mApp.LawnMessageBox(49, "[MODE_LOCKED]", "[ONE_MORE_IZOMBIE_TOOLTIP]", "[DIALOG_BUTTON_OK]", "", 3, null);
                return;
            case MiniGameMode.Vasebreaker:
                if (!mApp.HasFinishedAdventure() && mApp.mPlayerInfo.mVasebreakerUnlocked == 3)
                {
                    mApp.LawnMessageBox(49, "[MODE_LOCKED]", "[FINISH_ADVENTURE_TOOLTIP]", "[DIALOG_BUTTON_OK]", "", 3, null);
                    return;
                }
                mApp.LawnMessageBox(49, "[MODE_LOCKED]", "[ONE_MORE_SCARY_POTTER_TOOLTIP]", "[DIALOG_BUTTON_OK]", "", 3, null);
                return;
            default:
                return;
            }
        }

        public void SizeToFit()
        {
            if (mMode == MiniGameMode.Games)
            {
                mWidth = CompactPitch * (ExtraStart + ExtraCount);
                mHeight = FrameHeight + (HasLastStandPoolEndlessEntry() ? 52 : 24);
                return;
            }
            if (GetDrawPadlock())
            {
                mWidth = (10 + AtlasResources.IMAGE_MINI_GAME_FRAME.mWidth) * (GetModeLevelCount() + 1);
            }
            else
            {
                mWidth = (10 + AtlasResources.IMAGE_MINI_GAME_FRAME.mWidth) * GetModeLevelCount();
            }
            mHeight = AtlasResources.IMAGE_MINI_GAME_FRAME.mHeight + 10;
        }

        public int GetGameMode(int index)
        {
            switch (mMode)
            {
            case MiniGameMode.Games:
                return GetGameModeMiniGames(index);
            case MiniGameMode.IZombie:
                return GetGameModeIZombie(index);
            case MiniGameMode.Vasebreaker:
                return GetGameModeVasebreaker(index);
            default:
                return -1;
            }
        }

        public string GetLevelName(int index)
        {
            switch (mMode)
            {
            case MiniGameMode.Games:
                if (index == 8) return TodStringFile.TodStringTranslate(ChallengeScreen.AquariumDefinition.mChallengeName);
                return TodStringFile.TodStringTranslate(ChallengeScreen.gChallengeDefs[GetGameModeMiniGames(index) - 1].mChallengeName);
            case MiniGameMode.IZombie:
                if (index == 10)
                {
                    return TodStringFile.TodStringTranslate("[I_ZOMBIE_ENDLESS]");
                }
                return TodStringFile.TodStringTranslate("[I_ZOMBIE_" + index.ToString() + "]");
            case MiniGameMode.Vasebreaker:
                if (index == 10)
                {
                    return TodStringFile.TodStringTranslate("[SCARY_POTTER_ENDLESS]");
                }
                return TodStringFile.TodStringTranslate("[SCARY_POTTER_" + index.ToString() + "]");
            default:
                return string.Empty;
            }
        }

        public Image GetImageForMode(int index)
        {
            switch (mMode)
            {
            case MiniGameMode.Games:
                return GetImageForGames(index);
            case MiniGameMode.IZombie:
                return GetImageForIZombie(index);
            case MiniGameMode.Vasebreaker:
                return GetImageForVasebreaker(index);
            default:
                return null;
            }
        }

        public int GetGameModeVasebreaker(int index)
        {
            return index - 1 + (int)GameMode.ScaryPotterStart;
        }

        public int GetGameModeIZombie(int index)
        {
            return index - 1 + (int)GameMode.PuzzleIZombieStart;
        }

        public int GetGameModeMiniGames(int index)
        {
            if (index < 1 || index > (int)GameMode.MiniGameCount) return -1;
            if (index == 8) return (int)GameMode.ChallengeZombiquarium;
            return (int)GameMode.MiniGameStart + index - (index < 8 ? 1 : 2);
        }

        public void DrawBackgroundThumbnailForLevel(Graphics g, int theX, int theY, int theLevel)
        {
            Image imageForMode = GetImageForMode(theLevel);
            if (imageForMode != null)
            {
                if (mMode == MiniGameMode.Games && theLevel == 8)
                {
                    var thumb = AtlasResources.IMAGE_MINIGAMES_BEGHOULED_TWIST;
                    g.DrawImage(imageForMode, new TRect(theX, theY + 2, thumb.mWidth, thumb.mHeight),
                        new TRect(0, 0, imageForMode.mWidth, imageForMode.mHeight));
                }
                else
                    g.DrawImage(imageForMode, theX, theY + 2);
            }
        }

        public Image GetImageForGames(int index)
        {
            if (index == 8) return AtlasResources.IMAGE_SEEDPACKET_ZOMBIEQUARIUM;
            if (index > 8) index--;
            Image result = null;
            switch (index)
            {
            case 1:
                result = AtlasResources.IMAGE_MINIGAMES_ZOMBOTANY;
                break;
            case 2:
                result = AtlasResources.IMAGE_MINIGAMES_WALLNUT_BOWLING;
                break;
            case 3:
                result = AtlasResources.IMAGE_MINIGAMES_SLOT_MACHINE;
                break;
            case 4:
                result = AtlasResources.IMAGE_MINIGAMES_RAINING_SEEDS;
                break;
            case 5:
                result = AtlasResources.IMAGE_MINIGAMES_BEGHOULED;
                break;
            case 6:
                result = AtlasResources.IMAGE_MINIGAMES_INVISIBLE;
                break;
            case 7:
                result = AtlasResources.IMAGE_MINIGAMES_SEEING_STARS;
                break;
            case 8:
                result = AtlasResources.IMAGE_MINIGAMES_BEGHOULED_TWIST;
                break;
            case 9:
                result = AtlasResources.IMAGE_MINIGAMES_LITTLE_ZOMBIE;
                break;
            case 10:
                result = AtlasResources.IMAGE_MINIGAMES_PORTAL;
                break;
            case 11:
                result = AtlasResources.IMAGE_MINIGAMES_COLUMN;
                break;
            case 12:
                result = AtlasResources.IMAGE_MINIGAMES_BOBSLED_BONANZA;
                break;
            case 13:
                result = AtlasResources.IMAGE_MINIGAMES_ZOMBIE_NIMBLE;
                break;
            case 14:
                result = AtlasResources.IMAGE_MINIGAMES_WHACK_A_ZOMBIE;
                break;
            case 15:
                result = AtlasResources.IMAGE_MINIGAMES_LAST_STAND;
                break;
            case 16:
                result = AtlasResources.IMAGE_MINIGAMES_ZOMBOTANY2;
                break;
            case 17:
                result = AtlasResources.IMAGE_MINIGAMES_WALLNUT_BOWLING2;
                break;
            case 18:
                result = AtlasResources.IMAGE_MINIGAMES_POGO_PARTY;
                break;
            case 19:
                result = AtlasResources.IMAGE_MINIGAMES_ZOMBOSS;
                break;
            }
            return result;
        }

        public Image GetImageForIZombie(int index)
        {
            return AtlasResources.IMAGE_MINIGAMES_IZOMBIE;
        }

        public Image GetImageForVasebreaker(int index)
        {
            return AtlasResources.IMAGE_MINIGAMES_VASEBREAKER;
        }

        public void RecoverLastPlayedMode() 
        {
            GameMode aGameMode = mApp.mGameMode;
            int index = -1;
            switch (mMode) 
            {
            case MiniGameMode.Games:
                int extra = ExtraCount == 0 ? -1 : Array.FindIndex(AppendedEndless, item => item.Mode == aGameMode);
                if (extra >= 0)
                    index = ExtraStart + extra + 1;
                else if (aGameMode == GameMode.ChallengeLastStandPoolEndless && HasLastStandPoolEndlessEntry())
                    index = LastStandPoolEndlessTile() + 1;
                else if (aGameMode == GameMode.ChallengeZombiquarium)
                    index = 8;
                else if (aGameMode >= GameMode.MiniGameStart && aGameMode <= GameMode.ChallengeFinalBoss)
                {
                    index = (int)aGameMode + 1 - (int)GameMode.MiniGameStart;
                    if (index >= 8)
                        index++;
                }
                break;
            case MiniGameMode.IZombie:
                if (mApp.IsIZombieLevel())
                    index = (int)aGameMode + 1 - (int)GameMode.PuzzleIZombieStart;
                break;
            case MiniGameMode.Vasebreaker:
                if (mApp.IsScaryPotterLevel())
                    index = (int)aGameMode + 1 - (int)GameMode.ScaryPotterStart;
                break;
            }
            if (index >= 0) {
                var aWidget = mApp.mGameSelector.mMiniGamesScrollWidget;
                int x = TilePitch * (index - 1);
                aWidget.ScrollToPoint(new CGPoint(Math.Clamp(x, 0, Math.Max(0, mWidth - aWidget.mWidth)), 0), true);
            }
        }

        public LawnApp mApp;

        public MiniGamesWidgetListener mListener;

        public MiniGameMode mMode;
    }
}
