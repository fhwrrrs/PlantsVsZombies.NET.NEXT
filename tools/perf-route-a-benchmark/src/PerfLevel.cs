// Dedicated Linux QA executable overlay. Not a game mode or production SDK.
using System;
using System.IO;
using System.Diagnostics;
using System.Globalization;
using System.Text;
using Microsoft.Xna.Framework.Graphics;
using Sexy;
using Sexy.TodLib;

namespace Lawn
{
    internal static class PerfLevel
    {
        const int DefaultSeed = 105127;
        const int Period = 160;
        static readonly CultureInfo Invariant = CultureInfo.InvariantCulture;
        static int ticks, warm, measure, seed, shots, placed, syntheticZombies, syntheticEffects, hits, saveCount;
        static int maxZ, maxShot, maxFx, maxParticles, maxDrawItems, minZ = int.MaxValue;
        static int hostUpdates, draws, wide, high, warmHits, warmShots, runThread, drawBatchCalls;
        static long zero, priorDraw, lastHost, allocBase, wallMeasure, finish, drawBatchTicks, hash = 2166136261L;
        static readonly int[] gcBase = new int[3];
        static string scenario, probe, root;
        static bool configured, opened, begun, done, picture, naturalSave, codec, measured;
        internal static bool Active => root != null;
        static Board board;
        static readonly ZombieType[] Crowd = { ZombieType.Normal, ZombieType.TrafficCone, ZombieType.Pail };
        static readonly SeedType[] Chosen = { SeedType.Peashooter, SeedType.Sunflower, SeedType.Wallnut,
            SeedType.Snowpea, SeedType.Repeater, SeedType.Cherrybomb };
        enum Event : byte { Update, DrawCPU, FrameGap, Input, Effects, Plants, Zombies, Projectiles, RenderCollect, RenderSort, RowSort, RenderDraw,
            Serialize, SerializeAllocation, CopyBytes, SaveWrite, SaveFlush, SaveRename, SaveTotal,
            DrawLockWait, PrimitiveSubmitCpuSum, PresentCPU }
        struct Row { public long Start, Span, Value; public int Tick, Host, Frame; public Event Kind; }
        static Row[] rows;
        static int used, dropped;

        static int ReadInt(string name, int fallback, int lo, int hi)
        {
            string s = Environment.GetEnvironmentVariable(name);
            if (s == null) return fallback;
            if (!int.TryParse(s, NumberStyles.None, Invariant, out int i) || i < lo || i > hi)
                throw new ArgumentException(name + " out of range.");
            return i;
        }

        // Executed before the real Game.Initialize creates or opens profile storage.
        internal static void Configure(string resolvedStorage)
        {
            if (configured) return;
            configured = true;
            string testRoot = Environment.GetEnvironmentVariable("PVZ_QA_ROOT");
            if (string.IsNullOrEmpty(testRoot))
                throw new InvalidOperationException("This QA build must be launched by run.sh.");
            root = Path.GetFullPath(testRoot);
            string required = Path.Combine(root, "store");
            if (Path.TrimEndingDirectorySeparator(Path.GetFullPath(resolvedStorage)) != required ||
                File.ReadAllText(Path.Combine(root, ".pvz-perf-workstation")).Trim() != PerfLauncher.Marker ||
                !Directory.Exists(required) || Directory.GetFileSystemEntries(required).Length != 0)
                throw new InvalidOperationException("QA requires its own fresh run/game and empty run/store paths.");
            string cur = required;
            while (cur != null) {
                if ((File.GetAttributes(cur) & FileAttributes.ReparsePoint) != 0)
                    throw new InvalidOperationException("The writable QA profile path must not traverse symlinks.");
                cur = Directory.GetParent(cur)?.FullName;
            }
            scenario = Environment.GetEnvironmentVariable("PVZ_QA_SCENARIO");
            if (scenario is not ("control" or "crowd" or "collision" or "particles" or "save"))
                throw new ArgumentException("Unknown QA scenario.");
            probe = Environment.GetEnvironmentVariable("PVZ_QA_PROBE");
            if (probe is not ("light" or "deep" or "off")) throw new ArgumentException("Unknown probe level.");
            warm = ReadInt("PVZ_QA_WARM", 600, 120, 6000);
            measure = ReadInt("PVZ_QA_TICKS", 3000, 300, 18000);
            seed = ReadInt("PVZ_QA_SEED", DefaultSeed, 1, int.MaxValue);
            picture = Environment.GetEnvironmentVariable("PVZ_QA_PICTURE") == "1";
            naturalSave = Environment.GetEnvironmentVariable("PVZ_QA_NATURAL_SAVE") == "1";
            rows = new Row[probe == "deep" ? 700000 : probe == "light" ? 180000 : 4096];
            zero = Stopwatch.GetTimestamp();
            runThread = Environment.CurrentManagedThreadId;
            codec = Environment.GetEnvironmentVariable("PVZ_QA_CODEC") == "1";
            Console.WriteLine($"QA SETUP scenario={scenario} seed={seed} warm_ticks={warm} sample_ticks={measure} probe={probe}");
        }

