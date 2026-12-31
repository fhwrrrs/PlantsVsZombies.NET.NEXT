# AvZ C++：从源码到 NEXT 实机

这套工具把可信 C++ 策略编译为独立进程；Python 主机通过标准输入输出连接 NEXT 桌面版。**不是把 DLL 注入原版游戏，也不是网络 API 或沙箱。** 正常启动游戏不会自动运行策略。选择器、动作回执与逻辑坐标都以 NEXT 原生状态为准。下面先用仓库自带的一方示例走通，再换自己的源码。

## 1. 环境和测试资源

- Windows x64：.NET 10 SDK、Python 3.11 或更新、Visual Studio 2022 x64 C++ 生成工具（MSVC 14.44 验证）。亦可用支持相应标准的 GCC；AvZ1 计划层 C++17，AvZ2 实时/协程层 C++20 起。头文件目录不能混用。
- 从仓库根目录执行 `dotnet build Lawn_PCGL/Lawn_PCGL.csproj -c Release`；Vulkan 对应 `Lawn_PCVK/Lawn_PCVK.csproj`。使用现有合法资源包，按主 README 部署到生成的桌面程序旁，先确认这份游戏能正常启动。转换器不下载、生成或分发游戏资源。
- 测试使用**新的**存档目录；不要指向自己的正式存档。策略 EXE 具有当前系统用户的权限，只编译运行自己写的或已审查的源码。普通运行不需要修改系统安全设置。

## 2. 实际转换、构建和运行（Windows）

下列命令在仓库根目录的 **Developer PowerShell for VS 2022（x64 工具环境）** 连续执行。示例 [observe.cpp](v2rt/examples/observe.cpp) 在阳光足够、向日葵可用且三行一列为空时种下向日葵；只有收到原生 `planted` 回执才正常停止。它不需要作者脚本、转换模板、预制存档或私有开关。

```powershell
$qa = Join-Path ([IO.Path]::GetTempPath()) ("next-avz-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $qa | Out-Null
python tools/avz-next/v2rt/source_map.py tools/avz-next/v2rt/examples/observe.cpp --out "$qa/mapped" --report "$qa/report.json"
if ($LASTEXITCODE -ne 0) { throw "先看 $qa/report.json，不要继续编译" }
cl /nologo /std:c++20 /permissive- /Zc:__cplusplus /Zc:preprocessor /EHsc /utf-8 /Itools\avz-next\v2rt\include tools\avz-next\v2rt\entry.cpp "$qa/mapped/observe.cpp" "/Fe:$qa/observe.exe" "/Fo:$qa/"
if ($LASTEXITCODE -ne 0) { throw "C++ 构建失败" }
$game = (Resolve-Path ".\Lawn_PCGL\bin\Release\net10.0\Lawn.exe").Path
python tools/avz-next/v2rt/host.py --game "$game" --saves "$qa/saves" --trusted-script "$qa/observe.exe" --timeout 300 --max-frames 10000
```

如果使用另一份已部署资源的桌面构建，请把 `$game` 换成那一份的绝对路径。本例由主机启动游戏；在新存档中进入已能使用向日葵的关卡并带上它。如果尚未解锁，应先在**测试存档**中正常解锁；缺卡、冷却、格子占用时不应看到成功。程序超时/拒绝和“种植成功”不是同一件事。操作员可用 Ctrl+C 停止主机，必要时再关闭测试窗口。

在支持该工具链的环境，编译同一个映射文件也可用：

```sh
c++ -std=c++20 -O2 -Itools/avz-next/v2rt/include tools/avz-next/v2rt/entry.cpp /path/to/mapped/observe.cpp -o /path/to/observe
```

## 3. 换成自己的原 AvZ 源码

| 输入 | 入口源码 | 输出与下一步 |
|---|---|---|
| AvZ2 普通源文件/目录 | [v2rt/source_map.py](v2rt/source_map.py) | 把上例第一个路径换成自己的 .cpp 或工程目录。输出必须是源树外尚不存在的目录，报告文件也须不存在。多文件工程把映射后的相应翻译单元一起链接，不要把头文件逐个编译。 |
| AvZ1 普通计划脚本 | [include](include)、[entry.cpp](entry.cpp)、[host.py](host.py) | 走独立 C++17 入口，先对照 [first-wave.cpp](examples/first-wave.cpp) 和 [AvZ1 使用说明](README.md)。不要拿 v2rt 的头编译 v1 计划或反过来。 |
| 固定旧版语法、动态流程 | [convert_legacy.py](legacy-runtime/convert_legacy.py)、[dynamic_convert.py](legacy-runtime/dynamic_convert.py) 及同目录 .h | 每个工具仅支持声明的样本/规则。先运行 `python 工具路径 --help`，对自己的文件做不带输出的预检，按报告决定是否接受具体迁移；输出参数是 `--output`，不是 `--out`。 |
| 固定版本的 Temporal 文件组 | [temporal_convert.py](temporal-strategy-port/temporal_convert.py)、[temporal_port.h](temporal-strategy-port/temporal_port.h) | 仅接受匹配固定摘要的完整输入组，不是对任意无炮脚本的通用转换。见下文。 |

