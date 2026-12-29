# AvZ2 241030 selected-card ordinary planting preflight

The pinned original public declaration is AvZ2 2.8.2 (241030)
[b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_asm.h](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_asm.h)
(blob 0e72d1ca99ab2b8c88325fa1dcb82066cd168433). Its method returns int and
takes the card's base type, zero-based row and zero-based column.

The original values 0..13 match NEXT's current PlantingReason values in
order. The adapter maps by enum name explicitly, so later enum ordering
changes cannot silently reinterpret reasons. It also adds one **NEXT-only**
sentinel `AAsm::UNAVAILABLE=-1`, never equal to `NIL`. An invalid real grid
coordinate returns NOT_HERE; absent/unsupported seed, unrequested, stale or
hidden observation returns UNAVAILABLE, not a guessed rejection or NIL.

`Board.CanPlantAt(col,row,type)` and its called ordinary checks read the
challenge restriction, soil, occupancy, grid items, ice, and actual upgrade
requirements. No seed/currency writes, calls to plant/collect, RNG or time
changes are introduced. It does not promise affordability, cooldown, cursor
availability, input occlusion, or a future position; native action
acknowledgement remains authoritative.

Only the actual current selected visible fixed seed bank is eligible,
including a cooling or unaffordable selected card (the native terrain
predicate is independent of these two facts). An imitater maps to its
actual base type. At most ten distinct types and 54 cells are evaluated,
once per requested frame; no scan when just the ordinary frame is requested,
and no scan without an explicit controller. Native occupancy scanning is
declined entirely above 512 plants + grid items. Unsupported modes, hidden
occupied cards, nonrendered live plant occupancy and uncertain transient
obstacles decline the table rather than revealing their exact locations.

The reusable OrdinaryGridVisibility helper uses DrawFog's actual nonzero
alpha tile left edge and the real scaled grid cell right edge. Cells
overlapping or to the right of the first possible fog tile are conservatively
unknown; no attempt to reconstruct the hidden region, even if a tile might
be partly transparent. A two-cell cob query also requires its adjacent
real cell to be unobscured. Storm/invisible scenes provide no query.
Queries do not report raw fog tiles, hidden enemies, or hidden plant IDs.

## Explicit wire opt-in

- Game v2 capability: `frame.plant-reject`. Use
  `frame-reject [priorEpoch priorTick]` rather than `frame`. The result is
  captured at exactly the same game-thread observation tick as the other
  data. Switching capture profile returns a full/reset frame; ordinary
  frames retain `plantReject: null`.
- JSON optional field `plantReject` =
  `{available:true, rows:[{type:0,cells:"..."}]}`. Each cells string has
  rows*9 chars, row-major order, codes 0–9/A–D corresponding to 0–13,
  question mark meaning unknown. Unavailable table has no rows.
- Existing S/P/Z/R and optional ITEMS/SEEDCD/ZDETAIL records unchanged.
  On explicit native READY9 negotiation the host adds, after ZDETAIL:
  `REJECT n` and n lines `PR <baseType> <cells>`. Counts, duplicate types,
  selected-card membership, lengths and alphabet are validated by host,
  runner and offline replay. Legacy recordings remain supported.
- Host CLI: add `--plant-reject`; Python
  `run_live(...,plant_reject=True)`. Direct C++ application calls
  `AAsm::GetPlantRejectType(APEASHOOTER, row-1, col-1)`. No raw memory
  layout, setter, MRef, injector or action bypass.

## Tests

```sh
dotnet run -c Release --project tests/machine-control/PlantReject/PlantReject.csproj
python -B tests/machine-control/PlantReject/check.py
```

29 policy assertions use doubles only for observation gating and native-code
mapping/bounds; the actual production C# mapping and visibility helpers are
compiled against the real game for GL/Vulkan. VisibleFrame tests now have
39 assertions including five new opt-in caching checks. C++ actual runner
tests cover READY1/READY9, exact values/unknowns and invalid wire/replay.

Pinned FE source
[11217f6d](https://github.com/TemporalShards/PvZ-Intelligent-Cobless-script/tree/11217f6d6be5396e361edb6ac92584f47ee06297)
was fetched only for reference. The byte-preserving extraction of
`cresc::Plantable`, `Judge::IsExistAsh` and both `Judge::CanPlant`
overloads passed C++23 `-Wall -Wextra -Werror -fsyntax-only` with this
SDK, no fabricated dependencies. The complete extracted `UseCard` passed
syntax-only **with an explicit declaration-only of the still missing
`cresc::GridCD(int,int)`**; it is not established link/runtime support
and the raw MVal-based GridCD implementation is not copied or emulated.
No external code is retained in the repository.

## Native integration

`live.cpp` is a new independent C++ test, not copied from FE. `live.py`
starts the existing isolated PoolSmoke fixture, normal chooser, initial
synthetic cobs and finite 1500 sun, user-provided GL Content. It opts into
the real READY9 runtime and attempts ordinary operations. A rejected
expired observation is never treated as a successful operation or game
rejection; the driver waits for collector-off acknowledgement then can
retry only an explicitly expired operation from a new observed frame
(maximum eight such retries).

```sh
python -B tests/machine-control/PlantReject/live.py /absolute/path/to/game \
  /absolute/path/to/PoolSmoke.dll --dotnet /path/to/dotnet
```

Unit tests do not constitute a complete FE script, natural high-wave
success, or real Android device test.

Initial native GL run reached the real pool and C++ READY9 callback at tick55:
R3C5 Peashooter prediction = 11 (NOT_ON_WATER). The subsequent first
action was explicitly rejected as expired-observation by the existing
asynchronous host TTL (no game action). A second cloud run timed out in
startup before the chooser. These are not successful action/ACK
comparisons. A `--raw` fallback is provided for the same real game fixture
and native ordinary action queue, using its supported TTL256 for cloud
latency, without altering game time. The narrower result is separately
reported once verified.

Independent local GL Release SHA256
`0d05b47c1557b98f12f94cfcc35bee43cd0e4e318c8142e278c673d54246b73e`
(58 warnings, 0 errors) and Vulkan Release SHA256
`2829287562980c53a0ea110bb2a215a7961bcbd072d7762c3d99f4de32b4f18d`
(56 warnings, 0 errors); no assets included in source/commit.

Subsequent real ordinary raw-v2 pool log (no expired requests in first
four actions): Peashooter row3 col5 prediction 11 at tick35, native
illegal-cell:NotOnWater at55; Lily row1 col5 prediction3 at66,
illegal-cell:OnlyInPool at69; Lily row3 col5 prediction0 at70,
actual planted at72; Peashooter same cell prediction0 at73, actual
planted at78. The fifth occupied-cell preflight was1, but the selected
Wallnut's unrelated initial cooldown caused native seed-not-ready at83.
It is not counted as an occupancy action match. The test now uses the
unused normal Sunflower for that comparison instead.
