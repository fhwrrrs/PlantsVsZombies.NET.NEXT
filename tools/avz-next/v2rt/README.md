# NEXT · AvZ2 observed-frame C++20 adapter

This is a separate external-process adapter. Keep its include directory separate from
the AvZ1 plan compiler. It neither injects a DLL nor maps the original game's memory.
It deliberately does not define __AVZ_VERSION__ or claim original-game ABI compatibility.

Public source/interface references (not copied implementation):
* AvZ 2.8.2 release b964abcc83fffcaa55334a3253abb6781b02772f, 2024-10-30 / 241030.
* Current public header comparison aa6be5262e8d5641f6b3320a577a9bd4e13ffa94,
  2026-12-20 / 261220.
* User's FE smart cobless source 11217f6d6be5396e361edb6ac92584f47ee06297.
  Its original memory extensions, GetZombieAbscissas prediction plugin, save/load rollback,
  hotkeys and game-time acceleration are not this adapter's capabilities.

Compile a trusted source with the adapter's own entry point:

    g++ -std=c++20 -Itools/avz-next/v2rt/include tools/avz-next/v2rt/entry.cpp your_script.cpp -o script

Only execute scripts you trust as native local programs. The adapter's ordinary
game input protocol is not a C++ sandbox. Use the NEXT realtime host for the executable.

## Actual implemented behavior and limits

- AScript is called once to register connections and coroutine factories before READY.
  State/action access before an active observed frame throws; registrations do not
  invoke their predicates/callbacks during registration.
- AConnect(predicate, callback) evaluates on each new observed active tick, in stable
  registration order, invoking a true condition repeatedly until stopped. ATime
  connections fire once only when that exact wave-relative time is observed; a
  crossed/unavailable past time is reported by the NEXT missed-time counter,
  never replayed as a pretend on-time action. Only default ONLY_FIGHT/default
  priority are implemented. Connection handles can stop/pause/resume.
- ACoroutine is a real C++20 coroutine. ACoLaunch registration does not run its body
  before the first frame; launches within an actual callback may run to their first
  suspension in that frame. co_await predicate, int delay, ANowDelayTime and ATime
  are supported. Relative delay resumes at the first sample at/after the deadline;
  exact ATime does not run late. Closures stay alive through coroutine completion.
- ANowWave/ANowTime use observed spawn anchors and the engine's confirmed next-wave
  lead; no prediction of hidden enemy health or fictitious early starts.
  Unknown relative time returns INT_MIN; ANowWave() reports spawned-wave count, so
  before the first wave it may be zero. ANowWave(true) can refer to a confirmed
  upcoming wave. Repeated same-tick FRAME only updates ack/state, never reruns
  callbacks. Changed epoch/regressed tick is rejected.
- AGetMainObject exposes read-only Sun(), GameClock() (observed tick), Scene(),
  Rows() and EnemiesHidden(). The entity APIs only refer to the current observation,
  not memory addresses: AGetPlantIndex/Ptr/Indices/Ptrs (1-based call coordinates),
  AAliveFilter<APlant/AZombie>, AGetSeedIndex/Ptr, AIsSeedUsable. Plant and zombie
  Row()/Col() getters are zero-based. AGetPlantIndex is an index within that frame's
  visible plants, not the original game's DataArray slot, and must not be persisted.
  Zombie Type(), Row(), Abscissa(), Hp() are only visible data; when enemies are
  hidden, querying zombie presence/filter throws rather than implying absence.
  Phase 5 adds explicit observed-state options; no fabricated animation internals or raw offsets. SeedArray is an owned bounded value snapshot; negotiated seed active/Cd/InitialCd fields are observed from real visible fixed-deck cards, and unavailable fields fail explicitly (see the SeedCooldown test README).
  Borrowed views/ack pointers must not be retained across frames.
- ACard(named type or 1-based numeric slot,row,integer col) and AShovel(row,col or
  expected plant type) emit bounded ordinary input requests. The legacy AvZ2 ACard
  return type is a newly planted APlant*. This external implementation returns
  void, because an asynchronous request cannot truthfully return a newly created
  native object at dispatch. Use AvZNext::LastRequestId(), Ack(id) and Pending()
  to inspect real terminal receipt. No insertion-time success, no private write.
  Plant name IDs match AvZ2 (imitator starts 49); frame/OP wire conversion is
  explicit because the older NEXT wire starts imitator at 48.