普通映射默认不修改原文件。如果退出码为 2，报告为 `requires-review`，默认不写输出；查看逐文件状态和阻断项。不要用 `--write-partial` 掩盖失败。`--adapt-observations` 等开关会改变映射语义，只有理解报告中的差异后才考虑。即使是 `mapped`，也仅表示这组规则通过，不等于编译通过，更不等于打完一轮。

固定组示例（只处理**自己合法取得、本机保存**的源文件）：

```powershell
python tools/avz-next/temporal-strategy-port/temporal_convert.py "D:\my-input\original" --output "$qa/temporal" --accept-private-lifecycle-port --reverse-ledger "$qa/undo.json"
python tools/avz-next/temporal-strategy-port/temporal_convert.py "$qa/temporal" --restore-ledger "$qa/undo.json" --output "$qa/restored"
```

首次正向转换只产生待验证移植，不会运行作者代码。反向账本可能包含源片段，应与原件一样留在本地。验收不是“转换成功”四个字：用原件核对恢复后的七个文件字节，检查改动，再在对应测试配置运行。拒绝来源摘要不符、覆盖输出和原 TEST 存档模式。不要只开一个环境变量就当成已启用私有运行；[预检说明](temporal-strategy-port/ORIGINAL-RUN-PREFLIGHT.zh-CN.md) 区分公开普通接口和专门测试配置。仓库不包含作者源文件、转换产物、私人存档、无人值守授权入口或游戏资源。

## 4. 验收与限制

在仓库根运行 `python tools/avz-next/verify-source.py` 可核对 R4.2 五个关键源码（统一换行）。这不是编译或过关证明。

1. 在桌面构建执行 `python tests/machine-control/AvZ2Host/cli_smoke.py "D:\path\to\Lawn.exe"`：验证真实游戏协议、主菜单状态和非战斗帧拒绝。该检查只启动和关闭临时测试游戏，不会代打关卡。
2. 在仓库根运行 `dotnet run --project tests/machine-control/Protocol/Protocol.csproj -c Release`、`python tests/machine-control/AvZ2Host/chooser_retry.py`、`python tests/machine-control/AvZ2SourceMap/check.py`。最后一个需要 g++ 或 Windows x64 MSVC 开发环境。
3. 对自己的策略，分别保留输入/输出哈希、编译日志、动作回执和自然终局。到达第 20 波不等于通过；应检查敌人数、永久植物、梯位及同盘下一轮。完整历史测试依赖测试者自备的资源、原件和阵型输入；不随库发布的观测 JSON 不是通用回归的先决条件。
4. R4.2 的一次 Windows 实机候选测试：第 38393 tick 自然结算，活敌和永久损失均为 0，4 梯位保留；第 38892 tick 在同一棋盘进入下一轮。第 3 波 tick 3592 收到冰菇种植确认，第 4 波 tick 3693 观察到 64 个战斗僵尸冻结。平均 **95.498 逻辑 tick/s，不是呈现 FPS**。这是一个输入、一次自然出怪测试，不代表所有脚本/种子，也不代替对自己构建的验收。
5. 普通模式不提供原版 DLL ABI、任意地址读写、后台注入、替代原生冷却或通用回放。某些旧地址/扩展必须明确映射、审查或拒绝；NEXT 使用原生连续坐标，不能假设与原版逐实体同轨。实时抽样可能错过精确时点；离线有界的 `--exact-sync` 用于逐 tick 检查，不是加速游戏。[完整能力边界](v2rt/COMPATIBILITY.zh-CN.md)。

## R54：后台控制与指定出怪（桌面）

普通游戏切到别的窗口不会自动暂停。若需要脚本在失去焦点后继续执行，用 `--background --exact-sync` 启动专用控制会话；窗口可见时继续绘制，隐藏或最小化时继续运行逻辑，但不承诺绘制。游戏不抢回焦点，直接操作游戏会交还控制权。不要把逻辑 tick/s 当作显示帧率。旧的阻塞同步模式已移除。

**不指定出怪时保持自然出怪。** 对于受支持的旧版泳池生存脚本，用 `legacy-runtime/convert_legacy.py --help` 确认该版本的转换参数。需要原脚本的 AVERAGE 类型表时，选择 `--accept-live-exact-roster-port`，按转换报告中列出的宏编译入口与策略；不要同时选择自然出怪映射或私有测试模式。在上面第 2 节的 host 命令上增加：

