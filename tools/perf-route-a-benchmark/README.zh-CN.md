# PvZ.NET.NEXT 性能 Benchmark（独立测试包）
这是合成压力关卡，不是普通游戏发行版，不计入正式通关。正常包没有这个入口。本包不包含原版游戏素材、用户档、照片、脚本模组或资源拷贝程序。

**Windows x64：** 解压整个 ZIP 到自己的空目录，安装微软官方 [.NET 10 Runtime（Windows x64）](https://dotnet.microsoft.com/download/dotnet/10.0)（不需要 SDK）。把自己有权使用、与 NEXT PCGL 版本匹配的 `Content` 文件夹放到 `game` 下，应看到 `game/Content/resources.xml` 和 `game/Content/fonts/Arial.xnb`。不接受 DX 包或原版 `main.pak`。然后双击 `Run-Benchmark.cmd`。若已在终端，也可以运行 `game\Lawn.exe --help` 查看参数。任选一场的例子：`Run-Benchmark.cmd --scenarios=control,crowd --probe=deep`。

**Linux x86_64：** 需要 .NET 10 Runtime（如 PATH 中安装不全，设置 `DOTNET_ROOT`），同样放好自己的 PCGL `Content`。运行 `bash Run-Benchmark.sh`。普通窗口为默认；在带 Mesa 的无桌面环境可运行 `bash Run-Benchmark.sh --offscreen`，它用软件 GL 和 dummy/null 音频，不能拿指标替代正常窗口/真实硬件。

默认种子 105127，热身 600 个逻辑 tick，采样 2,400 个；依次运行普通对照、拥挤、碰撞、粒子、存档，约两三分钟（慢机可能更长）。保持焦点，不要点游戏窗口。可用 `--warm=320 --ticks=800` 短测；`--probe=light|deep|off` 选择探针，默认 light。`--scenarios=control,crowd,collision,particles,save` 可缩小范围。测试只读自己的 PCGL Content；每次建立新的 %LOCALAPPDATA%/PvZNextBenchmark（Windows）或用户本地数据目录（Linux）下独立结果目录。可用 `--out=...` 指定**结果父目录**，依然新建子目录，不复用任何存档。不会加载现有游戏的 config、存档或脚本，不用网络脚本控制台。请不要把包拷进现有游戏目录。

- `SUMMARY.txt` / `suite-summary.csv`：对应场景、采样数和 p50/p95/p99（样本不足留空）、最大值。
- `场景/timing.csv`：原始墙钟相位、宿主更新/逻辑 tick、Draw 序号。深探针有获取 Draw 锁、`PrimitiveBatch` 实际设备 API 提交墙钟总量与次数（只覆盖此批次类型），另有 `EndDraw` 提交/呈现侧的 CPU 回调。它们**不是** GPU 时戳或屏幕实际 FPS；不要把目标 100Hz 逻辑步频混为 FPS。最小探针仍有 QA 调度，不是普通发行版测速。
- `场景/summary.json`：压力门槛、事件计数、对象负载、GC、总分配和密度签名。固定 seed 不是完整确定性，不把密度签名当原版玩法等价。
- `--scenarios=save --codec`：采样前在同一固定棋盘执行近似对称 ABBA，旧/新序列化输出逐字节比对；`codec-abba.csv` 有只计构造+写棋盘的时间与分配，不计复制或写盘。
- `save` 默认强制高频测试自动存档链，**不是**正式一分钟行为；用 `--scenarios=save --natural-save --ticks=6300` 可测试自然门槛。`SerializeAllocation` 的 value 以字节计（duration=0）。档案只写独立合成测试目录，测试输出打包反馈时只需报告/日志/CSV，不要发 `store`、素材或截图。
- `--picture` 只在热身抓图，正式性能对照请不开。当页面暂停/挪动阶段、资源不全或阶段验真失败，把日志记为失败，不将其纳入性能对照。

编译：从该版本的审阅分支 checkout，执行 `bash tools/perf-route-a-benchmark/build.sh "$REPO" "$NEW_BUILD" win-x64`（或 `linux-x64`）。脚本只在干净 Git 导出副本附加测试入口，原 checkout 不修改；生产构建仍用现有项目。普通 PCGL/PCDX、测试 PCGL 是不同打包目标。Windows 交叉构建和 PE 检查不能替代 Windows 真机执行；Linux 真运行证据以独立审计和最终报告为准。`game/BENCHMARK-BUILD.txt` 记录构建源码树与 RID。