        internal static void BeforeHost(LawnApp app)
        {
            if (done || app == null) return;
            if (!opened && app.mLoaded && app.mTitleScreen != null)
            {
                if (app.mPlayerInfo != null || app.mProfileMgr.GetAnyProfile() != null)
                    throw new InvalidOperationException("QA will not run with pre-existing profiles.");
                var synthetic = app.mProfileMgr.AddProfile("PerfFixture");
                synthetic.SetLevel(6);
                synthetic.mHasFinishedTutorial = true;
                app.mPlayerInfo = synthetic;
                app.mProfileMgr.Save();
                RandomNumbers.Seed(seed);
                app.mAppRandSeed = seed;
                app.LoadingCompleted();
                app.KillGameSelector();
                app.PreNewGame(GameMode.Adventure, false, false);
                if (app.mGameScene != GameScenes.LevelIntro || app.mBoard == null)
                    throw new InvalidOperationException("Could not initialize the real Adventure board.");
                board = app.mBoard;
                board.mCutScene.PreloadResources();
                board.mCutScene.PlaceLawnItems();
                for (int i = 0; i < board.mSeedBank.mNumPackets; i++)
                    board.mSeedBank.mSeedPackets[i].SetPacketType(Chosen[i % Chosen.Length], SeedType.None);
                board.mSeedBank.Move(0, 0);
                board.mMenuButton.mBtnNoDraw = false;
                app.StartPlaying();
                board.mBoardRandSeed = seed;
                RandomNumbers.Seed(seed);
                board.mZombieCountDown = board.mZombieCountDownStart = 60000;
                board.mSunCountDown = 60000;
                board.mSunMoney = 500;
                SetupPlants();
                Populate();
                opened = true;
                Console.WriteLine($"QA BOARD READY {board.mBackground}, plants={placed}, fixture slot only");
                return;
            }
            if (!opened) return;
            if (!ReferenceEquals(app.mBoard, board) || app.mGameScene != GameScenes.Playing ||
                board.mPaused || app.mBoardResult != BoardResult.None)
                throw new InvalidOperationException("Scenario no longer has the same live, unpaused board.");
            // Execute fixture operations at a tick boundary, before normal host processing.
            // Do not charge fixture synthesis to the production Update stage.
            if (ticks % Period == 0) Populate();
            if (scenario == "collision" && ticks % 23 == 0) Launch();
            if (scenario == "particles" && ticks % 28 == 0) Emit(app);
            if (ticks == warm)
            {
                if (codec) RunCodecComparison();
                begun = true;
                wallMeasure = Stopwatch.GetTimestamp();
                allocBase = GC.GetAllocatedBytesForCurrentThread();
                warmHits = hits;
                warmShots = shots;
                for (int i = 0; i < 3; i++) gcBase[i] = GC.CollectionCount(i);
                Console.WriteLine($"QA MEASURE tick={ticks}");
            }
            measured = begun && ticks - warm < measure;
            if (scenario == "save" && measured && !naturalSave && (ticks - warm) % 160 == 55)
            {
                long t = Stamp(true);
                if (!GlobalMembersSaveGame.TryWriteBoard(board, app.CurrentBoardSaveStore(), BoardSaveSource.Automatic, out string error))
                    throw new IOException("QA fixture save failed: " + error);
                Stop("SaveTotal", t, true);
                saveCount++;
            }
            lastHost = board.mMainCounter;
            if (measured) hostUpdates++;
        }

