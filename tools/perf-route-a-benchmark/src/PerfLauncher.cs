// Compiled into the dedicated benchmark executable only, never the normal desktop build.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Sexy;

namespace Lawn
{
    internal static class PerfLauncher
    {
        private const string Worker = "--isolated-benchmark-worker";
        private const string BaseCommit = "c9edc7af9e9450654d789f0592759329be372ae8";
        internal const string Marker = "pvznet-route-a-benchmark-v2";
        private static readonly string[] Scenarios = { "control", "crowd", "collision", "particles", "save" };
        private static readonly CultureInfo Invariant = CultureInfo.InvariantCulture;
        private static readonly JsonSerializerOptions JsonOptions = new() { WriteIndented = true };
        private sealed record Options(string[] Scenario, string Probe, int Warm, int Ticks, int Seed,
            int Timeout, string Output, bool Offscreen, bool Codec, bool NaturalSave, bool Picture);

        private static string BaseDirectory => Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory);
        private static string DefaultOutput
        {
            get
            {
                string p = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                return Path.Combine(string.IsNullOrWhiteSpace(p) ? Path.GetTempPath() : p, "PvZNextBenchmark");
            }
        }

        internal static int Run(string[] args)
        {
            try
            {
                if (args.Length == 1 && args[0] == Worker)
                    return RunWorker();
                if (args.Contains("--help", StringComparer.Ordinal))
                {
                    Console.WriteLine("PvZ.NET.NEXT standalone benchmark (never opens normal profiles)");
                    Console.WriteLine("--scenarios=control,crowd,collision,particles,save --probe=light|deep|off");
                    Console.WriteLine("--warm=600 --ticks=2400 --seed=105127 --timeout=280 --out=NEW_OUTPUT_PARENT");
                    Console.WriteLine("--codec (private A/B on a frozen synthetic board), --natural-save, --picture, --offscreen (Linux only)");
                    return 0;
                }
                return RunSuite(Parse(args)).GetAwaiter().GetResult();
            }
            catch (Exception e) when (e is not OutOfMemoryException and not AccessViolationException)
            {
                Console.Error.WriteLine("Benchmark failed: " + e.Message);
                return 2;
            }
        }

        private static Options Parse(string[] argv)
        {
            string[] chosen = Scenarios;
            string probe = "light", output = DefaultOutput;
            int warm = 600, ticks = 2400, seed = 105127, seconds = 280;
            bool offscreen = false, codec = false, naturalSave = false, picture = false;
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (string option in argv)
            {
                string[] pair = option.Split('=', 2);
                string key = pair[0], val = pair.Length == 2 ? pair[1] : "";
                if (!seen.Add(key)) throw new ArgumentException("Duplicate option: " + key);
                int Param(int min, int max)
                {
                    if (!int.TryParse(val, NumberStyles.None, Invariant, out int n) || n < min || n > max)
                        throw new ArgumentException("Invalid " + key + " value.");
                    return n;
                }
                switch (key)
                {
                    case "--scenarios":
                        chosen = val.Split(',');
                        if (chosen.Length == 0 || chosen.Distinct(StringComparer.Ordinal).Count() != chosen.Length ||
                            !chosen.All(x => Scenarios.Contains(x, StringComparer.Ordinal)))
                            throw new ArgumentException("Unknown/repeated scenario in --scenarios.");
                        break;
                    case "--probe":
                        if (val is not ("light" or "deep" or "off")) throw new ArgumentException("Invalid probe level.");
                        probe = val;
                        break;
                    case "--warm": warm = Param(120, 6000); break;
                    case "--ticks": ticks = Param(300, 18000); break;
                    case "--seed": seed = Param(1, int.MaxValue); break;
                    case "--timeout": seconds = Param(20, 1800); break;
                    case "--out":
                        if (string.IsNullOrWhiteSpace(val)) throw new ArgumentException("Missing --out path.");
                        output = Path.GetFullPath(val);
                        break;
                    case "--codec" when pair.Length == 1: codec = true; break;
                    case "--natural-save" when pair.Length == 1: naturalSave = true; break;
                    case "--picture" when pair.Length == 1: picture = true; break;
                    case "--offscreen" when pair.Length == 1 && OperatingSystem.IsLinux(): offscreen = true; break;
                    default: throw new ArgumentException("Unknown option: " + option);
                }
            }
            if (naturalSave && !chosen.Contains("save", StringComparer.Ordinal))
                throw new ArgumentException("--natural-save requires the save scenario.");
            if (naturalSave && warm + ticks <= 6000)
                throw new ArgumentException("Natural autosave requires a timeline covering more than 6000 active host ticks.");
            return new(chosen, probe, warm, ticks, seed, seconds, output, offscreen, codec, naturalSave, picture);
        }

        private static string NewRun(string parent, string name)
        {
            var p = Path.GetFullPath(Path.Combine(parent, name));
            if (Directory.Exists(p) || File.Exists(p)) throw new IOException("Output already exists: " + p);
            Directory.CreateDirectory(p);
            return p;
        }

