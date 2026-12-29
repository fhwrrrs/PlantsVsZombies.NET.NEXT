# AvZ2 visible zombie phase and attack-cue animation

Historical 241030 original public interface:
`b964abcc83fffcaa55334a3253abb6781b02772f / inc/avz_pvz_struct.h`.
It documents State70 as raised giant hammer and implements IsHammering as
State==70; StateCountdown, Ordinate and AnimationPtr/CirculationRate are
the raw phase clock, vertical coordinate and animation object's current
normalized animation progress respectively.

The user's authorized original-source reference was also checked:
`pvz-function-rewrite` tree containing `ConstEnums.h`
(SHA256 2601042777012223c0a638f3265fc75f9c27451db50d35058623be92c531c175),
`Lawn/Zombie.cpp` (SHA256
988733d659017fe954e45fb4bb830c1b8f111a581abdd1f8b2b99278addcec2f),
and `Sexy.TodLib/Reanimator.cpp` (SHA256
04c95039b7a8a79c354a75037792f84db4b9a522c6fa42ee34d8e4c45aa44da3).
All 96 phase names matched NEXT names by normalized spelling and order,
including JackInTheBoxPopping16 and GargantuarSmashing70. The independent
runtime uses an explicit **named** mapping to historical values, never casts
the managed enum ordinal as if stable original data. New/unknown phases
yield unavailable, not a guessed code.

- Ordinate is the actual finite visible `Zombie.mPosY` in world coordinates,
  not a row approximation or an attack-box geometry substitution.
- State is the mapped actual visible phase; IsHammering is exactly State70.
- StateCountdown exposes only the **already visibly opening jack** cue,
  whose current mPhaseCounter is initialized at110 in both original C++
  and NEXT UpdateZombieJackInTheBox. The ordinary phase update decrements
  it only when not immobilized. We deliberately do not expose hidden
  randomly chosen time until an unopened box starts opening, or clocks
  of phases whose action is controlled by animation/other internal state.
- AnimationPtr implements historical immediate arrow syntax through a
  local value proxy, not native memory, a game object, pointer index or
  writable animation handle. Only established visible hammer/popping attack
  cues with a live active, nondead, nonempty body reanimation and finite
  native mAnimTime in [0,1] provide CirculationRate. The NEXT smash logic
  checks the actual animation's timed event at .64; FE's own .644 heuristic
  is not substituted for it. This is current native progress, not predicted
  future movement/time-to-hit. Retained proxy values fail closed when
  used outside their original active callback frame.
- Existing visible-enemy gate is unchanged; fog, storms, invisibility,
  offscreen, underground, dying and other excluded objects cannot reveal
  any additional phase/animation. No polling/scanning was added outside
  ordinary explicitly requested frames, no game mutation.

Independent wire negotiation in this worktree: `PVZ_AVZ2_ZSTATE=1`
requests READY10 in a non-preview/non-selection host. ZSTATE follows
ITEMS, SEEDCD and ZDETAIL; each `ZS id ordinate state countdown rate`
in existing visible Z order must match its exact identity, and the table
must have equal bounded count. -1 denotes unavailable state/countdown/rate.
Legacy FRAME rows remain unchanged; absent ZSTATE causes accessor errors,
not fake defaults. Existing roster/deck modes retain their old negotiation
here pending the parent integration; no hidden data extension by them.

## Validation

```
dotnet run -c Release --project tests/machine-control/ZombieState
python tests/machine-control/ZombieState/check.py
```

C# end-to-end projection policy doubles: 11 assertions PASS. Python/C++20
actual entry/wire/replay: 4 tests PASS, including stale-animation rejection
on second frame and two recorded frame round-trip. Old regression suites:
VisibleFrame34, ZombieDetail5, PlaceItems5, AvZ2Host9, AvZ2Replay9,
AvZ2Sdk5 PASS. Linux desktop GL Release 0 errors, SHA256
9913b5bf900df8a626366d70db30de9bcd4f639fb9b6b317e8a849a2f798b4df.

The user's pinned FE source `11217f6d6be5396e361edb6ac92584f47ee06297`,
`global.h` bytes SHA256
03a56794c506beb8f8497e70ffc0d9fdf98d525177f8bcdc0a4092c58b1d12fd.
Exact original spans 17–18, 110–114 and 156–157 (Judge class delimiters,
HammerRate method and its constant) compiled using
g++ -std=c++23 -Wall -Wextra -Werror -pedantic-errors -fsyntax-only.
Temporary translation unit SHA256
ade7308b6245cddbece1d7bb8143db1452b321070d8b7e3deacc7e70d4937a71.
Original code was not linked/executed/vendorized. Other collision helpers
require independent geometry changes and are not declared solved here.

The planned single real game observation uses the existing synthetic
LatePool2000 driver and a new native slow-type mature twelve-cannon checkpoint.
During the actual play phase the trusted C++ observer issues no combat commands,
does not change enemies/timing/health, and explicitly disables automatic
collection. It waits only for natural visible Jack16 and Giant70 cues.
A fresh fixture creation attempt timed out before the first seed chooser
response (only disposable user profile created; no combat, no source
checkpoint, no jack or giant event). Log SHA256
036c00110cb620d86487834c5fb52be7d6a919aef5e8587f39bced593c5fabb8.
This is **not** a live success. Parent instructed not to repeat or fabricate
a game scene. The bounded `live.py` and `live.cpp` remain available for a
later already-authorized natural day fixture. If using a new setup:

```
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1 \
python tests/machine-control/LatePool2000/check.py create /tmp/pvz-wave2000-new-state slow
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1 \
python tests/machine-control/ZombieState/live.py GAME_DIR LATE_POOL_DLL DOTNET /tmp/pvz-wave2000-new-state
```

Requires matching locally authorized Content, disposable saves, and a
working native frontend. Fog-high-wave results cannot prove these visible
state APIs, because hidden enemies correctly never enter their table.
