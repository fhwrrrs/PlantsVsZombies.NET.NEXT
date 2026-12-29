# AvZ2 241030 ordinary seed-slot cooldown observation

This is an independent value/snapshot adapter, not the original AvZ structure
layout or an emulated memory pointer. The source reference for the FE CardCD
function is TemporalShards/PvZ-Intelligent-Cobless-script pinned
[11217f6d, avz_more.h lines 165–177](https://github.com/TemporalShards/PvZ-Intelligent-Cobless-script/blob/11217f6d6be5396e361edb6ac92584f47ee06297/avz_more.h#L165-L177).
The original public card getters were verified against AvZ2 release 2.8.2
(241030) [b964abcc83fffcaa55334a3253abb6781b02772f, avz_pvz_struct.h](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_pvz_struct.h).
[avz_memory.cpp](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_memory.cpp)
also distinguishes the full-action readiness helper from the raw active field.
The existing user-authorized C++ 1.0.0.1051 decompilation reference
`Lawn/SeedPacket.h` confirms the native members mActive, mRefreshCounter and
mRefreshTime. NEXT has these same actual named members and the native
SeedPacket.Update activates only after mRefreshCounter > mRefreshTime.

Consequently `ASeed::IsUsable()` is the observed raw active bit;
`InitialCd()` and `Cd()` are the actual initial and elapsed values. A card may
be active but not currently affordable or legal to pick up: `AIsSeedUsable`
and `ASeed::CanPickUp()` retain existing ordinary action-readiness semantics.
CardCD can return zero for an active card, or compute the exact native
initial-minus-elapsed-plus-one arithmetic, independently of predicted future
resources or eligibility. The preexisting `RemainingCooldown()` keeps the
older wire's nonnegative initial-minus-elapsed value; rounding that to an
original deadline would be wrong. A native deactivated but non-refreshing
card can have raw zero fields; these remain an observation, not a promise that
the card becomes active one tick later.

- `AGetMainObject()->SeedArray()` yields an owned, read-only, bounded snapshot
  of up to 10 slots. Zero-based indexing returns values with bounds checks;
  `SeedArray()->Count()` is supported without raw pointer layout. Sparse old
  recordings cannot invent a complete slot count. An empty slot is distinct
  from an observed card whose raw cooldown fields are unavailable.
- `ASeed::Type()` gives raw original packet type (48 for imitater),
  `ImitatorType()` the copied plant type (-1 for ordinary cards), and
  `CardType()` the existing combined AvZ2 enumerator. The old S record
  encoding is unchanged. AGetSeedIndex uses actual raw/copy identity and
  rejects invalid negative IDs rather than matching an absent slot.
- Full fixed seed bank only, demand-only on the existing visible-frame path.
  Hidden occupied cards mark the frame incomplete, no hidden fields exposed;
  conveyor, empty, absent, inconsistent and overflowing counters are
  explicitly unavailable. No MRef, memory writes, or altered cooldowns.
- The additional optional game capability is `frame.seed-cd`. Per-seed JSON
  adds nullable active, initialCd, elapsedCd; all three must be present and
  valid or all null. Legacy fields are unchanged. Native host requests
  `PVZ_AVZ2_SEED_CD=1` and runner reports READY 3. Existing READY 1 (S records)
  and READY 2 (optional place items) remain supported. In READY 3 the optional
  tail after ITEMS is:

      SEEDCD 4
      CD 1 1 750 0
      CD 2 0 5000 5000
      CD 3 -1 -1 -1
      CD 4 -1 -1 -1

  The line format is `CD slot active initial elapsed` (wire slot one-based).
  The three -1 fields mean unknown. The count equals the S-record count; each
  slot must appear exactly once. Unnegotiated, legacy, missing and unsupported
  cooldown data throws on raw getters, instead of fabricating state. Legacy
  action-readiness and remaining-cooldown access stay available. The offline
  recorder/replay parser validates the same section; old recordings still work.
  No direct game memory or code is executed during replay.

## Independent checks

```sh
dotnet run -c Release --project tests/machine-control/SeedCooldown/SeedCooldown.csproj
python -B tests/machine-control/SeedCooldown/check.py
```

- 15 C# projection/cache/policy assertions use state-only doubles and the actual
  VisibleFrame source, including exact cooling completion boundary, unaffordable
  active packet, imitater, null/invalid slots, paused/hidden/conveyor handling.
- C++20 actual runner + Python host tests legacy versions 1/2, negotiated version
  3, original active/elapsed values, zero-based lookup/bounds, copied/absent
  cards, explicit unknown fields, strict malformed/partial/duplicate field
  rejection and legacy/new offline frame validation.
- The complete original FE CardCD was fetched from the pinned GitHub source
  (blob `163fe275ccc368a8ae0bbc9025d58f1ec936fd45`), extracted exactly and
  syntax-checked separately through compiler stdin using C++23,
  `-Wall -Wextra -Werror -fsyntax-only`. It passed. No external function
  implementation is included in this repository; test arithmetic is an
  independent boundary test.

These checks do not claim a full FE script can compile or that its complete
strategy runs. Unit fixtures are not actual live/native timing evidence.