- AvZNext::Hidden(), RemainingCooldown(), MissedTimes(), RequestStop() are NEXT
  extensions. DONE is only emitted after RequestStop and all actual pending
  acknowledgements. An OP batch is not committed unless its END marker arrives.
  At most 16 requests per observed frame, 256 outstanding, 256 connections,
  128 coroutines. Unsupported or malformed operations terminate visibly.
- The observation at game tick N and execution of a queued command are different
  times; actual action timing is in the terminal receipt's observedTick. This is
  **not** the original AvZ's in-process, exact-per-game-tick high-precision model.

See tests/machine-control/AvZ2Sdk/test_runtime.py for synthetic wire tests of
coroutine/predicate/time/ack/hidden/malformed-frame behavior. These are unit tests;
only actual resource-backed game runs establish practical gameplay results.

## Phase 5: optional observed state and grid extensions

All four options are explicit and may be combined. No new observation scans run
without the desktop controller. Existing legacy READY1–8 stay unchanged.

* `--plant-reject` exposes `AAsm::GetPlantRejectType(baseType,zeroBasedRow,zeroBasedCol)`
  using actual current native rules for selected cards in unobscured cells. The
  NEXT-only UNAVAILABLE (-1) is explicitly not NIL. Actual ordinary input ACKs
  remain authoritative.
* `--grid-cooldown` offers `AvZNext::PublicGridCooldown(AGrid)`, or one-based row
  and column, an optional value containing actual ice and crater timers. Unknown
  or obscured cells have no value; Remaining() is the larger timer.
* `--zombie-state` offers actual visible Ordinate, the original mapped State,
  IsHammering, and StateCountdown only when a visible jack is popping.
  AnimationPtr() returns a frame-scoped value proxy for visible attack animation;
  unknown or stale values fail explicitly.
* `--zombie-geometry` offers read-only original local rectangle fields
  AttackAbscissa, AttackWidth, BulletAbscissa and HurtWidth, and actual NEXT
  effective world-space horizontal intervals. It never fills gameplay caches or
  exposes arbitrary memory access.

Individual extensions negotiate READY9, READY10, READY11 or READY12; combinations
use READY13, READY14 (native roster), or READY15 (native roster plus deck intent).
Tail ordering: ITEMS, SEEDCD, ZDETAIL, ZSTATE, ZGEOM, REJECT, GRIDCD, END. Only
requested extensions are sent, and non-roster extended sessions support offline
record/replay. All hidden enemies remain unavailable. No raw MRef/MVal, original
private predicted movement extension or unrestricted SDK ABI is emulated.

## Phase 6: additional public source-level compatibility

Ordered card candidate overloads use one actual game-thread card.alternatives
action. A known illegal prefix is skipped; an unknown/obscured higher-priority
cell fails closed. Only the first confirmed legal cell receives ordinary native
input. Each multi-card operation keeps separate actual asynchronous receipts;
no native APlant* is manufactured. Integer plant positions only.

`#include <avz_fe_grid.h>` explicitly supplies safe visible FE grid-cooldown
migration functions, with unknown distinguished from zero. Original private
memory-layout accessors are not included. Timed bool-returning AConnect
sessions and scoped coroutine tick runners use actual observed frames; see
AVZ2-EVENTS.md. `--entity-health` negotiates actual observed plant maximum HP
and zombie accessory HP through the bounded ENTITYHP tail (READY16–19).
Older observations remain valid but cannot claim missing fields.

## Phase 7: observed fight hooks and native timed card requests

Opt in with `--fight-hooks`: ordered AStateHook and namespace registration
macros for BeforeScript/AfterScript, EnterFight/ExitFight and BeforeTick/
AfterTick. First entry is bound to a real active frame/roundstate identity,
not promised to be the first engine tick. Exit is a confirmed native completion,
loss, survival transition or departed board; no fabricated exit on pause,
disconnect, RequestStop or error. Pending terminal acknowledgements are drained,
all old state and runners are cleared before exit callbacks; cleanup may read
receipts, not stale state. A single fight per invocation. Hooks cannot be
created after script initialization. Lifecycle recordings are not supported.

`--active-script --fight-hooks` starts AScript only after the verified active
frame and supports the original `AWaitForFight()` spelling in that explicit
mode. No chooser/preview startup in that mode; default startup rejects
AWaitForFight instead of claiming a fake wait. The active startup order is
BeforeScript, AScript, AfterScript, EnterFight; callbacks still use samples.