        internal static bool AfterHost()
        {
            if (!opened || done) return done;
            int diff = board.mMainCounter - (int)lastHost;
            if (diff != 1) throw new InvalidOperationException($"Expected one board step at host edge; actual {diff}.");
            ticks++;
            if (begun && (ticks - warm) % 80 == 0) Observe();
            if (ticks == warm + measure)
            {
                finish = Stopwatch.GetTimestamp();
                measured = false;
                done = true;
                if (picture && wide == 0) throw new InvalidOperationException("Requested proof frame was never captured.");
                Dump();
            }
            return done;
        }

        static void SetupPlants()
        {
            bool dense = scenario is "crowd" or "collision" or "save";
            for (int row = 0; row < 5; row++)
            {
                board.NewPlant(0, row, SeedType.Sunflower, SeedType.None); placed++;
                board.NewPlant(1, row, SeedType.Peashooter, SeedType.None); placed++;
                board.NewPlant(4, row, SeedType.Wallnut, SeedType.None); placed++;
                if (dense) {
                    board.NewPlant(2, row, SeedType.Repeater, SeedType.None); placed++;
                    board.NewPlant(3, row, SeedType.Snowpea, SeedType.None); placed++;
                    board.NewPlant(5, row, SeedType.Wallnut, SeedType.None); placed++;
                }
            }
        }

        static void Populate()
        {
            int perRow = scenario is "control" or "particles" ? 2 : 16;
            for (int i = 0; i < board.mZombies.Count; i++)
            {
                var z = board.mZombies[i];
                if (!z.mDead && z.mPosX < 590) z.DieNoLoot(false);
            }
            for (int row = 0; row < 5; row++)
            {
                int n = 0;
                for (int i = 0; i < board.mZombies.Count; i++)
                    if (!board.mZombies[i].mDead && board.mZombies[i].mRow == row) n++;
                for (int j = n; j < perRow; j++)
                {
                    int k = (row + j + ticks / Period) % Crowd.Length;
                    var z = board.AddZombieInRow(Crowd[k], row, 0);
                    z.mX = 700 + (j * 11 + row * 5) % 130;
                    z.mPosX = z.mX;
                    syntheticZombies++;
                }
            }
        }

        static void Launch()
        {
            for (int row = 0; row < 5; row++)
                for (int j = 0; j < 5; j++)
                {
                    int x = 540 + j * 17;
                    // Stock ground-pea clearance: CheckForHighGround discards a pea
                    // below 28px above its shadow even on flat terrain.
                    var p = board.AddProjectile(x, board.GridToPixelY(5,row) + 29,
                        Board.MakeRenderOrder(RenderLayer.Projectile, row, 0), row, ProjectileType.Pea);
                    if (p.mShadowY - p.mPosY < 28f || p.mShadowY - p.mPosY > 90f)
                        throw new InvalidOperationException("Synthetic pea has non-combat flight height.");
                    p.mVelX = 3.33f;
                    p.mDamageRangeFlags = 1; // Ordinary ground targets.
                    shots++;
                }
        }

        static void Emit(LawnApp app)
        {
            // Short-lived effects already shipped in the game; no assets are included here.
            for (int i = 0; i < 22; i++)
            {
                int offset = ticks / 28;
                var s = app.AddTodParticle(260 + ((i * 41 + offset * 3) % 500),
                    165 + ((i * 29 + offset * 5) % 300), 400000 + i, ParticleEffect.VaseShatter);
                if (s != null) syntheticEffects++;
            }
        }

