# Resource-backed cannon endurance (exploratory; not a passing release gate)

This test compiles its own C++17 source and uses the ordinary AvZ1 staged host
against PoolSmoke. It does **not** execute the uploaded classic12 source or
pretend the two-cannon QA formation is twelve cannons. Initial conditions are
the existing disposable fixture's 1500 sun, two newly planted cannon plants at
R1C3/R5C3 and ordinary seed selection. After this fixture setup the native game
alone updates spawning, time, cannon maturity/cooldown, projectiles, damage and
game state. The optional feedback defender submits separate ordinary nowop
planting requests from observed available cards/empty cells; its rejections
are logged as rejections, never counted as successful C++ timeline orders.

Run with the resource-backed GL output and matching PoolSmoke driver:

    DOTNET_PROCESSOR_COUNT=2 LP_NUM_THREADS=2 SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1 MESA_SHADER_CACHE_DISABLE=true python3 tests/machine-control/CobEndurance/check.py /path/to/game-output /path/to/PoolSmoke.dll /path/to/dotnet

The acceptance goal is >=3 natural waves, six real fired receipts, six native
projectile creation/removal IDs and two natural reloads for each actual cannon.
Exact first fire timing is checked against wave anchors; recovery may wait for
real readiness and must not execute early. PoolSmoke observes actual cannon
state transitions with ticks and target/creation/removal IDs; it does not
instrument each projectile creation/removal with its exact tick. Native render
frames and game ticks are not assumed identical.

2026-12-26 exploratory run evidence (in the isolated cloud working environment):
* Concurrent recover pair rejected explicitly as cob-reservation-unsupported,
  at second-wave lead tick 2306. Before rejection: natural first-wave 1800,
  two real fires at 1705, two created/removed projectiles with X733, target rows2/5.
* Serial recovery with planned optional defensive plants reached three natural
  waves 1800/2401/3676 and remained active at tick4219, sun1100. Earlier same
  first-wave dual fire and two real completed projectiles; six ordinary planting
  receipts. An additional defensive planting was rejected "occluded" at tick4210;
  strict host stopped. This is real three-wave progress, not six-fire completion.
* A following run rejected a different optional planting at tick1810. An
  infrastructure-retry timed out before the chooser. Neither is a successful run.
* Re-run with independent feedback defense (fixed previously tested GL snapshot
  SHA256 283b001096cb4e36c169199ed839a2d983b2986ed3b562533da86c205db13208)
  observed five legal ordinary defensive plantings and native per-cannon
  maturity tick626. One first salvo cannon source was ordinary-hit-test
  occluded at tick1705. The host stopped without claiming a fire/impact.
  Exact complete six-fire endurance acceptance remains **unmet**.

Separate CobSmoke runs already establish actual native ready/fire/projectile
flight/reload and a subsequent waiting recovery completing after stock reload;
those separate runs must not be merged into a claim of this same-match pass.
The exploratory longer test is retained to reproduce normal input constraints,
not to justify changing RNG, forced spawn rates, collision rules or cooldowns.
