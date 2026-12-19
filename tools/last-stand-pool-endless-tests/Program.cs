using System.Buffers.Binary;
using System.Diagnostics;
using System.Reflection;
using System.Text;
using Lawn;
using Microsoft.Xna.Framework;
using Sexy;
using Color = Microsoft.Xna.Framework.Color;

sealed class LastStandTests : Sexy.Main
{
    private const GameMode Variant = GameMode.ChallengeLastStandPoolEndless;
    private delegate int FillWave(int seed, uint profileId, int round, int wave, Span<ZombieType> output);
    private static int checks;
    private readonly Stopwatch watch = Stopwatch.StartNew();
    private static string evidence = "", run = "";
    private string capture;
    private long ready;
    private int phase, dragCount, placement, paidRoundSun, oldFlags;
    private bool gameStarted;
    private int stage => GlobalStaticVars.gLawnApp.mBoard?.mChallenge.mSurvivalStage ?? -1;
    private static bool Resume => run == "resume";
    private static bool Rules => run == "rules";
    private static bool Native => run == "normal" || Resume;
    private static bool Old => run == "legacy";
    private static bool Locked => run == "locked";
    private static bool BootRestore => run == "boot-truncated";
    private static bool BadSave => run is "bad-header" or "truncated" or "boot-truncated";
    private static byte[] RejectedBytes() => run == "bad-header"
        ? [0x4f,0x4c,0x44,0x21,123,0,0,0,56,11,43]
        : [0x4c,0x53,0x45,0x31,123,0,0,0,0,0];
    private static bool NewProfile => run.StartsWith("fresh-");
    private static GameMode FreshMode => run switch
    {
        "fresh-day" => GameMode.SurvivalEndlessStage1,
        "fresh-night" => GameMode.SurvivalEndlessStage2,
        "fresh-fog" => GameMode.SurvivalEndlessStage4,
        _ => GameMode.SurvivalEndlessStage5
    };
    private static int Pitch(MiniGamesWidget gallery) => (int)gallery.GetType()
        .GetProperty("TilePitch", BindingFlags.Instance | BindingFlags.NonPublic)!.GetValue(gallery)!;
    private static GameMode Desired => Old ? GameMode.ChallengeLastStand : Variant;

