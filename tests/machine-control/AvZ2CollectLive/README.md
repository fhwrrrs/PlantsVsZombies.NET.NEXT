# AvZ2 native automatic collection: two short true Adventure 1-1 tests

The trusted, newly written C++20 script links the actual v2rt entry point and
runs via its real `host.run_live`. Each test creates a separate, empty profile
and uses the existing `AdventureClear` test driver only for normal native menu
entry. Neither the driver nor these scripts preset plants or pickups, alter RNG,
change clock or cooldown, or credit sun. The one Peashooter is planted by an
ordinary v2 runtime request and normal sun is collected by the game-owned
collector. No external original AvZ script or plugin is executed. This is short
controller acceptance, not a full Adventure win or a long-wave challenge.

With legitimate matching user-supplied Content beside a GL Release build:

```
dotnet build tests/machine-control/AdventureClear -c Release -p:GameDir=/absolute/game-output
python3 tests/machine-control/AvZ2CollectLive/check.py /absolute/game-output /absolute/AdventureClear.dll /path/to/dotnet --case both
```

The test sets defaults for software GL/SDL offscreen, null audio and bounded
thread count. It also supports `--case explicit` and `--case default` to run
separately. Configuration acknowledgments and actual pickup receipts are checked
separately to avoid claiming that enabling a switch collects anything.

## Results from two native Linux GL Release runs, 2026-12-26

Both exited 0 on isolated verified candidate `Lawn.dll` SHA256
`8ceb641c2a9fac39b74142f8e6fe380ffbb46545105128ba3cec255e6c455e50`;
AdventureClear driver SHA256
`cf7f9e5de179770e171df0ce3ef8897181a733e724cb771997c32f6570fc796c`.
C++ SDK header SHA256 `d47c91f99a505f1e2c2159264c4da51102a593257d219b3d1b5d60942ab6f431`;
Python host SHA256 `47ab37717facb686db5938c3f52b201d6ed7bbdd7db0f23e0e4f8531418e3beb`.
The subsequent final build caches a delegate and adds another disconnect gate;
these two live tests were not repeated with that different assembly hash.

- Explicit initial `Stop` (including `GoOn` while stopped does not revive): first
  native observed tick 1, 150 sun; no pickups at initial snapshot. One ordinary
  Peashooter cost 100. The first natural sun id1058 was still visible at ticks483
  and752, balance50, scans/attempted/collected all zero. After `Start`, real
  identity-verified collected receipts at ticks1012 (id1058) and1022 (id1059).
  `Pause` left scans9/attempted2/collected2 unchanged, despite sun id1060 being
  visible at1652 and1943. After `GoOn` it was collected at2008. Final visible
  balance125 at tick2111 (150-100+3×25). 281 observations; one actual planting
  and four explicit configuration requests, five acknowledged. Host finally
  disabled the collector. Log SHA256
  `4309e9a5aaf6d8dfa41b91fe36346a3089c1817bb1b32119bb1963fdae6e2602`.
- Default-enabled host (script never calls collector methods): native first
  observed tick11, initial empty pickup list; before enabling game was off.
  Tick225 shows 19 scans with no pickups and zero attempted/collected. The first
  normal sun id1061 collected at441; visible balance75 by tick512, final tick515.
  88 observations and one acknowledged ordinary planting action; enabling did
  not fabricate a script action receipt. Host finally disabled the collector.
  Log SHA256 `6c777c042e5b7a73c44fda4219ba9d5aaf3d29e83fdaa1219e723127bc98798f`.

These short natural scenes verify the default/explicit state controls, empty scan,
ordinary collection and later credit. They do not prove long-run performance,
all pickup types, original-project full compatibility or Windows/Android behavior.