`AvZNext::ScheduleCard(ATime(wave, offset), type, row, col)` is an explicit
NEXT extension, returning an actual request ID and using the existing engine
waveop scheduler. Future positive times use the real anchor; negative times
require confirmed countdown; native receipts distinguish successful ordinary
input from illegal placement, insufficient sun, stale/missed time, etc.
Arbitrary AConnect callbacks are still sampled; this is not a one-tick
synchronous C++ engine or unrestricted version ABI.

Additions also include visible selected seed iteration, standard zombie aliases,
stable local preference ordering and a bounded owned seed value supporting
the common SeedArray()+index arrow spelling. No raw pointer or original memory
access is provided.

### Bounded native reload

Opt in with `--fight-hooks --max-rounds N` (1–20) and an overall
`--timeout`. A registration-time `ASetReloadMode(AReloadMode::MAIN_UI_OR_FIGHT_UI)`
allows a new trusted C++ worker only on a verified natural next survival
chooser or a new board's chooser. `MAIN_UI` ignores same-board repicks;
`NONE` stops after one script instance. A pause/focus/epoch change is not a
new fight, and loss stops supervision. No auto restart, no wave/state/RNG
writes, no original DLL static-state persistence; each worker is a new
process. The user chooses cards normally (or explicitly opts into a
supported native chooser). Non-NONE without the host negotiation is rejected;
not supported with active-script startup or offline recording.

For the separately approved legacy close-key migration, declare
`ASetReloadCancelKey('C')` after selecting a non-NONE reload mode and invoke the
host with `--reload-cancel-key C --board-keys --exact-sync --fight-hooks --max-rounds N`.
The registered key must come from the currently held, focused native fight board.
Cancellation is consumed before new same-frame script work, waits for prior
native ACKs, resets the reload supervisor to NONE, and leaves ordinary game input
available. Keys in menus, other apps, paused dialogs, and globally are not captured;
this is not complete original OpenMultipleEffective menu-key behavior.

### Visible plant coordinates, arrays and shovel layers

`AMainObject::Wave()` reports the current observed native wave. The owned
`PlantArray()` snapshot uses the same frame-local indices as
`AGetPlantIndex/Indices`; no raw native array ABI, invalid indices throw.
`--plant-position` opts into real visible game-coordinate (x,y), separately
negotiated, and implies `--plant-geometry`. Unknown coordinates are not
guessed; use `ObservedPosition()` or the throwing `Abscissa/Ordinate`.
The original bool `AShovel(row,col,pumpkin)` now maps to genuine ordinary
shovel targeting. True selects only a native hit-tested pumpkin ring in
the requested cell; false is an ordinary center click. No direct plant
deletion or target switching after the validated click. Old native game
builds may reject a ring target and should be upgraded.

### Native grid mapping and retained seed views

Opt in to `--grid-centers` for current native logical cell centers, with
the original pair-return/out-reference `AGridToCoordinate` overloads.
Fractional columns within 1–9 interpolate measured horizontal centers
and use the nearest column's native vertical center. Unknown or
out-of-range coordinates fail closed. NEXT's board offsets are not the
retail process's hardcoded pixel coordinates.

The original source idiom `ASeed* s = AGetMainObject()->SeedArray()+index`
can retain a stable SDK-owned read-only per-slot view. Every getter
resolves the same public card identity in the current active callback,
including cooldown changes. Replaced/absent slots, stale offset
conversion, outside-callback reads and assignment to a borrowed object
fail closed. This is not raw process-memory ownership or an ABI clone;
ordinary value copies remain owned snapshots and fresh workers have new
views.

### Optional real script HUD

`--script-hud` explicitly enables ordinary in-fight Graphics drawing for
`AArgb`, `APainter::SetTextColor/SetRectColor`, and
`Draw(AText/ARect,duration)`. It is disabled in normal play. Bounded
16 per frame, 128 live entries, 80 UTF-8 bytes per text, 1–3000 ticks;
stale or invalid observations are refused. Shapes expire or disappear on
fight change, disconnect or disable. Text uses the game font when supported;
missing characters may use a fixed system CJK font, with in-memory TTC face
extraction and no script-directed file path or downloaded/distributed font.
Unsupported glyph/font draws fail closed. No arbitrary font path, custom
font size or cursor drawing, no recorded HUD replay.

