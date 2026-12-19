# Last Stand: Pool (Endless) regression

The independent Last Stand card follows the ordinary mini-game slots and their padlock, immediately before the four appended Survival Endless cards, in the existing Mini Games gallery and only appears when the ordinary Last Stand is actually selectable. It is not one of the five Survival Endless modes. The original Last Stand still ends after five flags.

The variant starts on the regular pool with 5,000 sun, no falling sun, and the existing Last Stand build/onslaught cycle. Each completed round consists of ten waves and credits 500 sun once (the existing 9,990 bank cap still applies). Its seed restrictions name the supported reference entries: Puff-shroom, Sea-shroom, Sunflower, Sun-shroom and Twin Sunflower, including Imitater copies. Asset-specific seed ID 900 has no verified NEXT equivalent and is not assigned to a different plant.

Its local wave budget follows 4 + 0.27 points per elapsed wave, up to 48 points, with a 1.5 flag multiplier before the cap. Mapped zombie thresholds and weights come from the reference design; it uses the NEXT pool rules, only places Bungee on flag waves, and keeps the native final-wave reinforcement. No external executable, graphics or resource bundle is needed beyond the regular PCGL/PCDX installation. The source reference has both an endless marker and a 150-stage field; NEXT does **not** treat 150 as a final stage. The difficulty is bounded, and the recorded count saturates at the stored integer maximum without ending a run.

Mode 123 uses its own `game<player>_123.dat` (normal saves only, like the master baseline). Only mode 123 wraps the regular Board payload with an eight-byte `LSE1` + mode ID prefix, so other modes cannot be renamed into its slot. Existing ordinary Board and all PlayerInfo wire layouts and ordinary challenge achievements/unlock counters are unchanged. Its best flag count is written to a versioned, per-player `last-stand-pool-endless-<player>.score`; it is not a Survival, Adventure leaderboard or ordinary mini-game trophy. Save directories belong to the installation/profile launching the game. Older versions need not recognize the new mode or score.

## Isolated Linux verification

Use .NET 10 and a legitimate, compatible local PCGL Content directory. On a case-sensitive checkout, the existing master build references two files through a mis-cased `LawnModExtension/monomodutils` path. For a disposable checkout, create the untracked build-only symlink `ln -s MonoModUtils LawnModExtension/monomodutils` beforehand. The tests create disposable profiles and never use your regular game directory. The harness records actual raw game frames into its evidence directory. The `normal` and `resume` runs use native in-game mouse actions without gameplay acceleration, game-state writes after entry, or debug toggles. The `rules` and `legacy` runs deliberately construct distinct boundary fixtures; they are not natural playthroughs.

```sh
bash tools/last-stand-pool-endless-tests/run.sh /path/to/your/PCGL/Content
```

A successful run checks the four native extra modes from fresh locked accounts and no free trophies, the original gated entry, the intact old five-flag decision and award path, 2,530 deterministic bounded production waves, high-round transitions including 5/150/151 and integer saturation, no old trophy award, wrongly tagged and truncated state rejected through the normal gallery and the title-screen restore route without losing the save, natural play through one round, +500 once, save and cold readback, and the second onslaught from the existing Continue button. Check the job logs for the exact executed cases. Reference/asset files and generated runtime saves are never checked into Git.
