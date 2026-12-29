# Ordinary FE local SDK helpers

Verified against original public AvZ 241030 declarations
(`inc/avz_global.h`, `inc/avz_logger.h`, `inc/avz_types.h`, `inc/avz_card.h`)
at commit b964abcc83fffcaa55334a3253abb6781b02772f.
Independent implementation, no game wire extension.

- Local `ARandom<>`, `aRandom.Choice` (container/iterator/list, single or
  repeated), `SetSeed`, and integer half-open range only. Bounded selection
  range/count; empty selection rejects. Stable default seed for NEXT replay;
  explicit seed changes only the local object. No access to game RNG or
  original PRNG stream guarantee across platforms/standard libraries.
- `ALogger<AConsole>`, `AGetInternalLogger/ASetInternalLogger`,
  `SetLevel`, `Info/Debug/Warning/Error` emit to local stderr, never game
  stdout protocol, files, or window. Supports simple sequential `{}` and
  escaped braces; primitives, strings, AGrid/APosition/ATime. Control
  characters are sanitized. Each output line ≤512 bytes including newline,
  shared process budget ≤1024 lines and ≤256 KiB; later logs suppressed.
  Width/specifiers and unsupported formatting are reported, not emulated.
  No file logger, GUI, Windows console colors or message box.
- `AOperation`, `APredication`, `AGrid -> APosition` value conversion.
  `AGetCardIndex` and read-only `AGetCardPtr` name aliases over observed
  current seeds (pointer lifetime only current frame, not native memory).
  The latter intentionally returns a const snapshot pointer, not original
  mutable ASeed*. Existing AIsZombieExist/AGrid order+hash/seed helpers
  retain prior behavior; fog enemy existence throws unavailable.

Tests:
- `python3 tests/machine-control/AvZ2LocalUtils/check.py` self-authored C++20
  worker: local random, logger format/level/escape/budget, fallback lifetime,
  stdout frame protocol unchanged, seed aliases/native-observed enemy query.
- `python3 tests/machine-control/AvZ2LocalUtils/original_syntax.py REFERENCE_DIR`
  requires the original user's FE public checkout at
  11217f6d6be5396e361edb6ac92584f47ee06297 with exact processor.h and
  main.cpp SHA256. It syntax-checks five actual unchanged functions
  (UseCherry, UseJalapeno, UseCopyNuclear, _Fodder, _GetNuclearGrid)
  and original logger+dispatch map using C++23 strict warnings. Missing
  collaborator names are declarations only; this generates no executable,
  distributes no original file, and does not establish complete function
  runtime semantics or hidden-state compatibility.
- `python3 tests/machine-control/AvZ2LocalUtils/live.py GAME_DIR POOLSMOKE_DLL DOTNET`
  isolated genuine night-fog game; local deterministic eligible cell choice,
  normal native Puff-shroom and actual receipt, no hidden enemy data.