`AvZNext::CurrentVisibleGiantHammerRate(id)` is an optional current public
hammer animation rate of an actually visible regular/red-eye giant.
Unknown, non-hammering, absent, stale or obscured observations are not
guessed. It is an explicit migration path, not the original memory read
or a prediction of damage/remaining windup.

### AvZ 2 public DSL timeline and shorthand (phase 21)

Independent `<dsl/main.h>` / `<dsl/shorthand.h>` provide bounded timeline values,
At/OnWave/Do/CoDo, composition and phase cycling, centisecond and wave
literals, observed `now`, ordinary Card/Shovel, nominal P/PP/D/DD cannon
scheduling and card/zombie shorthand. Flat empty-target timing was observed
at 376 native ticks. Collision may occur earlier. A/J/W schedule ordinary
card placement with nominal advance only; their effect timing is not yet
independently verified. N/I and forced plant activation are not exposed.
Trig() requires explicit PVZ_NEXT_VERIFY_DSL_TRIG and asserts observed
adjacent wave anchors without assuming or forcing them. Trig(true) always
rejects. Natural roster declarations remain discrepancy reports, never spawn
overrides. Ordered ten-card selection was exercised through the native fog
chooser with an actual legal placement on tick 1. Original source syntax
checks are not external binary execution or full compatibility.

Phase 22 adds the explicit ordinary-game migration of I/N, candidate N,
and stored-ice I(AIceFiller&). Define PVZ_NEXT_NATIVE_MUSHROOM_TIMING
and request --plant-reject --exact-sync. Default execution rejects the
forced-activation semantic mismatch; no plant timer is written.
Daytime plants, confirms ordinary action, then applies identity-bound coffee
on the next observed native tick. Nighttime uses the ordinary selected plant.
Imitator is attempted only if currently available, otherwise normal card
is checked at its later nominal offset; daytime imitation must have actually
morphed by its nominal coffee deadline or it rejects. Hidden/illegal candidate,
unaffordable/not-ready packet, rejected input and destroyed filler owner
remain errors. The original complete two DSL tutorials now compile, but
compilation is not execution or equality with forced original timing.

Phase 23: `--seed-cost` independently delivers currently displayed native
selected/visible packet prices without cannon controls, cooldown or repair
extensions. The native projection is reused, but only cost rows cross the
C++ profile. AGetSeedSunVal(type) and AGetSeedSunVal(const ASeed*) reject
unknown, not selected, stale-slot and missing profiles instead of inventing
prices; use owned seed values or existing stable fixed-slot borrowed views.
AMainObject::ZombieArray() provides an owned current visible observation.
VisibleCount is only disclosed entities (offscreen entities remain excluded even when Complete is true); Count rejects hidden/incomplete
frames, FindById absence does not imply an unseen entity is absent. Index
and addition return owned snapshots (arrow convenience), not original
physical array slots or memory pointers.

Phase 24: explicit PVZ_NEXT_VERIFY_DSL_TRIG also ports AAssumeWavelength
(vector or two arguments) as an observed native adjacent-anchor assertion.
It neither assumes a future anchor nor changes native wavelength; mismatch
ends the script with actual/expected evidence. Default calls reject.
ZombieTotal counts only the current available public projection, without
offscreen/hidden enemies; hidden total rejects. IsExist/IsDead/IsDisappeared
describe actual captured visible-live rows, only in the same active observed frame, never a past snapshot's present existence. Unobserved/stale records reject. Price pointer
lookups only dereference current/runtime-owned fixed-slot views; owned
ASeed values use the reference overload and revalidate the current slot.

Every explicit --exact-sync lease now uses cooperative held-tick scheduling
at a default 1x ceiling (10ms minimum per native tick). The old blocking
synchronization and cap4 fallback have been retired; the old
PVZ_EXACT_COOPERATIVE_1X / PVZ_EXACT_1X_PRESENT variables no longer switch modes.
The paired game and host negotiate cooperative-v2 before arming.
The release command is sync advance <epoch> <tick> <paceMilli>; 1000 is 1x.
Old four-word advance requests fail with sync-explicit-pace-required,
so mixed old/new game-host pairs fail rather than silently mis-pace. A new
host rejects an old game before starting its worker or arming. Never run
an old host with a new game: an already-authorized same-tick action can
complete before its first obsolete release fails; failure is not rollback.
Ordinary uncontrolled gameplay and nonexact polling are unchanged.

