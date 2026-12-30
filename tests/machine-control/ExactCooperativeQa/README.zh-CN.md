# 协作式精确同步验收（R4.4 历史对照之后）

**本候选精确同步统一使用 cooperative-v2；没有旧阻塞同步回退。** 云端软件 OpenGL 的 Draw 不是用户屏幕的实际 FPS。普通无控制游戏和非精确轮询不变。

旧 `PVZ_EXACT_1X_PRESENT` / `PVZ_EXACT_COOPERATIVE_1X` 不再改变模式。成对升级游戏与宿主：新版 host 握手 cooperative-v2，旧四词放行指令明确拒绝；每次放行 `sync advance <epoch> <tick> <paceMilli>`，1000 默认1倍，50～10000明确可变墙钟速率。私有 `PVZ_EXACT_RELEASE_INTENT=1` 仍仅配合经核验的私有录制 host 使用，明确固定1倍且权限不变。advance/intent 回执只代表已受理，不代表棋盘提前提交。1倍实际原生刻之间至少10ms；2倍至少5ms；10倍至少1ms。没有跳逻辑刻、引擎时钟/随机数/物理修改和宿主重复睡眠。

本机必须在新目录重新构建并独立核验 Lawn.dll、测试驱动、host 和包清单；独立测试存档、游戏音乐/音效1%，不动系统音量，不关闭用户/权限/输入接管保护。历史阻塞对照用历史二进制和配套历史 host；不可通过新版环境变量恢复。

### 设计

游戏线程先执行一次既有输入、音频、计数器、对象清理和命令前置处理，保存当前 board/epoch/tick；每次短回调最多服务 4 个请求（每刻原有上限 96、普通租约 2 秒），无输入时小于等于 1 ms 的请求等待预算，不忙等。动作仍然通过既有验证器执行，并返回真实回执。nowop 在当前 tick 就能改变棋盘，所以不在这个半提交状态绘制。原生时钟按本刻明确节拍到点并收到 advance/intent 后，游戏线程执行一次原生逻辑，再按 60 Hz 时间槽绘制已提交的新帧；不补绘漏掉的时间槽，不并发画棋盘，不推进多个补欠 tick。按键暂停/菜单、鼠标接管、失焦、管道 EOF、超预算和超时分别中止或释放当前租约，不代按、不清鼠标状态；结束后恢复原有固定步进。

### 性能记录

分别设置 PVZ_EXACT_NATIVE_TRACE、PVZ_EXACT_HOST_TRACE 为**不存在**的私有 CSV 路径可开启；默认关闭。原生记录已提交逻辑、RPC 服务、等待、Draw、EndDraw 返回，host 记录完整 RPC 往返（新版不在host重复节拍等待）。原生时间戳使用本进程 Stopwatch.Frequency；host 用 perf_counter_ns。各最多 131072 条，达到上限后结束采样，不增大游戏帧日志。长场次证据另用独立完整呈现采样；CSV 不记录输入内容或个人存档。EndDraw 返回、GPU 利用率、逻辑帧或 N 卡刷新率都不能单独证明实际新帧率。

### 本地开发和可重复验收

需要已有的 .NET 10、第一方工程依赖。PCGL Release 的测试构建加 -p:PvzAvzPrivateCompat=true -p:PvzReplayQa=true，两者用于隔离回归，不是正式版发布开关。另构建普通 PCGL/PCVK Release。以 -p:GameDir=<PCGL输出目录> 构建 ExactCooperativeQa.csproj、FogCobless2000 和 PoolSmoke；游戏自己从授权的既有资源目录加载，不把资源加入补丁或报告。C++ 入口回归额外需要支持 -std=c++23 的 g++。软件 GL 可设置 SDL_VIDEODRIVER=offscreen、ALSOFT_DRIVERS=null 和 LIBGL_ALWAYS_SOFTWARE=1。

    python tests/machine-control/ExactCooperativeQa/native.py GAME QA_DRIVER DOTNET OUT1 advance --ticks 720
    # 用 OUT1/board-1.bin 作为第一方合成检查点。对所有 A/B 设置下列变量：
    # PVZ_QA_COMMON_INITIAL=<此文件的绝对路径>，PVZ_QA_COMMON_SHA=<其独立 SHA256>；
    # 所有 OUT 都必须是新的，不能提供玩家存档。
    python tests/machine-control/ExactCooperativeQa/native.py GAME QA_DRIVER DOTNET OUT_OLD_ENV advance --retired-env 0 --ticks 720
    python tests/machine-control/ExactCooperativeQa/native.py GAME QA_DRIVER DOTNET OUT_A advance --ticks 720
    python tests/machine-control/ExactCooperativeQa/native.py GAME QA_DRIVER DOTNET OUT_B intent --ticks 720
    python tests/machine-control/ExactCooperativeQa/native.py GAME QA_DRIVER DOTNET OUT_NODRAW intent --ticks 720 --draw-mod 0
    python tests/machine-control/ExactCooperativeQa/edges.py GAME QA_DRIVER DOTNET OUT_EDGES
    python tests/machine-control/ExactCooperativeQa/host_entry.py GAME QA_DRIVER DOTNET OUT_HOST

QA_DRIVER 指 ExactCooperativeQa.dll。上述 native.py / edges.py 是第一方真实 .NET/MonoGame 进程；host_entry.py 另编译并运行第一方 C++ 工作进程及实际 v2rt/host.py，不是原作者的 20 波策略。用一份相同的初态、相同动作流和 RNG 记录，而非只填相同 seed 或只看最后一行。比较 native-state.tsv 各刻的原生存档 SHA、完整 RNG 日志摘要、计数器及战斗字段。要追究每个不匹配字节，在专用的全新、干净、detached 的单独工作树中运行 serializer_map.py prepare WORKTREE，重新构建 QA 版本后成对运行 native.py，再用 serializer_map.py compare OUT_A OUT_B 720。可定位到具体序列化字段，不应把全存档 SHA 不同描述为逐字节一致；这些诊断文件不需要出机。

### 实体机判定（尚未替用户完成）

使用 RTX 5070 和相同窗口、分辨率、显示刷新率、VSync 与图形后端。若需比较旧阻塞，使用单独保留的历史构建与旧host、不能重新开启新版旧模式；同一测量方法，记录受测进程/交换链、可见的不重复新帧、P50/P95/P99 显示间隔、>25 ms 和 >33.3 ms 比例，并同时记录原生 tick/s。尽可能确认 DWM/扫描输出而非只统计 Present 调用或重复帧；插帧和刷新率不要混入基础画面 FPS。目标约 60 实际新帧/s、90–100 逻辑 tick/s、相邻刻不少于 10 ms。遇到显示统计能力不足，应记“未测出”，不能把 Draw 折成屏幕 FPS。另需真实暂停/鼠标/失焦检查、原作者 20 波自然结算与真实 ACK，再决定是否推广。

普通版附加回归：`../ExactRetirementQa` 使用普通公开 Release（无需私有/replay宏），真实编译 C++ worker，测试1/2/10/0.5倍实际原生刻、混合版本拒绝与自然恢复，及普通种植回执。