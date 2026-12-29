# Narrow W2000 AvZ1 auto-pickup and cannon test

One real-game attempt per deliberate invocation; do not point this at a player save.
This test accepts only the recorded synthetic slow-roster 12-cannon checkpoint,
previously created and sealed by LatePool2000, and copies it into a fresh temporary
directory. The original source SHA is checked again on exit.

The small C++17 script here was independently authored for this test. The real
AvZ1 adapter exports a checked plan, and the real product Python host drives it.
It enables the default automatic item collector, explicitly stops it at
W20 -650, starts it at -450, and issues seven cannon actions at -150, -95 and
+278. Status probes are serial over the existing control connection, with no
second controller and no direct item or game data manipulation. It asserts
idle/unconfigured pickup is off, SDK-default pickup is on, attempt count stays
constant across the stopped interval, successful collection occurs, all seven
cannon operations report actual fire, and host exit disables the collector.

Run using a matching GL Release build and the LatePool driver built against it.
Use a driver with the read-only W20 +310 termination observer for an independent
wall boundary; the Python host stops as soon as the +278 orders finish, never
plays the remaining stage. Supply only your own matching Content.

```sh
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null \
LIBGL_ALWAYS_SOFTWARE=1 python -u tests/machine-control/CobLateTrace/check.py \
  /absolute/path/to/game /absolute/path/to/LatePool.dll /absolute/path/to/dotnet \
  /tmp/pvz-wave2000-set-b/slow-source/isolated
```

The game may create different natural drops in distinct runs, even with the
same checkpoint. Such a comparison is not a fixed-RNG performance experiment,
a victory claim or a re-run/replacement of earlier four complete stages.

For the bounded driver, copy LatePool2000/Program.cs and LatePool.csproj into
a fresh temporary directory and apply this directory's `short-driver.patch`
there (never in the shared or original QA tree). Build that temporary project
in Release against the same GameDir. The patch adds only an observer and Exit
after W20+310; it does not change live game state, clock or cannon decisions.

## Observed result

- Game Release assembly SHA256
  `8ceb641c2a9fac39b74142f8e6fe380ffbb46545105128ba3cec255e6c455e50`.
  Observer driver SHA256
  `19f0b552d76db68ef002be2c27b2d1862f1a78311b5d548ce5ee8258271a2e69`.
- Sealed slow-source board SHA256
  `f130f6540eb8801ac059bd5b4b62499ef890132ac5e5d7eccd138172f37de24b`
  unchanged; checkpoint tick626, 10 slots, seed4. W20 tick1531 with 50 alive.
- Default SDK config enabled collection with interval10/mask63. Native Sun
  id851 collected at tick629. Stop and start had actual configured receipts
  at ticks881/1081; 12 disabled observations held attempts=1, collected=1.
- Seven cannon receipts fired: ticks1381, 1436 twice, 1809 four times.
  First three native projectiles seen at 1586/1641. Pickup attempt ticks
  were disjoint from cannon receipt ticks. The driver stopped at tick1821
  (+290) after all receipts, not at victory or defeat.
- Final auto status: 100 scans, 2 busy skips, 6 attempts, 5 confirmed
  object transitions: 3 Sun (629,1182,1732), 2 Silver (1762,1812).
  Gold id913 at tick1812 was occluded, then distinct Silver id914 was
  successfully collected. No gold credit claimed. Host final disable verified.
- One preliminary run using an invalid -790 list lead failed closed at tick781
  (native committed warning only confirmed at -750) with one real Sun pickup
  and successful exit disable, no cannon/stop/start actions. The bounded
  corrected -700 run above passed; no full stage was repeated.

# Final full-target-segment comparison, default collector on

`full.cpp` is a deliberately minimal independent W20 plan exported by the
actual C++17 SDK; seven cannon commands and the necessary formation list,
without artificial delayed commands, Stop/Start, or invented gameplay.
The actual AvZ1 Python host retains its default collector via its read-only
`after_plan` lifecycle extension until the native game starts changing round,
loses, or reaches a bounded deadline. In this explicit diagnostic invocation,
known rejected receipts are recorded (never retried), not suppressed.
The earlier full-stage observations remain immutable.

Use a new temporary copy of the original LatePool driver source and project;
apply this directory's `full-driver.patch` (not short-driver.patch). Its only
additional observations are initial/final native sun and wallet count, alive
enemies at the actual game terminal, and the product's existing **read-only**
autocollect status at that precise tick. This does not alter game rules or
allow the user script to access hidden state. Build in Release against the
pinned final game. Then run:

```sh
SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null \
LIBGL_ALWAYS_SOFTWARE=1 python -u tests/machine-control/CobLateTrace/compare.py \
  /absolute/path/to/game /absolute/path/to/LatePool.dll /absolute/path/to/dotnet \
  /tmp/pvz-wave2000-set-b /tmp/pvz-wave2000-new-comparison --jobs 2
```

Four sealed save hashes are verified, only new isolated clones are played,
and each class gets one attempt. Each independent result is written in the
new directory; no assets, savedata or binaries are committed. Current default
observation allowance is 15,000 ticks, with a 210-second overall host bound,
to avoid assuming the old +5500 transition must hold. The first final-candidate
run was launched with the earlier +5500 allowance before that enhancement.
A deadline is never a victory, and the trial does not prove that W1-1999 were
played or that this formation could loop indefinitely. Wallet numbers are
native stored units, not the stylized dollar amount shown in UI.

## Four completed final-candidate target segments

| Class | Prior fired→final | Prior cobs→final | Peak alive | End live enemies | End tick | Auto confirmed (Sun/silver/gold) | Sun final / wallet final |
|---|---:|---:|---:|---:|---:|---:|---:|
| slow | 3→7 | 2→11 | 53 | 0 | 4192 | 43 (6/34/3) | 200 / 48 |
| variable | 3→7 | 2→8 | 63 | 1 | 7031 | 37 (11/25/1) | 325 / 30 |
| fast | 2→7 | 1→11 | 53 | 3 | 7031 | 25 (10/14/1) | 300 / 19 |
| top | 3→7 | 2→8 | 60 | 18 | 7031 | 21 (11/10/0) | 325 / 10 |

All 28 scheduled shots actually fired and produced native projectiles whose
lifecycles ended. Three segments advanced through the native +5500 limit;
slow transitioned earlier (+2661) with zero live enemies. Other segments still
had enemies, and **none** retained all twelve cobs. No claim of a winning
infinite strategy. Native collector remained enabled through its exact terminal
read-only status, with no same-tick cannon/pickup overlap. Post-terminal process
exit ends the game/control session, rather than leaving an active clicker.
One sealed synthetic checkpoint per class. No same-RNG guarantee, no inference
that the collector itself caused the firing improvements: the ordinary desktop
selected-cob hit-test fix and the collector were both present in this build.

Full anonymous evidence including all cannon and pickup receipts, stage,
resource amounts, roster seed, source hashes and trace hashes is in
`observed-full.json`. No private user content is included. The observer does
not have a per-cannon destruction or damage-attacker event log. Aggregate
remaining-cannon counts do not establish what killed an individual cannon.