Phase 25: ASetGameSpeed(speed) is an explicit host-requested migration with
--script-pace --exact-sync, accepting 0.05–10.0 as a wall-clock ceiling.
The native monotonic cooperative scheduler enforces the requested ceiling;
each advance is still exactly one actual native logical tick. Never
modify native speed, clock, RNG or physics, and never promise a measured
speed/FPS equal to the requested ceiling. The function rejects without
explicit script pace permission. The private authorized 1x recording
profile remains fixed at 1x; pacing is not an additional simulation or
private capability.

Phase 26: ASetPlantActiveTime(type,delay) / AIce3(delay) explicitly migrate
to actual ordinary plant-effect verification with --plant-effects --exact-sync.
No timer write or correction is made. An unambiguous same-frame named/slot
ordinary ash card or identity-bound coffee is required. The observed request
ack and real visible plant identity are checked; missing/ambiguous/failed or
late records reject. Deviations greater than two native ticks reject; smaller
deviations are logged exactly, not corrected. Actual in-engine event time
can precede its next observed frame (stored coffee tick 1401, effect 1699,
next observation 1700). Native observer is explicitly scoped to a held
control lease, bounded, visible-only; no hidden effects or enemy data.

Phase 27 calibrates the ordinary DSL to actual in-engine DoSpecial event
time, not the next observation: normal I/N daytime -299 (coffee next
tick), nighttime -99; imitator -618 day (coffee +320), -419 night;
stored ice I() coffee -298; A/J -99. W remains a conditional attack
nominal -182. Only ordinary action scheduling moves, never native timers.
For zero-deviation ASetPlantActiveTime verification explicitly compile
PVZ_NEXT_EFFECT_EXACT_ONLY; even a one-tick difference rejects, while the
phase 26 default reports and permits at most two ticks without correction.

Phase 28: explicit --cob-impacts --exact-sync traces actual ordinary
visible native cannon blast events, independently from cannon action
authorization. No collision target, hidden enemy, damage result or future
information is disclosed. Actual empty-target engine blast is fire +375
for both flat and roof; next observed disappearance is +376. P/PP flat
offset is -375 and nominal roof horizon remains 387, with ordinary fire
delay compensation +12. Older +11 compensation targeted the following
observation rather than the actual event. Native projectile motion,
collision and damage are unchanged; genuine earlier collision remains
possible and is not forced or hidden.

Optional human deck-warning wait: `--deck-warning-wait 30` with `--preview-roster --select-cards`, range 0–300 seconds; default 0 (the pre-existing explicit natural-roster port continues to wait, now with the same bounded strict checks). The host never acknowledges dialogs. A definitively refused pick can be retried once only after normal user UI handling returns the same ticket and unchanged settled deck prefix. A Play warning is never replayed: wait for the user to start the original board, verify the ticket, and confirm the exact active deck before sending any script action. Decline, timeout, changed prefix or stale ticket fails closed.

Current-frame entity filters: deduction from `std::function<bool(APlant*)>` (and a typed function pointer) works. Predicate ranges own their selections through RAII; default filters index the captured frame with no allocation; nested iteration or Size/Empty on the same filter no longer invalidates an outer iterator. Input iterators support standard range traversal/search, reject stale-frame use, and only borrow current public entities. `AMainObject::ZombieCount()` aliases the complete current visible ZombieTotal (fog remains unavailable); `AMainObject::ZombieTypeList()[id]` aliases native street-preview tri-state indexing (unknown throws). This is not the original private future spawn table; `ZombieList()` is deliberately not supplied.

Explicit visible cannon state: `--cob-state --cobs --exact-sync` enables the same-frame read-only native `APlant::State()` for mapped ordinary cannon phases 35 (arming), 36 (loading), 37 (ready) and 38 (firing). Both occupied cells must be publicly visible; fog-obscured cannons, other plants, and unknown states throw. No private memory offsets, state countdown prediction, or writable state. State 37 does not override ordinary clickable readiness (e.g. airborne). Profile is off by default, with no ordinary game behavior change; offline recording of this extension is unsupported.

