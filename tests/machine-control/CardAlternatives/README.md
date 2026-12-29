# Phase 6 native first-legal card alternatives

Primary references:
- AvZ author Vector's original card tutorial (https://www.pvz1.com/avz/basic/card.html).
- Official AvZ 241030-era source, pin `b964abcc83fffcaa55334a3253abb6781b02772f`,
  `inc/avz_card.h` lines 124–136 and `src/avz_card.cpp` _BasicCard list
  implementation. This independently implemented adapter uses the documented
  first-legal priority, not any of the original memory/injection code.

AvZ1 supports named/slot `Card(...,vector<Grid>/initializer_list<Grid>)`.
The C++ exporter produces a single version2/3 `cardany seed row col ...`
ordinary operation. AvZ2 supports the original named/slot vector<AGrid>,
vector<APosition>, initializer-list, named multi-card/ACardName list forms
when the caller ignores the legacy output pointer. Multiple plants are queued
in declared order; each alternative list is one independent normal action.
No fabricated native APlant* is returned. The worker uses existing receipt IDs
and observed ticks; source that consumes the original synchronous pointer
return still requires migration. Fractional plant positions remain explicitly
unsupported (no rounding); fractional cob aim has its separate prior protocol.

Each cardany accepts 1–24 distinct one-based grid cells. C# performs a bounded
native public placement projection for **only** the selected base type on the
game thread, evaluates the ordered list, then invokes the same existing
normal Plant click path exactly once at the first actual legal observed cell.
No plant or packet is written by the decision itself, illegal prefix cells get
no click, and only actual native seed usage produces planted ACK. If all are
known illegal, `no-legal-alternative`. If a higher-priority candidate is
unknown/hidden, `alternative-unavailable` without trying private cells or
silently skipping them. Invalid actual scene rows reject before action; no
change to the single-target card operation, no special cooldown/seed cheats.
Older game servers must advertise `card.alternatives`, otherwise both hosts
fail before dispatch of any unsupported batch/plan. Old READY versions/line
format are unchanged. Ordinary game with controller off performs no new work.

Reproduction:

```sh
dotnet run --project tests/machine-control/CardAlternatives/CardAlternatives.csproj -c Release
python3 tests/machine-control/CardAlternatives/check.py
# Use a user-authorized isolated Release game resource directory (not a player save)
dotnet build tests/machine-control/FEUseCard/NativePool.csproj -c Release -p:GameDir=/absolute/game
cp tests/machine-control/FEUseCard/bin/Release/net10.0/NativePool.dll /absolute/game/CardAnyPoolQA.dll
python3 tests/machine-control/CardAlternatives/live.py /absolute/game /absolute/game/CardAnyPoolQA.dll /path/to/dotnet
```

The native test uses the existing explicitly synthetic two-cob, 1500-sun
disposable Pool fixture, ordinary real chooser and normal post-start game
rules; the trusted original-shape C++ script uses named and slot alternatives.
An explicitly expired observation may be retried from a new sample, not
mistaken for a rejected or successful placement. The test checks ordered
terrain/occupancy choice and no-legal refusal against real own plants and
finite sun. No fixture/saves/assets are distributed.
