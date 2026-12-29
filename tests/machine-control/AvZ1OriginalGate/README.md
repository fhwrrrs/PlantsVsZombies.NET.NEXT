# Exact original source export gate (offline audit)

Scope: the two sources supplied in a user-owned local archive. No sources, extracted
copies, executable exports, game assets or private paths are part of this test
directory. Do not use this runner for unrelated downloads or modified source.
The hashes identify the exact manually reviewed bytes, not an ownership claim.

|Source basename|Size|SHA-256|
|---|---:|---|
|classic12.cpp|873|d7ef2a7781b09519881c7bbe5ca19a77b2ea724ff674a1b5edf653c4f80ac57e|
|PD+ICE2+PSD=1.cpp|1569|31145ad5c6a11beee67821d94716c44e95158b8afc3f3494fe6ca202d8d5cfa4|

## Manual source review

Each source contains only the project-selected AvZ header, its namespace, and a
void entry function. Their statements register a deck, waves, time offsets, and
a finite set of card/cannon/ice operations. All loops iterate explicit, bounded
integer lists. Neither source includes any other header, accesses pointer
addresses, performs direct memory operations, invokes system/file/process/network
APIs, executes shell commands, or loads external plugins. The exact-byte check
rejects any change regardless of whether it looks innocuous.

The independently written SDK entry and header were also read in full and
pinned by SHA-256 in check.py. Their entry initializes the in-memory registration
plan; export with unsupported features emits a diagnostic rather than any
executable plan. No external program or target game is attached.

Expected gates (not current execution claims):

- Both originals invoke default MAIN_UI repetition and prescribed zombie roster.
  The bounded host can now preserve the former declarative intent, but the latter
  still requires prohibited forced roster mutation in ordinary mode.
- The second original additionally asks to modify plant activation time
  through ice3; this is deliberately unsupported.
- The runner requires exit 2, empty stdout, the exact unsupported names and
  recognized operation counts. It never writes or feeds an exported plan
  to a real game.

## Reproduce, Linux only

From repository root, use the actual private original archive already obtained
from its owner:

    python3 tests/machine-control/AvZ1OriginalGate/check.py /your/local/original.zip

Requires system g++, gcc, readelf and bubblewrap. It builds from exact reviewed
bytes in a temporary directory; verifies each resulting artifact contains no
dynamic interpreter or dependency; then runs a small self-written static probe
in the exact sandbox configuration. The bwrap command demands independent
user, IPC, PID, network, UTS and cgroup namespaces; disables nested user
namespaces; clears the environment; drops capabilities; creates an isolated
tmpfs root and remounts it read-only; binds only the current test binary
read-only as /entry; mounts no proc, dev, home, repository or external files.
The probe checks the empty environment, sole root entry, root read-only and
only a down loopback network interface. Output, CPU, memory and wall time are
bounded. A failed probe aborts before execution of either reviewed source.
Do not weaken namespace/network/mount flags to obtain a passing result.

## Current check status

The cloud execution environment denied bubblewrap's isolated loopback setup:
"Failed to create NETLINK_ROUTE socket: Operation not permitted".
This is an infrastructure isolation failure, not a compatibility result.
No original exporter ran through a weaker sandbox or directly on the host.
The two sources can still be independently compiled and statically linked;
an actual isolated export execution requires a host supporting the strict
probe. Keep compile evidence and execution evidence separate.

Current SDK pin includes the locally reviewed legacy (221001) collector declarations.
Only declarative item-collector operations and range/time-order checks were added;
actual ordinary item clicks occur in the opt-in game process. The external source
hashes, confined execution probe and fail-closed diagnostics are unchanged.
