# Native street-preview roster — scoped ordinary adapter

Historical public 241030 AvZ `AGetZombieTypeList()` is a mutable bool pointer
to the internal allowed-type table (official
[declaration](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_memory.h#L163)
and [implementation](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_memory.cpp#L267)).
NEXT's ordinary mode cannot expose that private table or the generated wave
list. It reads only the existing game-owned street preview objects during
the native Pool/Fog Survival Endless chooser. No preview generation, game
state write, random call, future timing/count, or combat enemy read is made.

The API's 33 type-indexed states are known-present `1`, known-absent `0`
from a complete standard preview, or unknown `?`. The real cutscene
omits flag/Yeti/bobsled and has a synthetic ducky marker, so those are always
unknown. Absence for dynamically summoned companions or special types is
unknown rather than false. Invalid, partial, invisible, wrong-scene, or
over-limit input fails closed. A cached ticket is valid only in the same
Board/level/mode/survival stage at the first active wave-zero binding.

The six FE selection predicates 4/7/12/16/23/32 are known from this
standard preview. This is useful for the ordinary UI strategy but may
select a different category than the original internal allowed-type table,
which includes permitted but not actually previewed types. It cannot
satisfy hidden enemy state, exact refresh or mutable pointer semantics.

Run:
- `dotnet run --project tests/machine-control/DeckRoster/DeckRoster.csproj -c Release`
- `python3 tests/machine-control/DeckRoster/check.py`

Actual native short QA (local authorized matching Content, preexisting
PoolSmoke native fog fixture with isolated test profile, no hidden roster
or game-state alteration after selecting the mode):
`python3 tests/machine-control/DeckRoster/live.py GAME_DIR POOLSMOKE_DLL DOTNET`

The real test manually feeds the native legal nine-card deck through the
existing chooser protocol, starts the same board, and verifies an actual
ordinary C++ placement acknowledgement. It doesn't claim an unchanged FE
script run, exact hidden roster or an entire game.