```text
--background --exact-sync --preview-roster --select-cards --fight-hooks --legacy-exact-roster
```

根据脚本实际需要再启用 `--cobs --cob-cooldown --cob-impacts` 等动作或观测选项。使用尚不存在的独立 `--saves` 路径；该选项不会创建作者的阵型、替你解锁关卡或进入选卡。需要预先准备能进入泳池生存选卡的测试场景。原本不声明出怪的脚本不会改表。场景、票据、所有权或配置不符合条件时应检查错误，不要跳过检查；这不是对任意脚本、模式或地图的通用出怪支持。

在 Windows 实机上，qrmd 原作者经典十二炮的一局验收记录为：20 波共 1,000 个出生顺序与声明表逐项相符；20,332 连续逻辑帧，54 次请求均有回执，53 发炮落地。终局 0 残敌、12 门炮 / 52 株植物 / 12 架梯子保留，同一棋盘进入第 501 轮选卡，进程正常退出。这是该输入的运行证据，不是每次随机局面无损的保证。仓库只含适配器、转换器源码、第一方测试与说明，不附作者脚本、游戏资源或存档。


普通游戏的模型无关 CLI（非训练、与 AvZ 模式互斥）：[中文文字控制台、菜单和 JSONL 用法](../live-ai/README.md)。

### AvZ2 普通掉落物
需要在策略里看当前掉落物时，给 v2rt/host.py 加 `--visible-items`，重新编译 C++ worker。用 `aAliveItemFilter` 或 `AAliveFilter<AItem>` 读取当帧的 `Type()/Abscissa()/Ordinate()/Id()/IsCollected()/IsDisappeared()`。Id 是 NEXT 对象标识，不是原版内存槽；对象或引用不可跨帧使用，不提供写入。只列可见且未收取的普通物，遮雾视野按保守范围过滤；数量超限时报不可用，不把截断列表当全量。
默认每 10 游戏刻尝试一次，先取第一个阳光，没有则取最后一个候选物。可用 `aItemCollector.SetTypeList({1,2,3,4,5,6,17,23})`：依次为银币、金币、钻石、阳光、小阳光、大阳光、普通盆栽礼盒、普通巧克力。这是原版编号，不是 NEXT 枚举值。原版收集器不区分普通品和关卡奖励；此接口刻意不自动收取奖品、不推进界面。旧游戏未声明扩展时，默认只收前六种。普通金币日志中的“配置成功”不代表实际收取；以 `autocollect status` 的原生拾取回执核对。

### 同盘跨轮：指定出怪和选卡一起重登

默认只跑一轮。以 qrmd 的 PE 经典十二炮为例，沿用上面的正式入口与已审查的本地 worker，给 host 增加
`--max-rounds 2 --board-keys --reload-cancel-key Q`，保留 `--fight-hooks --background --exact-sync --legacy-exact-roster --preview-roster --select-cards` 与策略本身所用接口。
`--timeout` 覆盖**全部**轮次，不是每轮的期限。按正常速度、环境留足时间，例如两轮用 `--timeout 1500`。
程序不自动建立阵型，使用专用测试存档、玩家正常进入支持的原生选卡。勿把私有场景开关跟普通模式混用。

脚本自己必须声明 `MAIN_UI_OR_FIGHT_UI` 才会在同盘继续。可显式设 1–20 轮；第一次有效配置后不能扩大预算。
每轮重新登记原来的十张卡及炮序，先读并验证原生计划，核对棋盘、轮次、时间和新选卡票据，每轮只允许一次写入；
已有炮和植物、冷却、真实出怪和伤害仍属于同一棋盘。只有游戏走完第20波并自然进入下一次选卡才可再配置。
退出游戏、掉线、失去输入所有权、错轮或过期票据都不应补发。切到别的窗口不等于失去所有权。Q 是对游戏本身的终止键，不监听其他应用中的按键。

验收两轮应看到两次独立的 roster 原生回读、两次完整战斗/自然结束、同一 boardSession 的连续轮次，并在次轮结束后观测第三次选卡。
`stopped=round-budget` 只是次数已用完，不能替代这条证据。普通无声明脚本不会被悄悄换怪。
**默认行为：** 每次重登用新 C++ worker，自定义全局/static 变量不跨轮保留；qrmd 的 Script 每次自行重建卡组和炮序。不要把该策略的跨关结果外推到依赖全局计数器的任意脚本。

可选：同盘跨轮需要普通 C++ 全局和函数 static 保持时，重新编译 worker 并加 `--persist-rounds`。只在自然结算后继续；原版裸指针不能跨帧读取。见[常驻模式用法、边界与协议回归](../../tests/machine-control/AvZPersistentRounds/README.zh-CN.md)。