        private static void CheckPackageResources()
        {
            if (!File.Exists(Path.Combine(BaseDirectory, "Content", "resources.xml")) ||
                !File.Exists(Path.Combine(BaseDirectory, "Content", "fonts", "Arial.xnb")))
                throw new FileNotFoundException("Matching PCGL Content is missing. Copy your authorized Content folder beside Lawn in game/; use a PCGL, not DX or main.pak pack.");
        }

        private static async Task<int> RunSuite(Options o)
        {
            CheckPackageResources();
            Directory.CreateDirectory(o.Output);
            var suite = NewRun(o.Output, DateTime.UtcNow.ToString("yyyyMMdd-HHmmss", Invariant) + "-" + Guid.NewGuid().ToString("N")[..8]);
            Console.WriteLine("Results: " + suite);
            Console.WriteLine("Keep the game window focused and do not click while it runs.");
            var runInfo = new {
                baseCommit=BaseCommit,
                sourceStamp=File.Exists(Path.Combine(BaseDirectory, "BENCHMARK-BUILD.txt")) ? File.ReadAllText(Path.Combine(BaseDirectory, "BENCHMARK-BUILD.txt")).Trim() : "unrecorded",
                runtime=RuntimeInformation.FrameworkDescription, os=RuntimeInformation.OSDescription,
                architecture=RuntimeInformation.ProcessArchitecture.ToString(), logicalProcessors=Environment.ProcessorCount,
                softwareOffscreen=o.Offscreen, settings=o,
                executableDllSha=FileHash(Assembly.GetExecutingAssembly().Location),
                resourceManifestSha=FileHash(Path.Combine(BaseDirectory,"Content","resources.xml")),
                fontSha=FileHash(Path.Combine(BaseDirectory,"Content","fonts","Arial.xnb"))
            };
            File.WriteAllText(Path.Combine(suite, "environment.json"), JsonSerializer.Serialize(runInfo, JsonOptions));
            var results = new List<(string Name, int Status)>();
            foreach (string scenario in o.Scenario)
            {
                string run = NewRun(suite, scenario);
                Directory.CreateDirectory(Path.Combine(run, "store"));
                File.WriteAllText(Path.Combine(run, ".pvz-perf-workstation"), Marker);
                Console.WriteLine("Running: " + scenario);
                var exe = Environment.ProcessPath ?? throw new InvalidOperationException("Cannot resolve program to launch worker.");
                var ps = new ProcessStartInfo(exe) {
                    WorkingDirectory = BaseDirectory, UseShellExecute = false,
                    RedirectStandardOutput = true, RedirectStandardError = true
                };
                if (Path.GetFileNameWithoutExtension(exe).Equals("dotnet", StringComparison.OrdinalIgnoreCase))
                    ps.ArgumentList.Add(Assembly.GetExecutingAssembly().Location);
                ps.ArgumentList.Add(Worker);
                ps.Environment["PVZ_QA_ROOT"] = run;
                ps.Environment["PVZ_QA_SCENARIO"] = scenario;
                ps.Environment["PVZ_QA_PROBE"] = o.Probe;
                ps.Environment["PVZ_QA_WARM"] = o.Warm.ToString(Invariant);
                ps.Environment["PVZ_QA_TICKS"] = o.Ticks.ToString(Invariant);
                ps.Environment["PVZ_QA_SEED"] = o.Seed.ToString(Invariant);
                ps.Environment["PVZ_QA_NATURAL_SAVE"] = o.NaturalSave && scenario == "save" ? "1" : "0";
                ps.Environment["PVZ_QA_PICTURE"] = o.Picture ? "1" : "0";
                ps.Environment["PVZ_QA_CODEC"] = o.Codec && (scenario is "crowd" or "save") ? "1" : "0";
                if (o.Offscreen)
                {
                    ps.Environment["SDL_VIDEODRIVER"] = "offscreen";
                    ps.Environment["SDL_AUDIODRIVER"] = "dummy";
                    ps.Environment["ALSOFT_DRIVERS"] = "null";
                    ps.Environment["LIBGL_ALWAYS_SOFTWARE"] = "1";
                    if (!ps.Environment.ContainsKey("LP_NUM_THREADS")) ps.Environment["LP_NUM_THREADS"] = "1";
                }
                using var worker = Process.Start(ps) ?? throw new InvalidOperationException("Worker did not launch.");
                using var stdout = File.Create(Path.Combine(run,"game.log"));
                using var stderr = File.Create(Path.Combine(run,"game-errors.log"));
                var drainOut = worker.StandardOutput.BaseStream.CopyToAsync(stdout);
                var drainErr = worker.StandardError.BaseStream.CopyToAsync(stderr);
                int status;
                using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(o.Timeout));
                try {
                    await worker.WaitForExitAsync(timeout.Token);
                    status = worker.ExitCode;
                }
                catch (OperationCanceledException) {
                    if (!worker.HasExited) worker.Kill(entireProcessTree: true);
                    await worker.WaitForExitAsync();
                    status = 124;
                }
                await Task.WhenAll(drainOut,drainErr);
                if (status == 0 && !File.Exists(Path.Combine(run,"summary.json"))) status = 3;
                File.WriteAllText(Path.Combine(run,"exit-status.txt"),status.ToString(Invariant)+"\n");
                results.Add((scenario,status));
                Console.WriteLine(status == 0 ? scenario + " PASS" : scenario + " FAILED (" + status.ToString(Invariant) + ")");
            }
            WriteSuiteSummary(suite, results);
            return results.All(v=>v.Status == 0) ? 0 : 3;
        }

        private static string FileHash(string path)
        {
            using var input=File.OpenRead(path);
            return Convert.ToHexString(SHA256.HashData(input)).ToLowerInvariant();
        }

        private static int RunWorker()
        {
            // No ordinary config, custom path, existing home or player profile is ever loaded.
            string supplied = Environment.GetEnvironmentVariable("PVZ_QA_ROOT");
            if (string.IsNullOrWhiteSpace(supplied)) throw new InvalidOperationException("No launcher-created worker directory.");
            string storage = Path.Combine(Path.GetFullPath(supplied), "store");
            PerfLevel.Configure(storage);
            CheckPackageResources();
            using var game = new Sexy.Main();
            game.Window.Title = "PvZ.NET.NEXT | isolated Benchmark";
            game.mGameConfig = new LawnGameConfig {
                mStoragePath=storage, mFullscreen=false, mScreenSize=new TPoint(800,480),
                mIronpythonEnabled=false, mLocale=Constants.LanguageIndex.en };
            game.mStorageOverrideFromCommandLine = true;
            game.mResolvedStoragePath = storage;
            game.Run();
            return Environment.ExitCode;
        }

        private static void WriteSuiteSummary(string path, List<(string Name,int Status)> results)
        {
            using var txt = new StreamWriter(Path.Combine(path, "SUMMARY.txt"), false, new UTF8Encoding(false));
            using var csv = new StreamWriter(Path.Combine(path, "suite-summary.csv"), false, new UTF8Encoding(false));
            txt.WriteLine("PvZ.NET.NEXT Performance Benchmark | PvZ.NET.NEXT 性能测试");
            txt.WriteLine("逻辑 tick 不是 FPS；DrawCPU/FrameGap 是 CPU 侧墙钟，不是 GPU 或屏幕呈现。");
            txt.WriteLine("Timing units: milliseconds. Result data does not include installed Content or normal profiles.");
            csv.WriteLine("scenario,result,host_updates,cpu_draw_completions,kind,samples,median_ms,p95_ms,p99_ms,max_ms");
            foreach(var (n,status) in results)
            {
                string run = Path.Combine(path,n);
                if (status != 0)
                {
                    txt.WriteLine($"{n}: ERROR ({status}); see {n}/game-errors.log");
                    csv.WriteLine($"{n},failed,,,,,,,");
                    continue;
                }
                using var d = JsonDocument.Parse(File.ReadAllText(Path.Combine(run,"summary.json")));
                var j=d.RootElement;
                int host=j.GetProperty("hostUpdates").GetInt32(), draw=j.GetProperty("drawCPUFinishes").GetInt32();
                double hz=j.GetProperty("stopwatchFrequency").GetDouble();
                var phases=new Dictionary<string,List<double>>(StringComparer.Ordinal);
                foreach(var line in File.ReadLines(Path.Combine(run,"timing.csv")).Skip(1))
                {
                    var f=line.Split(',');
                    if (f[0]=="SerializeAllocation") continue; // Value column is bytes, not a duration.
                    if (!phases.TryGetValue(f[0],out var list)) phases[f[0]]=list=new List<double>();
                    list.Add(long.Parse(f[5],Invariant)*1000/hz);
                }
                txt.WriteLine($"{n}: PASS | tick={host}, DrawCPU={draw}, draws/s not presented FPS");
                if (phases.Count==0) csv.WriteLine($"{n},pass,{host},{draw},off,0,,,,");
                foreach(var phase in phases.OrderBy(x=>x.Key,StringComparer.Ordinal))
                {
                    var v=phase.Value;
                    v.Sort();
                    double med=v.Count%2==0?(v[v.Count/2]+v[v.Count/2-1])/2:v[v.Count/2];
                    string Q(double q,int min)=>v.Count>=min?v[(int)Math.Ceiling(q*v.Count)-1].ToString("F4",Invariant):"";
                    csv.WriteLine(FormattableString.Invariant($"{n},pass,{host},{draw},{phase.Key},{v.Count},{med:F4},{Q(.95,100)},{Q(.99,500)},{v[^1]:F4}"));
                    if (phase.Key is "Update" or "DrawCPU" or "Serialize" or "SaveTotal")
                        txt.WriteLine(FormattableString.Invariant($"  {phase.Key} median={med:F3}, p99={Q(.99,500)}, max={v[^1]:F3} ms (n={v.Count})"));
                }
                if (File.Exists(Path.Combine(run,"codec-abba.csv"))) txt.WriteLine("  codec-abba.csv: additional same-state old/new serializer comparison.");
            }
        }
    }
}
