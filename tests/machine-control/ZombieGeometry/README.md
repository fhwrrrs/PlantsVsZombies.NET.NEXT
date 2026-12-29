# Visible zombie horizontal geometry — AvZ2 241030 subset

The public official 2.8.2/241030 header at commit
[b964abcc83fffcaa55334a3253abb6781b02772f](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_pvz_struct.h#L712-L755)
(blob `c1d3fec423b20730868cce38cc2801c363828549`) defines local integer
`BulletAbscissa`, `AttackAbscissa`, and `HurtWidth` getters returning references.
NEXT supplies only their read-only values from the native current local hurt and
attack rectangles (`mZombieRect`, `mZombieAttackRect`); `AttackWidth` is an
additional safe NEXT helper, not an original public 241030 AZombie member.
Original FE's `ZombieAZM::AttackWidth` relies on private `MRef<int>` and a
forced derived cast. Neither is emulated. These methods do not return process
memory references, expose Y/animation/state, or claim running original 1051
geometry parity in all scenes.

Separate `EffectiveAttackLeft/Width` and `EffectiveHurtLeft/Width` are NEXT's
actual horizontal world-coordinate rectangles, including inverse orientation,
existing hurt-rectangle cache and native temporary vault/dolphin attack span.
A pure horizontal observe path matches `GetZombieRect/GetZombieAttackRect`
without populating the native cache or invoking animation-derived Y/height
code. Do not add Abscissa again to effective world coordinates. Local offsets
may be negative; width zero is valid. Unknown/legacy rows throw on geometry
access, never fabricate all-zero valid rectangles.

Only existing `VisibleFrame` eligible ordinary enemy records are enriched;
foreshadowing enemies, fog, hidden/storm/modal, underground etc. remain outside
the visibility gate. A bounded `ZGEOM n` block follows prior optional fields;
`ZG id available localAttackX localAttackWidth localBulletX localHurtWidth effectiveAttackLeft effectiveAttackWidth effectiveHurtLeft effectiveHurtWidth`.
Availability zero requires all eight values zero and exposes nothing. Identity,
order, count, visibility, signed coordinate and nonnegative width bounds are
validated on host and native parser. READY11 is explicitly requested by
`--zombie-geometry` / `run_live(...,zombie_geometry=True)`; legacy READY1–8
and S/Z records retain their existing format. Original chooser/roster startup
combination with geometry is out of this isolated extension's scope and fails
closed; integrators can combine later. Offline tape parser recognizes ZGEOM.

## Regressions (verified independently)

- `python3 tests/machine-control/ZombieGeometry/check.py`: C++20 strict actual
  executable, signed local and effective separate, old/unknown fallback throws,
  hidden/invalid identity/range/payload rejection, READY11 PASS, exact one-frame
  geometry tape recording/replay through the actual native script PASS. Existing
  VisibleFrame 34 policy checks, ZombieDetail 9 checks, combined READY6/7 and
  legacy wire replay, and AvZ2Host 9 tests PASS.
- `python3 tests/machine-control/ZombieGeometry/check_fe.py /path/to/FE/checkout`:
  immutable original FE commit `11217f6d6be5396e361edb6ac92584f47ee06297`, exact
  original complete `Judge::IsCherryExplode` SHA256
  `b57f46abe2e7c5c22858b4f6fc8acdbf5cfeff5bdae2d27864501ab321e32059`, and
  `_GetDefenseRange` SHA256
  `1160e624e1b6ece71bd7b6b34123068307ffaf92cfab00c6626a83aa76203a04` syntax-only
  PASS using the original complete GetPlantCoord and HasIntersection dependencies.
  Original complete `ZombieAZM` and `JudgeHit` remain BLOCKED on MRef; no fake
  declaration and never linked or executed third-party code.
- GL Release built: Lawn.dll SHA256
  `ae452025321873cf1582992fabf7046cb57eed54d4e3bd1ce318161df4a6ea09`.
  Actual native compiled Zombie rectangle getters, separate synthetic unattached
  object fixture (`NativeSmoke --rect-tests`), four cases PASS: uncached,
  preexisting cache (including changed raw local), reverse, vault override;
  observer never changes cache-valid flag. Not actual gameplay or cross-1051
  comparison.

## Native ordinary game smoke (pending)

Build driver against the legitimate resource-backed GL Release output:

```
dotnet build tests/machine-control/ZombieGeometry/NativeSmoke.csproj -c Release -p:GameDir=/absolute/game
# Use an isolated game output; Desktop Main changes cwd to the executable's base.
cp tests/machine-control/ZombieGeometry/bin/Release/net10.0/NativeSmoke.dll /absolute/game/ZGeometryQA.dll
python3 tests/machine-control/ZombieGeometry/live.py /absolute/game /absolute/game/ZGeometryQA.dll /path/to/dotnet
```

Fresh 1-1 driver navigates native menu, C++ script requests one ordinary
Peashooter, compares same-tick visible normal-zombie geometry to getters when
native hurt rectangle is cached. First attempt with isolated GL build did not
reach an active game by 165-second host limit; the driver was not beside Content
and the desktop initialization changes working directory to its base. Corrected
entry created a new isolated profile, but stopped to free resources for the main
QA task before obtaining a confirmed natural enemy comparison. The test now
checks the actual driver/resource directory upfront. Not counted as live pass.
Neither an entire original FE strategy nor game scoring stage verified here.
