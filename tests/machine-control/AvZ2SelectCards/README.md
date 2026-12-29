# Explicit native AvZ2 seed-chooser intent (241030 source subset)

Original historical public [avz_card.h](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_card.h#L84-L89)
declares vector and initializer-list forms with default interval 17. Its
[implementation](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_card.cpp#L183-L218)
can random-fill incomplete decks or skip into combat at interval 0; these
are deliberately **not** ordinary NEXT behavior. Both source overloads
compile here, but only one complete, ordered, explicit deck in AScript
registration is supported. A positive interval 1–3000 requests a minimum
host pacing in centiseconds, not an exact historical in-process timer.
Deck animation settling and native readiness always take priority.

Host option `--preview-roster --select-cards` is required; READY8 adds the
bounded startup DECK intent, not a battle-frame command. The public
preview ticket is bound on every chooser operation to the same Board,
round, mode, and level. Existing ordinary deck logic validates exact
order, available/locked seeds, and settled state. Native Play is atomically
guarded against a changed order, then the first active snapshot verifies
actual packet types before any fight callback. No modal is overridden.
Default / READY1–7 sessions continue unchanged.

Run:
- `python3 tests/machine-control/AvZ2SelectCards/check.py`
- `dotnet run --project tests/machine-control/DeckRoster/DeckRoster.csproj -c Release`

The native QA fixture opens a newly created synthetic ten-slot profile in
ordinary fog survival endless; it does not seed combat entities or set
RNG, waves, speed, timer, cooldown, sun, or deck. The self-authored C++
uses the public preview six-type FE classification inputs and selects a
safe ten-card QA deck with a class-dependent imitation. It is not an
original FE script run. Native acknowledgements and an actual placed
Puff-shroom establish this path, not complete-level success.

Native build and run:
`dotnet build tests/machine-control/AvZ2SelectCards/SelectCardsLive.csproj -c Release -p:GameDir=/path/to/Lawn`
`python3 tests/machine-control/AvZ2SelectCards/live.py GAME_DIR DRIVER_DLL DOTNET`

Final integrated READY8 native verification: the actual preview was
`1?1010000??00?00000?0000????????0`; typed classification yielded class2.
The declared and first active native deck were both
`8,9,14,16,27,10,25,30,3,62` (last is native imitator Ice Shroom).
Native chooser started, then ticket1 bound epoch2; initial game tick1,
sun50, no plants, 10 slots. Ordinary Puff-shroom R1C4 was planted with
ack tick14; C++ observed prior active=1, initial=0, elapsed=0, then actual
active=0, initial=750, elapsed=11, original elapsed formula remaining=740.
The independent host verified an actual plant in the nominal cell on the
native snapshot. Two frames, one request, one receipt; the bounded QA
harness exited successfully. No claim of full FE or a complete battle.
