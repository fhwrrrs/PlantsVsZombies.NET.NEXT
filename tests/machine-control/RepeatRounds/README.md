# Ordinary native survival repeat, AvZ 221001 source subset

The original no-argument OpenMultipleEffective waits for the old main object
to disappear. Only its explicit MAIN_UI_OR_FIGHT_UI mode permits repeating on
a subsequent same-board fight. This self-authored native test uses the latter.
No external source, forced roster, original injected hotkey, modified spawn
table or ice activation-time write is executed.

The test generates a **fresh synthetic preformed ordinary Pool Normal board**
in its initial native chooser only: 63 plants (including normal lily pads,
wintermelons, twin sunflowers, tallnuts and one cob at R1C1), legitimate
unlocked/ten-slot prerequisite profile; native starting sun50. It is not a
W2000 fixture or an attempt to reproduce the classic12 formation. There are
no writes to any gameplay clock, wave, HP, sun, cooldown, roster, RNG or
formation after the first chooser has been formed. It stages the same
trusted C++ timeline in two consecutive native rounds, requiring actual
native chooser and ordinary card selection, with a single ordinary raw cob
fire at wave1+40. The first level ends naturally; the second is observed only
until its shot is created and another 400 native ticks pass. The test is not
a whole second-round victory claim. The profile and game resources are not
distributed.

Integrated native run (GL Linux software rendering, ordinary speed) PASS:
same boardSession=1; stage0 first wave tick1800, fired id1 tick1840, actual
Cobbig projectile tick2045. Native wave10 tick9169; actual same-Board
stage1 LevelIntro tick10807 with flags1; its wave1 tick11407, fired id2
tick11447, projectile tick11652; wave2 reached tick12008; test exit0 after
the observation window. The previous independently observed native run also
achieved both shots, but its final verifier erroneously required stopping
in wave1; the corrected verifier allows any wave >=1 during the explicitly
bounded observation window. The first loading-only attempt used an older
incompatible Content copy and produced no game result; the actual tests
used a separate verified legitimate user-supplied Content directory.

After this observed integrated run, an additional host-only lifecycle guard
suspends scripted automatic collection once native departure is observed,
including a default MAIN_UI wait across a non-authorized next same-board
round; the six bounded host tests and thirteen collector SDK tests verify
that guard. It is not asserted to have been separately measured in a third
complete game.

Reproduce with a user-supplied compatible Content directory:
```
python3 tests/machine-control/RepeatRounds/check.py
g++ -std=c++17 -Itools/avz-next/include tools/avz-next/entry.cpp tests/machine-control/RepeatRounds/native.cpp -o /tmp/repeat
/tmp/repeat >/tmp/repeat.plan
dotnet build tests/machine-control/RepeatRounds/RepeatRounds.csproj -c Release -p:GameDir=/path/to/Lawn
python3 tests/machine-control/RepeatRounds/live.py /path/to/Lawn /path/to/RepeatRounds.dll /path/to/dotnet /tmp/repeat.plan
```
The generated source-only fixture is restricted to fresh temporary directories.