    private static void Check(bool ok, string message)
    {
        if (!ok) throw new Exception("FAIL " + message);
        checks++; Console.WriteLine("PASS " + message);
    }
    private void Next(int next, int ms = 100) { phase = next; ready = watch.ElapsedMilliseconds + ms; }
    private static MethodInfo Method(object owner, string name) => owner.GetType()
        .GetMethod(name, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)!;
    private static T Get<T>(object owner, string name) => (T)owner.GetType()
        .GetField(name, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)!.GetValue(owner)!;
    private static string Doc(string store, string file) => Path.Combine(store, "docs", file);
    private string Store => mGameConfig.mStoragePath;
    private static void BeforeClick(LawnApp app, int x, int y)
    {
        if (x < 0 || x >= Constants.BOARD_WIDTH || y < 0 || y >= Constants.BOARD_HEIGHT)
            throw new Exception($"Click outside viewport {x},{y}");
        app.mWidgetManager.MouseMove(x, y);
    }
    private static void Click(LawnApp app, int x, int y)
    {
        BeforeClick(app, x, y);
        app.mWidgetManager.MouseDown(x, y, 1); app.mWidgetManager.MouseUp(x, y, 1);
    }
    private static void Click(LawnApp app, Widget widget)
    {
        var pt = widget.GetAbsPos();
        Click(app, (int)pt.mX + widget.mWidth / 2, (int)pt.mY + widget.mHeight / 2);
    }
    private static void Click(LawnApp app, Widget owner, GameButton button)
    {
        var pt = owner.GetAbsPos();
        int x = (int)pt.mX + button.mX + button.mWidth / 2, y = (int)pt.mY + button.mY + button.mHeight / 2;
        BeforeClick(app, x, y); button.Update(); Click(app, x, y);
    }
    private static void DragGallery(LawnApp app)
    {
        var w = app.mWidgetManager;
        w.MouseMove(745, 85); w.MouseDown(745, 85, 1);
        for (int i = 1; i <= 14; i++) w.MouseMove(745 - i * 49, 85);
        w.MouseUp(59, 85, 1);
    }
    private void Capture(LawnApp app, string name)
    {
        if (!Native) return;
        app.mWidgetManager.MouseMove(Constants.BOARD_WIDTH - 5, Constants.BOARD_HEIGHT - 5);
        capture = name;
    }
    public static void Main(string[] args)
    {
        run = args[0]; evidence = Path.GetFullPath(args[2]);
        Directory.CreateDirectory(evidence);
        using var game = new LastStandTests();
        game.mGameConfig = new LawnGameConfig
        {
            mStoragePath = Path.GetFullPath(args[1]), mIronpythonEnabled = false,
            mLocale = Constants.LanguageIndex.en, mScreenSize = new TPoint(800, 480)
        };

        game.Run();
        Check(game.phase == 99, "native game loop stopped normally");
        Console.WriteLine($"PASS TOTAL {checks}");
    }
    protected override void Draw(GameTime t)
    {
        base.Draw(t);
        if (capture == null) return;
        int w = GraphicsDevice.PresentationParameters.BackBufferWidth, h = GraphicsDevice.PresentationParameters.BackBufferHeight;
        var px = new Color[w * h]; GraphicsDevice.GetBackBufferData(px);
        var rgb = new byte[px.Length * 3];
        for (int i = 0; i < px.Length; i++) { rgb[i * 3] = px[i].R; rgb[i * 3 + 1] = px[i].G; rgb[i * 3 + 2] = px[i].B; }
        using var f = File.Create(Path.Combine(evidence, capture + ".ppm"));
        f.Write(Encoding.ASCII.GetBytes($"P6\n{w} {h}\n255\n")); f.Write(rgb);
        Console.WriteLine("CAPTURE " + capture); capture = null;
    }
    private static bool ReadyToBuild(Board b) => b != null && b.mStoreButton != null && !b.mStoreButton.mDisabled &&
        b.mChallenge.mChallengeState == ChallengeState.Normal && !b.mStoreButton.mBtnNoDraw;
    private void Plant(Board b, LawnApp a, SeedType seed, int col, int row)
    {
        var bank = b.mSeedBank;
        var packet = bank.mSeedPackets.Take(bank.mNumPackets).First(p => p.mPacketType == seed);
        Click(a, b.mX + bank.mX + packet.mX + 10, b.mY + bank.mY + packet.mY + 10);
        Click(a, b.mX + (int)((b.GridToPixelX(col, row) + 32) * Constants.S),
            b.mY + (int)((b.GridToPixelY(col, row) + 34) * Constants.S));
        Check(b.mPlants.Any(p => !p.mDead && p.mPlantCol == col && p.mRow == row && p.mSeedType == seed),
            $"native planted {seed} at {col},{row}");
    }
    private static void Choose(LawnApp a, SeedChooserScreen sc, SeedType seed)
    {
        int x = 0, y = 0;
        sc.mSeedPacketsWidget.GetSeedPosition(seed, ref x, ref y);
        var pt = sc.mSeedPacketsWidget.GetAbsPos();
        Click(a, (int)pt.mX + x + 13, (int)pt.mY + y + 16);
    }
    protected override void Update(GameTime t)
    {
        base.Update(t);
        var a = GlobalStaticVars.gLawnApp;
        if (watch.ElapsedMilliseconds > (Native ? 360000 : 100000))
            throw new Exception($"Timeout {run} phase={phase} stage={stage} scene={a?.mGameScene} wave={a?.mBoard?.mCurrentWave}");
        if (a == null || !a.mLoaded || watch.ElapsedMilliseconds < ready || capture != null) return;
        var b = a.mBoard;
        var s = a.mGameSelector;
        switch (phase)
        {
            case 0:
                a.mPlayerInfo ??= a.mProfileMgr.AddProfile("Astra QA");
                if (!Resume && !NewProfile)
                {
                    // Entry/seed availability fixture only; no preplaced plants, score or global play cheats.
                    a.mPlayerInfo.mHasUnlockedMinigames = true;
                    a.mPlayerInfo.mFinishedAdventure = 1;
                    a.mPlayerInfo.mMiniGamesUnlocked = Locked ? 1 : (int)GameMode.MiniGameCount;
                    a.mProfileMgr.Save(); a.mPlayerInfo.SaveDetails();
                    if (BadSave)
                    {
                        string path = Doc(Store, "userdata/game1_123.dat");
                        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                        File.WriteAllBytes(path, RejectedBytes());
                    }
                }
                Check(!a.mDebugKeysEnabled && !a.mTodCheatKeys, "no debug or cheat keys");
                if (BootRestore)
                {
                    // Enter through the production title-screen restore path, not a direct board decoder.
                    a.mRestoreLocation = RestoreLocation.Board;
                    a.mRestoreGameMode = Variant;
                }
                if (a.mTitleScreen != null) a.LoadingCompleted();
                Next(BootRestore ? 60 : 1, 1400); break;
            case 1:
                if (s == null) return;
                Click(a, s.mMoreWaysToPlayButton); Next(2, 1200); break;
            case 2:
                if (s == null || s.mSlideCounter != 0) return;
                if (NewProfile)
                {
                    var gallery = s.mMiniGamesWidget;
                    Check(!a.mPlayerInfo.mHasUnlockedMinigames && !a.mPlayerInfo.mHasUnlockedPuzzleMode, "fresh profile retains all old unlock flags");
                    Check(gallery.GetModeLevelCount() == 0 && gallery.GetDrawPadlock() && gallery.mWidth == 5 * Pitch(gallery),
                        "fresh carousel has original lock then exactly four additional cards");
                    Check(a.GetNumTrophies(ChallengePage.Survival) == 0 && a.GetNumTrophies(ChallengePage.Challenge) == 0,
                        "fresh profile does not gain any trophies");
                    int i = run switch { "fresh-day"=>1, "fresh-night"=>2, "fresh-fog"=>3, _=>4 };
                    Click(a, (int)gallery.GetAbsPos().mX + i * Pitch(gallery)+Pitch(gallery)/2,84);
                    Check(a.mGameMode==FreshMode && a.IsSurvivalEndless(a.mGameMode), "normal gallery click launches the corresponding existing mode "+FreshMode);
                    var pool = File.Exists(Doc(Store,"userdata/game1_13.dat"));
                    Check(!pool && !a.mPlayerInfo.mHasUnlockedMinigames, "no regular Pool save or Mini Game unlock side effect");
                    Next(99); Exit(); break;
                }
                Check((bool)Method(s.mMiniGamesWidget, "HasLastStandPoolEndlessEntry").Invoke(s.mMiniGamesWidget, null)! != Locked,
                    "extra card only when original Last Stand is playable");
                if (Locked) { Next(99); Exit(); break; }
                Next(3); break;
            case 3:
                int pitch = Pitch(s.mMiniGamesWidget);
                int idx = Old
                    ? Enumerable.Range(1, (int)GameMode.MiniGameCount).Single(i =>
                        s.mMiniGamesWidget.GetGameModeMiniGames(i) == (int)GameMode.ChallengeLastStand) - 1
                    : (int)Method(s.mMiniGamesWidget, "LastStandPoolEndlessTile").Invoke(s.mMiniGamesWidget, null)!;
                int x = (int)s.mMiniGamesWidget.GetAbsPos().mX + pitch * idx + pitch / 2;
                if (x > 770)
                {
                    if (++dragCount > 10) throw new Exception("Could not drag to original/extra card.");
                    DragGallery(a); Next(3, 280); break;
                }
                Check(x >= 10, "right mini-game tile visibly reachable through native drag");
                Capture(a, Resume ? "04-best-and-resume" : "01-new-menu-card");
                Next(4); break;
            case 4:
                pitch = Pitch(s.mMiniGamesWidget);
                idx = Old
                    ? Enumerable.Range(1, (int)GameMode.MiniGameCount).Single(i =>
                        s.mMiniGamesWidget.GetGameModeMiniGames(i) == (int)GameMode.ChallengeLastStand) - 1
                    : (int)Method(s.mMiniGamesWidget, "LastStandPoolEndlessTile").Invoke(s.mMiniGamesWidget, null)!;
                Click(a, (int)s.mMiniGamesWidget.GetAbsPos().mX + pitch * idx + pitch / 2, 84);
                Check(a.mGameMode == Desired, "native tile launches the expected distinct mode");
                Next(BadSave ? 60 : Resume ? 50 : 5, 300); break;
            case 5:
                var sc = a.mSeedChooserScreen;
                if (sc == null || sc.mY != 0 || b == null || !b.mCutScene.mSeedChoosing) return;
                Check(b.StageHasPool() && b.mNumWaves == 10 && b.mSunMoney == 5000, "pool, 10 waves, 5000 starting sun");
                Check(!a.IsSurvivalMode() && !a.IsSurvivalEndless(a.mGameMode), "not one of the old Survival modes");
                foreach (var seed in new[] { SeedType.Sunflower, SeedType.Puffshroom, SeedType.Seashroom,
                    SeedType.Sunshroom, SeedType.Twinsunflower })
                    Check(sc.SeedNotAllowedToPick(seed), $"original/reference banned seed: {seed}");
                if (Rules || Old)
                {
                    DoRuleFixtures(a, b);
                    Next(99); Exit(); break;
                }
                Choose(a, sc, SeedType.Repeater);
                Next(6, 360); break;
            case 6:
                Check(a.mSeedChooserScreen.mSeedsInBank == 1, "native Repeater choice");
                Choose(a, a.mSeedChooserScreen, SeedType.Lilypad);
                Next(7, 370); break;
            case 7:
                sc = a.mSeedChooserScreen;
                Check(sc.mSeedsInBank >= 2, "native Lily Pad choice");
                if (sc.mSeedsInBank < b.mSeedBank.mNumPackets)
                {
                    SeedType[] more = [SeedType.Peashooter, SeedType.Wallnut, SeedType.Cherrybomb, SeedType.Snowpea, SeedType.Potatomine, SeedType.Squash];
                    Choose(a, sc, more[sc.mSeedsInBank - 2]);
                    Next(7, 380); break;
                }
                Check(!sc.mStartButton.mDisabled, "the full native seed bank is selected");
                Click(a, sc, sc.mStartButton); Next(8, 300); break;
            case 8:
                if (a.mGameScene != GameScenes.Playing || !ReadyToBuild(b)) return;
                Check(b.mSunMoney == 5000 && b.mCurrentWave == 0, "native prep starts before any zombies");
                Capture(a, "02-opening-budget");
                Next(9, 200); break;
            case 9:
                if (placement < 6)
                {
                    Plant(b, a, SeedType.Lilypad, placement / 2, 2 + placement % 2);
                }
                else if (placement < 24)
                {
                    int i = placement - 6;
                    Plant(b, a, SeedType.Repeater, i / 6, i % 6);
                }
                else
                {
                    Check(b.mPlants.Count(p => !p.mDead && p.mSeedType == SeedType.Repeater) == 18, "18 plants placed through ordinary inputs");
                    oldFlags = a.GetNumTrophies(ChallengePage.Challenge);
                    paidRoundSun = b.mSunMoney;
                    Console.WriteLine("SUN after spending " + paidRoundSun);
                    Click(a, b, b.mStoreButton);
                    gameStarted = true; Next(10, 400); break;
                }
                placement++; Next(9, 125); break;
            case 10:
                if (stage == 0)
                {
                    if (b == null || a.GetDialog(17) != null) throw new Exception("Normal defense lost before first round");
                    return;
                }
                if (stage != 1 || !ReadyToBuild(b) || b.mNextSurvivalStageCounter != 0) return;
                Check(gameStarted && b.mCurrentWave == 0 && !b.mLevelComplete, "naturally cleared round 1 and returned to native prep, not a win screen");
                Check(b.mSunMoney == paidRoundSun + 500, $"one +500 round grant ({paidRoundSun}->{b.mSunMoney})");
                Check(!b.mCoins.Any(c => !c.mDead && c.IsSun()), "no additional collectible legacy sun award");
                Check(a.GetNumTrophies(ChallengePage.Challenge) == oldFlags, "no original challenge trophy");
                Check((int)Method(a, "GetLastStandPoolBest").Invoke(a, null)! == 1, "independent local best = 1");
                File.WriteAllText(Path.Combine(evidence, "expected-round1-sun.txt"), b.mSunMoney.ToString());
                Capture(a, "03-round-1-bonus");
                Next(11, 250); break;
            case 11:
                Click(a, b, b.mMenuButton); Next(12, 250); break;
            case 12:
                var options = a.GetDialog(2);
                Check(options != null, "normal options opened");
                Click(a, Get<Widget>(options, "mBackToMainButton")); Next(13, 250); break;
            case 13:
                var leave = a.GetDialog(Dialogs.DIALOG_CONFIRM_BACK_TO_MAIN);
                Check(leave != null, "native save-and-leave confirmation");
                Click(a, Get<Widget>(leave, "mLawnYesButton")); Next(14, 350); break;
            case 14:
                if (a.mGameSelector == null) return;
                Check(File.Exists(Doc(Store, "userdata/game1_123.dat")), "separate normal board saved under mode 123");
                var own = File.ReadAllBytes(Doc(Store, "userdata/game1_123.dat"));
                Check(IsTagged(own), "native variant save carries its independent header");
                Check(!Directory.Exists(Doc(Store, "board-recovery")), "old master does not acquire a recovery system");
                Check(!File.Exists(Doc(Store, "userdata/game1_" + (int)GameMode.ChallengeLastStand + ".dat")) && !File.Exists(Doc(Store, "userdata/game1_13.dat")),
                    "normal save does not create or reuse old five-flag / Pool Survival slots");
                Next(99); Exit(); break;
            case 50:
                var resume = a.GetDialog(37);
                if (resume == null) return;
                Click(a, Get<Widget>(resume, "mContinueButton")); Next(51, 450); break;
            case 51:
                if (a.mGameScene != GameScenes.Playing || !ReadyToBuild(b)) return;
                int expected = int.Parse(File.ReadAllText(Path.Combine(evidence, "expected-round1-sun.txt")));
                Check(stage == 1 && b.mSunMoney == expected && b.mPlants.Count(p => !p.mDead) >= 18, "cold readback restores plant layout, round and exact sun with no duplicate +500");
                Check((int)Method(a, "GetLastStandPoolBest").Invoke(a, null)! == 1, "independent record survives restart");
                Capture(a, "05-resumed-planning"); Next(52, 250); break;
            case 52:
                Click(a, b, b.mStoreButton); Next(53, 650); break;
            case 53:
                Check(stage == 1 && b.mChallenge.mChallengeState == ChallengeState.LastStandOnslaught,
                    "real Continue Onslaught starts the second round");
                Capture(a, "06-second-onslaught"); Next(54); break;
            case 54:
                Next(99); Exit(); break;
            case 60:
                Check(s != null && b == null && a.mSeedChooserScreen == null && a.GetDialog(49) != null,
                    "production entry shows a load error at the gallery; no new board or seed chooser started");
                Check(File.ReadAllBytes(Doc(Store, "userdata/game1_123.dat")).SequenceEqual(RejectedBytes()),
                    "original rejected snapshot retained byte-for-byte");
                Next(99); Exit(); break;
        }
    }
    private static Sexy.Buffer StrictBuffer(byte[] bytes)
    {
        var buffer = new Sexy.Buffer { Data = bytes };
        return buffer;
    }

