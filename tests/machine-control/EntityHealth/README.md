# Phase 6: opt-in visible entity health

This is independent source-only AvZ NEXT compatibility work, based on local
Phase 5 `cfec4185c41e345493a334da2c3cfb1d70d93374`, not a gameplay change.

## Scope and original provenance

Original AvZ 241030, revision
`b964abcc83fffcaa55334a3253abb6781b02772f`, defines
`APlant::HpMax()` in `inc/avz_pvz_struct.h` as maximum plant health,
`AZombie::OneHp()` as current first-kind accessory health and `TwoHp()` as
second-kind accessory health. Its actual tutorial scripts
`h2o__pe_3c8p.cpp` (lines 221–240, full-health cob predicate line 489)
and `jing_dian_2.cpp` (lines 231–270, football helmet threat filter)
depend on these signatures. The pinned archive is consulted read-only; no
third-party source files, library, game's binary or resources are distributed.

NEXT source initializes plant max health alongside current plant health and
stores current helm and shield health separately. Native damage decrements
those pools independently. The SDK supplies **value-only copies**
`APlant::HpMax()` -> actual `mPlantMaxHealth`,
`AZombie::OneHp()` -> actual `mHelmHealth`, and `TwoHp()` ->
actual `mShieldHealth`. They do not provide original writable raw memory
references. The existing `Hp()` is current body/plant HP.
Use NEXT's `HasHpMax()`, `HasOneHp()` and `HasTwoHp()` before calling
the getters when data may not be available. Getters throw on unknown values;
never fabricate nominal health from species stats. When the native type
has no helm/shield and the native HP field actually equals zero, report zero;
a stale nonzero field on a removed part is unknown. An invalid
negative/out-of-range auxiliary or inconsistent max/current plant field is
unknown. Positive current part HP must be within its actual native max.

The original game's raw damage pool may remain populated after a detached
accessory; this port deliberately does **not** expose that stale hidden
value as if it were active gear. Fog/storm/invisible zombie exclusion
continues unchanged; offscreen, tunnel, submergence, dying and otherwise
excluded zombie rows are absent. The max-plant-HP extension also requires
the anchor cell to be in the conservative clear-column projection (so
unobserved fog cells may be unavailable even for the player's own
plants). There is no prediction or future information.

## Request and wire

`host.py --entity-health` explicitly opts in; default old host operation
does not evaluate HP projection or clear-column checks. JSON command
`frame-hp` (combined: `frame-grid-hp`, `frame-reject-hp`,
`frame-public-hp`) marks `entityHealth=true`, and optional
`maxHp`, `oneHp`, `twoHp` fields are numbers or null. Without request,
these fields remain null and marker false. Same-tick switches invalidate
sample caches; HP-only damage produces delta updates. Unavailable values
do not turn into zero. Old JSON consumers remain compatible with additive
fields and old native wire remains unchanged.

After legacy P/Z rows and any other existing extension tail, the opt-in
worker receives `ENTITYHP nplant nzombie`, `PH id maxHp` for every
visible plant, `ZH id oneHp twoHp` for every visible zombie, in exactly
the visible id order. Unknown is encoded as -1; strict counts, ID order,
range constraints and hidden-enemy checks apply. READY16=health alone;
READY17=health + other requested extensions; READY18=health+preview;
READY19=health+preview+chooser. Previous READY1–15 unchanged. The same
bounded wire recordings are validated and exactly replayable. No writable
state, native address/index ABI, `MRef`/`MVal`, private hidden/future
values, active time or RNG control is supplied.

## Tests

```sh
dotnet run --project tests/machine-control/EntityHealth/EntityHealth.csproj -c Release
python3 -B tests/machine-control/EntityHealth/check.py
python3 -B tests/machine-control/EntityHealth/original.py /path/to/241030-pinned-reference.zip
```

Original compatibility check extracts byte-exact audited arithmetic
statements and lambda, and compiles the complete original football
classification helper with a typed declaration of its input collection.
It does not assert original full script compatibility: h2o's full function
uses forbidden MRef and raw AAsm fire; jing_dian_2's helper expects persistent
native object pointers, which NEXT does not promise. No original project
is linked/executed. The small reviewed data-only excerpts are additionally
usable in the independent trusted live QA harness below.

Native smoke (authorized resources beside isolated GL build):

```sh
dotnet build tests/machine-control/EntityHealth/NativeHealth.csproj -c Release \
  -p:GameDir=/absolute/isolated/game
cp tests/machine-control/EntityHealth/bin/Release/net10.0/NativeHealth.dll /absolute/isolated/game/
python3 -B tests/machine-control/EntityHealth/live.py /absolute/isolated/game \
  /absolute/isolated/game/NativeHealth.dll /path/to/dotnet /path/to/241030-pinned-reference.zip
```

Only the **new disposable initial fixture** (native seed chooser, two seeded
cobs, finite 1500 sun and engine-generated high-stage roster allowing both
accessory types) is synthetic. The ordinary combat after preparing it is
not altered: the game generates the actual wave and the independent script
uses legal planting, real native ACK, and the exact reviewed original
health aggregation/full-health cob predicate. No user save is touched.
QA-only native observer logs actual health for same-tick comparison, never
passes private state to the script, and is not part of the game build. This
harness is not a full endless or original script victory demonstration.

Verified at local code checkpoint: PCGL Release 0 errors, isolated native
test DLL 0 errors, 16 projection policy assertions, C++ READY16–19
strict malformed/legacy/combined/replay tests, Phase5Combined and five
ZombieDetail regression tests. Original exact extraction C++20 syntax
checks passed: h2o aggregation 919 bytes SHA256
`dca04f67210b047096f2685d945332f42329918c22281829327362ec2d28f5c7`;
h2o full-health cob predicate 75 bytes SHA256
`7fb16bbde8908bf238b3f3abcf5fef0713b9cc3c27cb3ee535c6dc4207775e59`;
jing_dian_2 classification helper 1027 bytes SHA256
`4dd0149484483f3cbbca269e5baa78ca0b1e55f2e66b89ad099dab3cbb2c1b50`.
Native smoke passed in a single isolated resource-backed PCGL run after
the actual chooser readiness marker. Initial native roster seed 1; synthetic
W19 precondition then normal W20 spawning, no inserts or later edits.
The real C++ script completed after 287 observed frames with 2 requests and
2 receipts. It allowed a retry only for expired observation, then confirmed
the one successful ordinary Sunflower plant. The exact h2o full-health cob
predicate and HP arithmetic executed successfully. Independently observed
same-tick native samples: plant current/max HP 859 (including 285 the new
Sunflower), positive helm HP 538, positive shield HP 1, confirmed no armor
45. These are frame/entity comparisons, not a count of different zombies.
Examples: tick 88 Sunflower current/max 300/300; tick 1159 visible conehead
body 270, helm 370, shield 0; tick 1807 visible newspaper zombie body 270,
helm 0, shield 150. This verifies live native fields and legal SDK use;
it does not prove damage trajectories for every zombie type, fog visibility
in a real fog match, win/loss, complete endless run or full original script.
See `native-evidence.json` for the precise candidate/trace hashes.
