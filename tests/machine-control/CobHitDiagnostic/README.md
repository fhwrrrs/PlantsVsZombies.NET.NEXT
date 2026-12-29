# Cob target pickup: narrow ordinary-input diagnostic

This independent, desktop-GL test uses a disposable Pool Endless fixture. It
reuses PoolSmoke's normal seed chooser, places two real cobs in R1C3/R5C3 and
sets initial sun to 1500 as test setup, then leaves clock, RNG, enemy roster,
plant state, cooldown, and drop creation untouched. It waits until both cobs
mature and an actual natural pickup becomes visible. No injected coin, forced
fire or direct plant/target state change is used.

At one observed board tick and one point on the same actual coin, the driver
records public hover hit and actual press hit; uses ordinary WidgetManager
mouse callbacks to select and fire; then calls real SexyAppBase.TouchBegan and
TouchEnded (same entry chain the Android Vulkan launcher maps into). The
reflection probe reads the internal press hit helper if present. It does not
replace the real input dispatch. A subsequent nearby None hit must fire a
ready cob and produce a native projectile. Normal desktop collection is
verified on a distinct second natural pickup because collecting the original
would destroy the same-object comparison.

## Reproduction

Use an isolated, matching desktop GL Release binary, its dependency/runtime
configuration JSON, and your own legal matching Content. Never point the test
at normal saves. The Python driver creates a new disposable save path.

```sh
dotnet build tests/machine-control/CobHitDiagnostic/CobHitDiagnostic.csproj \
  -c Release -p:GameDir=/absolute/path/to/game
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null \
LIBGL_ALWAYS_SOFTWARE=1 python -u tests/machine-control/CobHitDiagnostic/check.py \
  /absolute/path/to/game \
  tests/machine-control/CobHitDiagnostic/bin/Release/net10.0/CobHitDiagnostic.dll \
  /absolute/path/to/new-evidence.jsonl --expect fixed
```

Use `--expect baseline` for the unmodified pre-fix executable. Both expectations
are strict: baseline means selected desktop click remains Ready and coin not
collected; fixed means hover still Coin, selected desktop press is None, true
mouse action starts firing with the coin untouched. Both must preserve touch
collection and normal mouse collection, and must fire when truly clear of
pickups. Fixed additionally requires distinct first and second mature cobs and
two observed native projectiles. The direct callback test verifies shared
managed touch dispatch, **not Android hardware or SDL native touch mapping on a
physical phone**.

## Source diagnosis and observed result

Original 1.0.0.1051 C++ decompilation reference `Lawn/Board.cpp` (user project,
not a fresh binary disassembly) filters coin hit tests to normal/hammer cursor
(4281–4303), skips plant hits with an active cob target (4189–4192), and fires
on None hit (4554–4561). Prior NEXT omitted the coin cursor gate for touch.
The narrow fix uses an internal press-specific dispatch. Public MouseHitTest,
touch hit behavior, and non-cob desktop press behavior remain unchanged.

- Original pinned GL SHA256:
  `fe58ad81b5527304935f3591bc6dc4016eb734ce24a04814231a33a9955d3591`.
  Natural Sun id826 at board point (377,141), tick626: selected desktop click
  blocked, coin untouched; true touch collected, no firing; adjacent point
  (387,141) fired and produced projectile id827 tick831.
- Fixed pinned GL SHA256:
  `f2d186d69220d48858dc06408181d31d20d94f61e3d281556b052cb29caf3e32`.
  Natural Sun id825 at board point (317,138), tick626: public hover Coin;
  actual desktop press None; genuine mouse click R1C3 fired, target (349,172),
  and coin not collected. Same tick/point/coin, R5C3 touch press Coin; real
  touch collected with the second cannon still Ready; adjacent point (327,138)
  fired second cannon. Native projectile ids826/827 appeared tick831 (row2,
  x309/321). Another natural Sun id828 tick958 collected through normal mouse
  press. Strict fixed expectation passed.

The two narrow runs used natural RNG, not identical seeds or an identical
pickup between runs; each is a same-entity paired comparison in its own run.
No original W2000 four-run outcome is changed, overwritten or recalculated
by this test. This does not prove every potential occlusion is a pickup, nor
constitute a complete gameplay/AvZ compatibility test. A separate high-stage
diagnostic reproduced the original slow-type +278 rejections as actual silver
coin hits; its own evidence is independent from this narrow Sun diagnostic.

Local build/test evidence (not checked into repository):

| Artifact | SHA256 |
|---|---|
| Diagnostic DLL (updated baseline/fixed harness) | 8e599b58b8fbdab3cdf49058daa29906776db20e7d933edce34a315de341e704 |
| `/tmp/pvz-cob-hit-baseline2.jsonl` (initial baseline) | 8dd12117500d91f8d27ea10730fd64c4c6cd030ea3c7e11d964013b0608e5519 |
| `/tmp/pvz-cob-hit-baseline2.log` | 0e7cd3f4553de55a606eaf788d335ec0f0e08d26a39dd0cdddf4344b88faa2de |
| `/tmp/pvz-cob-hit-fixed.jsonl` | 2b9100d7cb0e5db1e7efef34ce00bc6dc3019f74f5b74f2d3ab3b05c6b72e37b |
| `/tmp/pvz-cob-hit-fixed.log` | 0b54a6ecc7a34b7e9b69fe00c7224cdcc1d5781f2f5ec0160b25cc44b8d29b1d |
| `/tmp/pvz-cob-hit-baseline-final.jsonl` (same updated harness, pre-fix pin) | 1a37e0aa4bbd7e55687a8a9a142d9961989a4c6ab9763eddbf112c3a1ca56f9d |
| `/tmp/pvz-cob-hit-baseline-final.log` | dcd4d50fec34b2eac6a4d5cae30a8e4a53b3b0943cea9e5ea5a36fef778066b9 |

Updated harness retested against the same unmodified baseline: tick626
Sun id825 at (260,65), old press Coin and actual R1C3 mouse click blocked;
touch collected without firing; nearby (270,65) fired and projectile id826
appeared tick831; normal mouse collected Sun id827 tick1226. Strict baseline
expectation also passed (exit 0), contrasting fixed's two actual projectiles.