        static void Observe()
        {
            int z = 0, p = 0, f = 0;
            for (int i=0;i<board.mZombies.Count;i++) if (!board.mZombies[i].mDead) z++;
            for (int i=0;i<board.mProjectiles.Count;i++) if (!board.mProjectiles[i].mDead) p++;
            var holder = board.mApp.mEffectSystem.mParticleHolder;
            for (int i=0;i<holder.mParticleSystems.Count;i++)
                if (holder.mParticleSystems[i] != null && !holder.mParticleSystems[i].mDead) f++;
            minZ = Math.Min(minZ,z); maxZ = Math.Max(maxZ,z); maxShot = Math.Max(maxShot,p); maxFx = Math.Max(maxFx,f);
            maxParticles = Math.Max(maxParticles,holder.mParticles.Count);
            Mix(ticks); Mix(z); Mix(p); Mix(f); Mix(holder.mParticles.Count); Mix(hits); Mix(board.mCurrentWave);
        }

        static void Mix(int value) { hash = unchecked((hash ^ (uint)value) * 16777619) & 0xffffffffL; }

        private static byte[] ScalarCase(Sexy.Buffer b)
        {
            b.WriteByte(0xfd);
            foreach (bool x in new[]{ false, true, false }) b.WriteBoolean(x);
            foreach (short x in new[]{ short.MinValue, (short)-1, (short)0, short.MaxValue }) b.WriteShort(x);
            foreach (int x in new[]{ int.MinValue, -324802, 0, int.MaxValue }) b.WriteLong(x);
            foreach (int bits in new[]{ 0, unchecked((int)0x80000000u), 0x7f800000, unchecked((int)0xff800000u), 0x7fc34567, 0x007fffff })
                b.WriteFloat(BitConverter.Int32BitsToSingle(bits));
            foreach (long bits in new[]{ 0L, long.MinValue, 0x7ff0000000000000L, unchecked((long)0xfff0000000000000UL),
                0x7ff8412345123456L, 0x000fffffffffffffL })
                b.WriteDouble(BitConverter.Int64BitsToDouble(bits));
            b.WriteLongArray(new[]{ 12,0,-131214 });
            b.WriteBooleanArray(new[]{ true,false,false,true });
            b.WriteString("PvZ·植物");
            return b.GetWrittenBytes();
        }

        private static Sexy.Buffer EncodeBoard(bool fast)
        {
            var buffer=fast?Sexy.Buffer.CreateBoardWriter():new Sexy.Buffer();
            if (!board.SaveToFile(buffer)) throw new IOException("Benchmark observed a board serialization failure.");
            return buffer;
        }

        private static void RunCodecComparison()
        {
            // This executes before the timed gameplay window, while the same snapshot is frozen
            // within one main-thread callback. Disk writes, ToArray and exact comparisons are outside
            // the timed sections. No data from this experiment is returned to the running board.
            if (!ScalarCase(new Sexy.Buffer()).AsSpan().SequenceEqual(ScalarCase(Sexy.Buffer.CreateBoardWriter())))
                throw new InvalidDataException("Scalar byte test (including signed zero and nonfinite payloads) failed.");
            byte[] expected=EncodeBoard(false).GetWrittenBytes();
            if (!expected.AsSpan().SequenceEqual(EncodeBoard(true).GetWrittenBytes()))
                throw new InvalidDataException("Candidate board payload differs from legacy.");
            for(int i=0;i<6;i++) { EncodeBoard(false); EncodeBoard(true); }
            using var csv=new StreamWriter(Path.Combine(root,"codec-abba.csv"),false,new UTF8Encoding(false));
            csv.WriteLine("round,leg,codec,n,stopwatch_frequency,elapsed_ticks,allocated_bytes,payload_bytes,byte_equal");
            const int batch=32;
            for(int r=0;r<12;r++)
            {
                for(int leg=0;leg<4;leg++)
                {
                    bool fast=(leg==1||leg==2) ^ (r%2==1);
                    Sexy.Buffer last=null;
                    int thread=Environment.CurrentManagedThreadId;
                    long allocated=GC.GetAllocatedBytesForCurrentThread();
                    long stamp=Stopwatch.GetTimestamp();
                    for(int i=0;i<batch;i++) last=EncodeBoard(fast);
                    long elapsed=Stopwatch.GetTimestamp()-stamp;
                    long bytes=GC.GetAllocatedBytesForCurrentThread()-allocated;
                    if (thread!=Environment.CurrentManagedThreadId || !expected.AsSpan().SequenceEqual(last!.GetWrittenBytes()))
                        throw new InvalidDataException("Comparison no longer matches frozen board state.");
                    csv.WriteLine(FormattableString.Invariant($"{r},{leg},{(fast?"candidate":"legacy")},{batch},{Stopwatch.Frequency},{elapsed},{bytes},{expected.Length},1"));
                }
            }
        }

