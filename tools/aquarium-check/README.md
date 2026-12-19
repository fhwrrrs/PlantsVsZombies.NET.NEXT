# Zombiquarium regression checks

The NEXT save ID is **122** (zero-based challenge record 121). In English PC 1.0.0.1051 it is **23**. The menu places it eighth; the other 19 modes keep their IDs. No content, executable, player or board save is included.

### Run against a Linux Release publish

Use .NET 10; set `PUB` to the absolute directory produced by `tools/linux-pcgl/build.sh` (the folder containing Lawn.dll).

```sh
TMP=$(mktemp -d)
dotnet build tools/aquarium-check/AquariumCheck.csproj -c Release -p:GamePublish="$PUB" -o "$TMP"
dotnet exec --runtimeconfig "$PUB/Lawn.runtimeconfig.json" --depsfile "$PUB/Lawn.deps.json" "$TMP/AquariumCheck.dll"
```

The check creates a temporary profile using the game's serializer, then removes that fixture. It tests 20 unique menu identities, the isolated Aquarium record, prices 100/1000, no duplicate trophies for repeat wins, and idempotent migration of old 19-card progress without losing accessible cards. It does **not** run a game or establish a victory.

### Manual gameplay result (integrated candidate 8222784)

- Linux x86-64 PCGL Release, offscreen SDL/OpenGL with a matching private GL Content directory. Render capture and normal mouse events were supplied by a separate QA host; it did not set gameplay fields, skip, accelerate time or inject sun. The production entry point was separately launch-checked. The Windows runtime and physical device were not run in this test.
- A separate QA profile simulated finished Adventure and the five prerequisite minigame wins so the eighth tile was available. Its Aquarium record was **0**, eight tiles were unlocked, and there was no in-progress board. This does not assert that the preceding Adventure and five games were played in this run.
- Started normally from More Ways to Play, scrolled to Zombiquarium, and entered with 50 sun and two snorkels. Fed brains, collected dropped sun and bought additional swimmers. At the 1000-sun goal, clicking the trophy card produced a reward and returned to the menu. Elapsed time from level entry until returning: 4:04. The normal profile reader reported record **0→1** and unlock count **8→9**; the ninth tile (Beghouled Twist) and six of 38 trophies were still visible after a full process restart.
- During the winning game, the production automatic-snapshot writer logged ticks ~1, 2 and 3 minutes into the level. In a **different** copy, with only the first snapshot and no normal board file, choosing **Latest auto snapshot → Continue** restored the in-progress Aquarium at 205 sun (not a new 50-sun level). The winning session never used that recovery copy; ending the game retired its active snapshot.
- The in-game loss dialog and ordinary Try Again path were separately observed on a no-feeding run. Pre-fix play exposed an invalid Zen-overlay resource group and the mobile lawn-edge threshold incorrectly killing a tank session; neither was treated as a win.
- Static reference: English PC 1.0.0.1051 with SHA-256 `f9669af338964787a3785a7895791297d599295b8bb669b0db49443f736a1322` (not executed). Mode 23/table position is visible at VA 0x6A2DB0; original update dispatch at 0x4248F2 calls 0x4280A0, packet purchases at 0x427DD0, tank clicks/three-brain limit at 0x428010, and snorkel left-edge threshold −130 at 0x52B2D9–0x52B2F1. This is not a claim of pixel-perfect rendering, all-platform binary/save equivalence, or a completed 50-level Adventure.
