# FE observed-grid migration (AvZ C++ Phase 6)

The original FE helper file reads legacy Windows process memory, including
ice trail row addresses. This adapter does not emulate those addresses or
make any new engine/private-state access. Install by including
`<avz_fe_grid.h>` instead of the original *grid cooldown definitions*
(do not include both). Other FE dependencies remain separate.

Enable host **`--grid-cooldown --plant-reject`**, negotiated combined READY13.
The readonly helpers use `AvZNext::PublicGridCooldown` (1-based grid)
without modifying the game. `cresc::GridCD` is the larger visible native
ice/crater lifetime; `IceTrailCD(row,col)` and `DoomCD(row,col)` return
their observed components. All three have the AGrid overload.

- The native observed timer 0 is a known absence on that specific tile.
- Unknown, unrequested, out-of-board, hidden, or unsupported observations
  use `cresc::GridCooldownUnavailable == INT_MAX`, not 0 or a negative
  number. Thus ordinary `GridCD(...) == 0` replacement and finite
  `GridCD(...) <= delay` feasibility checks cannot mistake unavailable
  state for clearance. For arithmetic or unbounded delays, first use
  `GridCooldownKnown` (or directly use the optional NEXT API); do not
  add time to or subtract from the sentinel. This is an explicit
  migration convention rather than matching raw original invalid-coordinate
  or hidden-data semantics.
- Original `IceTrailCD(row)` reads the memory timer for the whole row,
  even when no observed tile is covered. Only a positive actual visible
  cell proves a row timer; no positive evidence (including all visible
  cells reporting zero) returns the sentinel. Conflicting positive
  observations also return unavailable.
- These are current visible evidence only, not predictions of future
  obstacle state. Normal card affordability, readiness, cursor/terrain,
  timing, and authoritative native terminal ACK still matter.

## Pinned source compatibility and testing

The external original FE reference is
[TemporalShards source commit 11217f6d](https://github.com/TemporalShards/PvZ-Intelligent-Cobless-script/tree/11217f6d6be5396e361edb6ac92584f47ee06297).
`extract.py` accepts only the exact pinned Git objects plus known
SHA256 file digests, and extracts only three individually reviewed
function bodies into a temporary TU: `Plantable`, `Judge::IsExistAsh`,
`UseCard`. It does not load third-party headers, build scripts, or an
original executable/project. The external source bytes are never
committed. The source excerpts use the real selected-card preflight,
legal card/shovel, and observed coroutine SDK; GridCD is no longer a
declaration-only stand-in.

```sh
python -B tests/machine-control/FEUseCard/check.py /path/to/pinned/FE
```

Actual C++20 strict syntax/link + runner tests pass, including READY1/
READY12 legacy/replay, clear/positive/unknown timer and row behavior,
plus seven synthetic READY13 fixtures that compile and execute the
reviewed unchanged UseCard body through the real strict frame protocol:
pot first / lily first / normal replacement first, then actual observed
legality permits the coroutine's card operation; unknown grid, blocked
grid, protected ash, and unavailable preflight produce no action.
Synthetic receipts are fixtures, not real game results.

The actual Pool smoke uses the preexisting disposable ordinary chooser
fixture and finite initial sun. `NativePool.cs` adds a test-only chooser
readiness signal to avoid sending the first command before game initialization.
Compile the driver with GameDir and put it next to the game assembly and the
user-authorized local Content (no resources are packaged):
```sh
dotnet build tests/machine-control/FEUseCard/NativePool.csproj -c Release -p:GameDir=/path/to/game
cp tests/machine-control/FEUseCard/bin/Release/net10.0/NativePool.dll /path/to/game/
python -B tests/machine-control/FEUseCard/live.py /path/to/pinned/FE /path/to/game /path/to/game/NativePool.dll
```

It checks observed native Pool preflight + known grid clearance,
original UseCard's ordinary lily prerequisite then Peashooter, followed
by original UseCard's normal occupant shovel and Sunflower replacement.
Each operation is checked by terminal ACK and plant layers. The test
does not inject production cards, skip cooldown, alter real timing,
access hidden state, or use user saves. This does not certify the full
FE script, hidden observations, raw memory ABI, or roof-native pot
behavior (the latter is covered only by synthetic wire test).

The unchanged original helper waits for the **observed** legal cell rather
than a guessed successful prerequisite. It does not itself inspect support
ACK or impose a timeout: if a support action is rejected, the coroutine can
wait for future actual legality; do not treat it as completed. Native ACKs
are independently required by the test harness. All helpers require an
observed runtime callback, like the underlying NEXT query.

## Verified results, Phase 6

- Linux software GL Release: 58 existing warnings, 0 errors; game DLL SHA256
  `3448126cfa15d11fcf94cc1697f43053bd747c08ddfd8611292c5d687d583cd0`.
  NativePool QA driver 0 warnings / 0 errors.
- Actual C++ test: pinned 3 bodies (Plantable, IsExistAsh, UseCard)
  strict syntax and link passed; READY1/12 unknown/timers/replay and
  7 synthetic READY13 scenarios passed.
- Initial native attempts did not execute any script operation: one fixture
  was launched outside the game's Content directory and failed title
  animation initialization; second generated a disposable player profile
  but the early chooser protocol request timed out. The final marker-based
  launch reached true native chooser, selected nine seeds through normal UI,
  and completed the controlled scenario once. No time scaling or extended
  protocol TTL was used.
- Final actual native Pool: 6 observed active frames; 5 requests / 5
  actual terminal ACKs including collector OFF. R3C5 Lily Pad requested at
  tick 50 and planted at 54; Peashooter requested at 54 and planted at 81;
  ordinary shovel requested at 81 and acknowledged at 85; Sunflower
  requested at 85 and planted at 90. Final visible layers Lily Pad +
  Sunflower with no Peashooter; sun 1325 (1500 - 25 - 100 - 50).
  Every action came from the exact pinned UseCard body through the regular
  SDK host and actual game. This is a native ordinary subset, not a full
  original FE playthrough, fog run, or natural roof game.