        internal static long BeginDraw()
        {
            drawBatchTicks=0;
            drawBatchCalls=0;
            return Stamp(true);
        }

        internal static long BatchStamp() =>
            Environment.CurrentManagedThreadId==runThread && measured && probe=="deep" ? Stopwatch.GetTimestamp() : 0;

        internal static void BatchSubmitted(long stamp)
        {
            if (stamp==0) return;
            drawBatchTicks+=Stopwatch.GetTimestamp()-stamp;
            drawBatchCalls++;
        }

        internal static void Rendered(long drawStart)
        {
            if(drawStart!=0 && probe=="deep") Record(Event.PrimitiveSubmitCpuSum,drawStart,drawBatchTicks,drawBatchCalls);
        }

        internal static long AllocationStamp() =>
            measured && probe!="off" ? GC.GetAllocatedBytesForCurrentThread() : -1;

        internal static void SerializeAllocated(long before, long timingStart)
        {
            if (before >= 0 && timingStart != 0)
                Record(Event.SerializeAllocation,timingStart,0,GC.GetAllocatedBytesForCurrentThread()-before);
        }


        internal static void Hit(Projectile p) { if (board != null && p.mRow >= 0) hits++; }
        internal static void DrawItems(int n) { if (measured && n > maxDrawItems) maxDrawItems = n; }
        internal static long Stamp(bool light = false) =>
            measured && (probe == "deep" || (light && probe == "light")) ? Stopwatch.GetTimestamp() : 0;
        internal static void Stop(string name, long stamp, bool light = false, long value = 0)
        {
            if (stamp == 0) return;
            var id = name switch {
                "Update" => Event.Update, "DrawCPU" => Event.DrawCPU, "Input" => Event.Input, "Effects" => Event.Effects,
                "Plants" => Event.Plants, "Zombies" => Event.Zombies, "Projectiles" => Event.Projectiles,
                "RenderCollect" => Event.RenderCollect, "RenderSort" => Event.RenderSort, "RowSort" => Event.RowSort, "RenderDraw" => Event.RenderDraw,
                "Serialize" => Event.Serialize, "CopyBytes" => Event.CopyBytes, "SaveWrite" => Event.SaveWrite,
                "SaveFlush" => Event.SaveFlush, "SaveRename" => Event.SaveRename, "SaveTotal" => Event.SaveTotal,
                "DrawLockWait" => Event.DrawLockWait, "PresentCPU" => Event.PresentCPU, _ => throw new ArgumentException(name)
            };
            Record(id, stamp, Stopwatch.GetTimestamp() - stamp, value);
        }
        static void Record(Event kind, long start, long span, long value = 0)
        {
            if (used == rows.Length) { dropped++; return; }
            rows[used++] = new Row { Kind=kind, Tick=ticks, Host=hostUpdates, Frame=kind==Event.PresentCPU?draws-1:draws,
                Start=start-zero, Span=span, Value=value };
        }

