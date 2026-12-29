# Ordinary visible zombie timing fields

The AvZ 2.8.2 / 241030 public historical source is pinned to
`b964abcc83fffcaa55334a3253abb6781b02772f` (the source archive SHA256 observed
was ebdf0040f63a5a51b87c7384bc01c0bf01fbcc2c40b513f2334be9afeb515cde).
Its public `inc/avz_pvz_struct.h` names the following four fields:

| Original read-only method | NEXT source field | Meaning |
|---|---|---|
| ExistTime() | mZombieAge | Actual zombie object's age; reset by initialization, incremented in Zombie.Update |
| SlowCountdown() | mChilledCounter | Remaining native chilled/slow duration |
| FreezeCountdown() | mIceTrapCounter | Remaining native ice immobilization duration |
| FixationCountdown() | mButteredCounter | Remaining native butter immobilization duration |

NEXT's `Zombie.Reset/ZombieInitialize`, `Update`, `ApplyChill`,
`HitIceTrap`, `ApplyButter` and ordinary status-update logic establish the
actual values and units. This is not a reconstruction from first visibility
or the game clock, no approximation of a hidden spawn roster, no invented
animation state, and not a promise of original binary equivalence.
Negative/inconsistent source counters are explicitly unavailable; they do
not become zero. Old recordings lack these fields and access throws.

These fields are projected only with the already legal visible, alive,
on-screen zombie identity. The existing fog, storm, invisible, offscreen,
underground, inactive and excluded zombie gates remain unchanged. A hidden
object cannot gain a separate detail record. The detailed wire requires
exact one-to-one identity in the existing ordered visible Z rows, and
rejects missing, duplicate, mismatched, invalid or over-bound data. The
ordinary game has no additional updates or scanning when no frame is
requested. No original memory pointers or mutable fields are introduced.

Independent optional protocol negotiation in this worktree:
`PVZ_AVZ2_ZOMBIE_DETAIL=1` requests READY 4. The original Z row remains
unchanged; a `ZDETAIL n` block after optional ITEMS consists of exactly
n `ZD id age slow freeze fixation` rows in the same order as the visible
Z table; -1 represents explicitly unavailable data. The branch integrating
other negotiated extensions may also place SEEDCD before ZDETAIL.
Legacy READY 1/2 and old logs remain readable. New recordings replay
through the same bounded validator, not through game-state access.

## Tests

```sh
dotnet run -c Release --project tests/machine-control/ZombieDetail
python tests/machine-control/ZombieDetail/check.py
```

The state-only C# fixture tests actual visible-frame projection, cache,
timer-only delta, invalid values, occlusion, pause and death. The independent
C++20 wire tests exercise real SDK entry and recorded round-trip, including
old wire and unavailable fields. All tests use only self-authored test code.

The user's FE reference source is pinned to
`11217f6d6be5396e361edb6ac92584f47ee06297`. Exact original `global.h`
(SHA256 03a56794c506beb8f8497e70ffc0d9fdf98d525177f8bcdc0a4092c58b1d12fd)
byte spans 17-18, 89-92, 102-105, 157 (the `Judge::IsZombieExist` and
`Judge::IsRefreshZombie` definitions, with class delimiters) compile
with g++ -std=c++23 -pedantic-errors -Werror -fsyntax-only. The temporary
independent translation unit SHA256
72d908a5f4efde35976bdaa530d4f9b2139aa8cbbd870c9ae81fa9e84ae1548f.
No original script or third-party code was linked, executed or vendored.
The complete original FE script and hidden fog strategy remain out of scope.

A single real ordinary GL test can be run with the existing isolated
PoolSmoke driver, your own matching authorized Content, and this SDK:

```sh
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1 \
python tests/machine-control/ZombieDetail/live.py GAME_DIR POOL_SMOKE_DLL DOTNET
```

The normal card and coffee commands are real player operations after the
fixture is playing; the C++ worker only observes the actual freeze/slow
counters and checks one-to-one progression against later observed ticks.
The fixture creates a disposable game, not user saves.

## Observed actual game result

GL Release build completed with 0 errors (assembly SHA256
28b162d93c8d8573bf47e762110a6595960c10a1399dc18c90ff84684fe747c0).
A preliminary attempt at board tick11 was correctly rejected because the
ordinary starting cooldown had not elapsed. The corrected short validation
waited for the real native Ice-shroom ready flag at tick3502; Ice-shroom and
Coffee Bean had actual planted receipts at 3513 and 3519.

The same natural visible normal zombie, ID828 in the sixth row, was observed
before freeze at tick3516 with age1716, slow0, freeze0, butter0 and HP270.
The actual worker subsequently received through the READY4 wire:

| Native tick | Age | Slow | Freeze | Butter | x | HP |
|---:|---:|---:|---:|---:|---:|---:|
| 3820 | 2020 | 1997 | 438 | 0 | 624.1402 | 250 |
| 3836 | 2036 | 1981 | 422 | 0 | 624.1402 | 250 |

Across sixteen actual game ticks, age increased by sixteen while slow and
freeze each decreased by sixteen. The C++ SDK worker requested no game
operations (62 captured frames, 0 requests, 0 receipts), and the independent
host trace matched those observations. The real Ice-shroom caused the
damage/stationary position. Butter remained unset in this run; its nonzero
mapping is covered by the projection and wire tests, not claimed as an
independently live butter-hit experiment. This was not a full survival round
or source-equivalent original-game timing comparison.

Evidence log SHA256 047dc60925de0bd5bd9bd18df7ca5b725acb16a48fd454cb13065e3f895448f9.
New tests passed: 9 C# projection assertions, 5 Python/C++ wire tests.
Existing regressions passed: VisibleFrame34 assertions, PlaceItems5,
AvZ2Host9, AvZ2Replay9, AvZ2Sdk5.