`ALogger<AFile>("logger.txt")` requires an explicit `--file-log-root <existing approved directory>`. The host creates a unique private subdirectory per worker and reports it; an inherited log path is not accepted by default. Only simple ASCII .txt/.log names (not device names), exclusive creation (no overwrite or final-component symlink), RAII close, up to eight files and a shared 1024-line/256 KiB budget. The existing #/{} formatting and log levels, plus bounded standard `std::put_time`, are supported; console logging is unchanged. This is a constraint on the SDK logger, not a security sandbox for arbitrary C++ binaries. Untrusted external reference scripts are not executed. Windows wide-path code has not yet had a Windows runtime test.

`--cob-countdown` additionally negotiates the current visible native arming (35) countdown via read-only `APlant::StateCountdown()`, bounded 0–3000 and requiring `--cob-state --cobs --exact-sync`. Nonarming, other plants, fog/unknown and unnegotiated instances throw. This is not future wave timing, animation prediction, or a writable timer. Existing `--cob-state` wire is unchanged.

Phase34: `AShovelPosition` and batch `AShovel({{row,col},{row,col,true},...})` prevalidate all coordinates then issue ordinary shovel commands; actual ACKs are authoritative, never direct object removal. Owned lvalue SeedArray supports the read-only `&array[index]` spelling, while temporary arrays still return values; refresh observations on subsequent frames. `--survival-round --fight-hooks --exact-sync` exposes the current actual public survival round, unavailable outside survival. `ASkipTick(predicate[,callback])` and `ASkipTick(wave,time)` require explicit `--script-pace --exact-sync`: raise only the host pace ceiling to 10x, restore prior pacing when the predicate stops or target is actually observed, reject missed targets and overlapping sessions. No native ticks skipped or engine time changes. See COMPATIBILITY.zh-CN.md for original compile/link and independent native regression boundaries.

### Explicit background-owned ordinary desktop sessions

Use `--exact-sync --background` with the public host, which starts the game
with `-machine-control=stdio-v2-background`. The same launching parent and its
redirected stdio pipes negotiate `background-owned-v1` with
`background state` and `background claim` before native actions. This is not
system-wide input injection; the game does not raise/focus windows or read
another application's input. Native legality, cooperative-v2 pacing, epoch and
receipt semantics remain in effect; visible, unfocused windows continue rendering committed frames. Minimized or hidden windows skip drawing; controlling them does not require focus.
Returning focus isn't itself takeover: actual local game interaction, pause,
disconnect, close and timeout still invalidate ownership; after takeover, the
same session cannot reclaim it. This mode is distinct from private replay and
ordinary stdio-v2. OS activation at launch remains platform-controlled; a
minimized/hidden window can advance only while the platform continues calling
Update, not while its process is suspended. Stop using Ctrl+C or close the game.


### 单张种植返回值：原生回执与只读植物

原版 [AvZ 2.8.2 的 ACard 接口](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_card.h) 返回刚种下的游戏对象。NEXT 是外部进程，不能返回这个地址。转换器显式使用 `--adapt-observations` 时，可把 **三参数、单格** 的 `auto* p = ACard(ASUNFLOWER, 2, 3);`（含 `const auto*` 及整数卡槽）映射为 `AvZNext::ConfirmedPlant(...)`。运行 host 时同时启用 `--confirmed-card --exact-sync`；普通异步调用不变。

- 只观察同一逻辑帧内正常种植动作之后唯一新增、且整格可见的植物；提供 `Id/Type/Row/Col/Hp/IsSleeping`，行列读取为零基。不是可写指针，旧场上实体、同格底座及其他层不作为结果。
- `nullptr` 表示**无法返回新对象**：动作可能被拒绝，也可能动作成功但效果瞬时消耗、对象不可见或身份不唯一。通过 `AvZNext::Ack(AvZNext::LastRequestId())->result` 区分，**不要见空就重试**。连接、协议或持帧失效是错误，不报告成功。
- 返回值只在当前帧使用；后续帧读取会报错。已有的本帧快照不被倒改。每个 worker 最多保留 4096 个已出借视图，到达上限时在下一次调用**发出动作前**报错。未覆盖原版候选格列表、批量、写字段及跨帧活指针。
- 原生回归：`python tests/machine-control/AvZ2ConfirmedCard/live.py GAME_DIR MaintenanceSmoke.dll DOTNET plant`。同一入口省略最后的 `plant` 验证原有布尔映射。