        internal static void AfterDraw(GraphicsDevice device)
        {
            if (!opened || done) return;
            if (measured)
            {
                draws++;
                if (probe != "off")
                {
                    long now = Stopwatch.GetTimestamp();
                    if (priorDraw != 0) Record(Event.FrameGap, priorDraw, now-priorDraw);
                    priorDraw = now;
                }
            }
            // Private, optional proof readback outside the sampled interval.
            if (picture && wide == 0 && ticks >= warm / 2 && ticks < warm)
            {
                var pp = device.PresentationParameters;
                wide = pp.BackBufferWidth; high = pp.BackBufferHeight;
                var pix = new Microsoft.Xna.Framework.Color[wide*high];
                device.GetBackBufferData(pix);
                using var file = File.Create(Path.Combine(root, "proof.ppm"));
                file.Write(Encoding.ASCII.GetBytes($"P6\n{wide} {high}\n255\n"));
                byte[] bytes = new byte[wide*high*3];
                for (int i=0;i<pix.Length;i++) {
                    bytes[i*3] = pix[i].R; bytes[i*3+1] = pix[i].G; bytes[i*3+2] = pix[i].B;
                }
                file.Write(bytes);
            }
        }

        static void Dump()
        {
            long allocated = GC.GetAllocatedBytesForCurrentThread() - allocBase;
            int g0 = GC.CollectionCount(0)-gcBase[0], g1 = GC.CollectionCount(1)-gcBase[1], g2 = GC.CollectionCount(2)-gcBase[2];
            if ((measure % 80) != 0) Observe();
            var savePath = board.mApp.CurrentBoardSaveStore().PathFor(BoardSaveSource.Automatic);
            long persisted = File.Exists(savePath) ? new FileInfo(savePath).Length : 0;
            bool basic = hostUpdates == measure && draws > 0 && dropped == 0 && board.mCurrentWave == 0 &&
                minZ >= (scenario is "collision" or "crowd" or "save" ? 24 : 2) && maxZ >= (scenario is "collision" or "crowd" or "save" ? 60 : 8) &&
                maxDrawItems >= 10 && hits > 0;
            bool extra = scenario switch {
                "collision" => shots - warmShots >= measure / 3 && hits - warmHits >= measure / 2,
                "particles" => syntheticEffects > 0 && maxFx >= 30 && maxParticles >= 70,
                "save" => naturalSave ? persisted > 1000 : saveCount >= 2 && persisted > 1000,
                _ => true
            };
            var summary = new { schema=1, scenario, probe, seed, warm, measure, ticks, hostUpdates, drawCPUFinishes=draws,
                stopwatchFrequency=Stopwatch.Frequency, wallMeasurementTicks=finish-wallMeasure, phaseRecords=used, dropped,
                scenarioPass=basic && extra, warmProofOnly=picture, allocMainThreadBytes=allocated, gcGen0=g0, gcGen1=g1, gcGen2=g2,
                placed, syntheticZombies, syntheticProjectiles=shots, syntheticEffects, impacts=hits, measuredZombieImpacts=hits-warmHits,
                measuredSyntheticProjectiles=shots-warmShots, minSampleAliveZombies=minZ,
                maxSampleAliveZombies=maxZ, maxSampleLiveProjectiles=maxShot, maxSampleActiveSystems=maxFx,
                maxSampleHolderParticles=maxParticles, maxRenderItems=maxDrawItems, forcedAutoWrites=saveCount, naturalSave,
                latestAutoPayloadBytes=persisted, densityFingerprint=hash.ToString("x8",Invariant),
                currentWave=board.mCurrentWave, stage=board.mBackground.ToString() };
            using (var writer = new StreamWriter(Path.Combine(root, "timing.csv"), false, new UTF8Encoding(false), 65536))
            {
                writer.WriteLine("kind,fixture_tick,host_update,draw_index,start_ticks,duration_ticks,value");
                for(int i=0;i<used;i++)
                {
                    Row r=rows[i];
                    writer.WriteLine(FormattableString.Invariant($"{r.Kind},{r.Tick},{r.Host},{r.Frame},{r.Start},{r.Span},{r.Value}"));
                }
            }
            string json = System.Text.Json.JsonSerializer.Serialize(summary, new System.Text.Json.JsonSerializerOptions{WriteIndented=true});
            File.WriteAllText(Path.Combine(root, "summary.json"), json);
            Console.WriteLine("QA RESULT " + (basic && extra ? "PASS" : "FAIL") + " " + json);
            if (!basic || !extra) Environment.ExitCode=3;
        }
    }
}
