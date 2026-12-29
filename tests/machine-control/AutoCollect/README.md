# Opt-in v2 auto collector scheduler tests

Runs production AutoCollect, WaveControl and Protocol with minimal engine-field
stubs to verify scheduling and protocol invariants without a game binary,
resources or save data. These are policy/unit tests, not evidence of native
input execution. Real pickup transitions must additionally pass the isolated
GL live tests in the sibling integration suites.

```sh
dotnet run -c Release --project tests/machine-control/AutoCollect/AutoCollect.csproj
```

- Raw machine-control v2 and v1 default to disabled. A collector is lazily
  created only on explicit valid v2 configuration. The v1 protocol stays
  unchanged. Config can be armed before gameplay, only active ordinary
  gameplay is eligible, and disconnect drops the session.
- `autocollect config <0|1> <1..3000> <0..63>` returns
  `{ok:true,result:"configured",enabled,interval,mask}`. Exact scheduled
  `collectcfg <0|1> <interval> <mask>` is a v2 waveop/nowop/stage operation.
  Invalid input leaves prior config unchanged; mask 0 is valid and never scans.
- Bit sequence 1, 2, 4, 8, 16, 32 maps to the ordinary original pickup types
  Silver, Gold, Diamond, Sun, Smallsun, Largesun (original type numbers 1..6).
  Rewards, usable seed packets, plant gifts and nonordinary types are excluded.
- Idle eligibility includes normal cursor, no active mouse drag or same-widget-
  update input, active ordinary gameplay, no cheat flag, and no due script
  input on this board tick. Failed/missed due v2 dispatch and pending recover
  retries conservatively suppress auto pickup. Same-board repeated tick cannot
  scan twice; interval measures board ticks. A configured collector scans at
  most once per interval and attempts at most 8 identity candidates if
  occluded. At most one click that could have been dispatched per scan.
- `autocollect status` contains cumulative session `attempted`, `collected`,
  `scans`, `skippedBusy`, `byType` and the last successful receipt
  (`last`). The least recent attempted receipts are evicted after 32.
  Each receipt includes sequence, epoch, board tick, exact coin ID,
  numeric type, kind string, position and result.
- Actual collection uses the existing ordinary v1 collect dispatch with
  original hit identity validation. A new success means this precise pickup
  entered its own native `mIsBeingCollected` state, not an estimated currency
  increase or an arbitrary object disappearance. No direct Collect call,
  injected pickup, or score/clock edit exists.

737 assertions cover all supported/excluded type-mask combinations, disabled
and zero-mask behavior, active/input/cursor/drag/cheat gates, cadence and
repeated ticks, board reset, eligibility/finite coordinate bounds, occlusion
budget, single possible dispatch, bounded receipts, type counters, strict
queued config schema and failed recovery reservation input hook.