    private static bool IsTagged(byte[] data) => data.AsSpan(0, 4).SequenceEqual("LSE1"u8) &&
        BinaryPrimitives.ReadInt32LittleEndian(data.AsSpan(4)) == (int)Variant;

    private void DoRuleFixtures(LawnApp a, Board b)
    {
        Check((int)GameMode.ChallengeZombiquarium == 122 && (int)Variant == 123 && (int)GameMode.SurvivalEndlessStage3 == 13,
            "existing mode IDs intact and new serialized ID distinct");
        if (Old)
        {
            for (int i = 0; i < 4; i++)
            {
                b.mChallenge.mSurvivalStage = i; b.mCurrentWave = 10; b.mNextSurvivalStageCounter = 500;
                int original = b.mSunMoney;
                Check(b.IsLastStandStageWithRepick() && !b.IsLastStandFinalStage(), $"old Last Stand running at flag {i + 1}");
                b.mChallenge.LastStandCompletedStage();
                Check(b.mSunMoney == original, "variant grant does not alter original bonus logic");
            }
            Check(b.IsLastStandFinalStage() && !b.IsLastStandStageWithRepick(), "ordinary Last Stand still ends on its fifth flag");
            a.mGameScene = GameScenes.Playing;
            b.mCurrentWave = 10; b.mNextSurvivalStageCounter = 0;
            b.FadeOutLevel();
            Check(b.mBoardFadeOutCounter > 0 && b.mChallenge.mSurvivalStage == 4, "ordinary fifth flag takes production award/fade path");
            return;
        }
        var rules = typeof(Board).Assembly.GetType("Lawn.LastStandPoolEndlessRules")!;
        var generate = (FillWave)rules.GetMethod("FillWave", BindingFlags.Static | BindingFlags.NonPublic)!.CreateDelegate(typeof(FillWave));
        var wave = new ZombieType[50]; var repeat = new ZombieType[50];
        int generated = 0;
        var stages = Enumerable.Range(0, 251).Append(int.MaxValue - 1).Append(int.MaxValue);
        foreach (int round in stages)
        for (int w = 0; w < 10; w++)
        {
            int n = generate(240887, 1, round, w, wave);
            int n2 = generate(240887, 1, round, w, repeat);
            if (n > 48 || n < 1 || n != n2 || wave[n] != ZombieType.Invalid ||
                !wave[..n].SequenceEqual(repeat[..n]) || wave[..n].Count(z => z == ZombieType.Flag) != (w == 9 ? 1 : 0))
                throw new Exception($"Invalid bounded wave {round}/{w} count={n}.");
            generated++;
        }
        Check(generated == 2530, $"{generated} bounded deterministic production waves tested");
        a.mGameScene = GameScenes.Playing;
        int prev = 0;
        foreach (int round in new[]{ 4, 5, 149, 150, 151, int.MaxValue - 1, int.MaxValue })
        {
            b.mChallenge.mSurvivalStage = round;
            b.mChallenge.mChallengeState = ChallengeState.LastStandOnslaught;
            b.mCurrentWave = 10; b.mNextSurvivalStageCounter = 0;
            b.mSunMoney = 510;
            Check(b.IsLastStandStageWithRepick() && !b.IsLastStandFinalStage(), $"no award or final stage at round index {round}");
            b.FadeOutLevel();
            int expected = round == int.MaxValue ? round : round + 1;
            Check(b.mSunMoney == 1010 && b.GetSurvivalFlagsCompleted() == expected && b.mCurrentWave == 0 && !b.mLevelComplete && b.mBoardFadeOutCounter < 0,
                $"one grant, saturating score and ordinary new-wave reset at index {round}");
            b.mChallenge.LastStandCompletedStage();
            Check(b.mSunMoney == 1010 && b.GetSurvivalFlagsCompleted() == expected, "duplicate settlement cannot pay or advance");
            Check((int)Method(a, "GetLastStandPoolBest").Invoke(a, null)! == expected && expected >= prev, "separate best is monotonic");
            prev = expected;
        }
        Check(!a.HasBeatenChallenge(Variant) && !a.UpdatePlayerProfileForFinishingLevel() && a.GetNumTrophies(ChallengePage.Challenge) == 0,
            "forced finishing hook can't touch or unlock original trophy entries");
        var withTag = new Sexy.Buffer();
        Check(b.SaveToFile(withTag), "production variant snapshot builds");
        byte[] bytes = withTag.Data;
        Check(IsTagged(bytes), "variant mode tag is present");
        var untagged = StrictBuffer(bytes.AsSpan(8).ToArray());
        try
        {
            b.LoadFromFile(untagged);
            throw new Exception("untagged ordinary board was accepted by variant loader");
        }
        catch (InvalidDataException) { Check(true, "variant rejects an ordinary-format board in its slot"); }
        a.mGameMode = GameMode.ChallengeLastStand;
        var ordinary = new Sexy.Buffer();
        Check(b.SaveToFile(ordinary) && !IsTagged(ordinary.Data), "old mode still writes the untagged master format");
        a.mGameMode = Variant;
        b.mLevel = 0;
    }
}
