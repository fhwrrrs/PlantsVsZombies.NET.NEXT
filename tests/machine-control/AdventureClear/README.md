# Full ordinary Adventure 1-1 smoke — passed

This is a normal tutorial playthrough, not an endless formation or a cheat/test
board. It uses a new disposable profile, native loading/name/menu clicks, ordinary
stdio requests based only on observed seeds/plants/visible natural sun, and
normal engine rules for planting, cost, cooldown, movement and zombie spawning.
The game itself decides victory. Once the actual final seed packet appears and
the combat API is gated inactive, the small test-only C# driver observes it and
uses the standard board mouse hit-test/click path to collect the reward.
No profile level/unlock, game clock, plant/coin/zombie state is modified by the
driver. No game resource is included.

Use a resource-backed PCGL Release build:

    dotnet build tests/machine-control/AdventureClear -c Release -p:GameDir=/absolute/game-output
    SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1 DOTNET_PROCESSOR_COUNT=2 LP_NUM_THREADS=2 python3 tests/machine-control/AdventureClear/check.py /absolute/game-output /absolute/AdventureClear.dll /path/to/dotnet

The exact old package resources are not assumed present elsewhere; this test
requires your own legitimate Content, as the game does.

## Verified run (2026-12-26)

- Linux software OpenGL, normal Release executable/driver; 0 warnings, 0 errors.
  Game Lawn.dll SHA256 fe58ad81b5527304935f3591bc6dc4016eb734ce24a04814231a33a9955d3591.
  Test driver SHA256 cf7f9e5de179770e171df0ce3ef8897181a733e724cb771997c32f6570fc796c.
- Start snapshot: 1-1, 150 sun, zero plants/visible zombies, zero waves.
- Ordinary planting receipts: R3C1 tick16, R3C3 tick1162, R3C5 tick3659.
  Eight visible natural sun click dispatches; no rejected combat request.
- Observed first samples of natural waves 1–4: tick1267, 2312, 3063, 4023
  (sample ticks, not asserted to be exact spawn ticks).
- Actual native final reward Sunflower visible at tick5293, all four waves,
  native award gate true. Ordinary reward mouse click accepted at tick5293.
- Native award screen: player level 2, Sunflower available, native reward click true.
- Entire process 91.18 seconds including startup, 11 ordinary combat requests,
  normal reward click, test exit 0.

This proves a complete ordinary 1-1 game under the tested controller and
environment; it does not prove full adventure/20-wave endless/full source
compatibility or support Windows/Android builds.
