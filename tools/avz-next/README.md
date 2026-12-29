# NEXT AvZ 源码兼容：阶段三历史基线与后续验证

当前构建、转换与运行步骤请从 [AvZ C++ 中文快速入门](QUICKSTART.zh-CN.md) 开始。以下阶段三记录保留作历史对照。

目标是让原 AvZ C++ 源程序不改或少改地驱动 NEXT，并让实时控制器也能合法操作同一游戏。**本版不是完整 AvZ 1 或 AvZ 2 运行环境。** 不给原游戏加载 DLL，不支持原游戏的进程内地址、插件 ABI 或注入。普通游戏不创建控制器；v1 的命令、默认启动和协议前缀不变。本实验只针对桌面 GL/Vulkan。

## 真实资料与结论

|来源|语言和定位|本阶段凭据 / 未通过项|
|---|---|---|
|用户原件 classic12.cpp、PD+ICE2+PSD=1.cpp|AvZ 1 风格的 C++，入口 Script；两者均用预设刷怪、选卡和炮序，后者还用存冰、冰三和小数落点|两份不改源码即可编译和链接，不将原件收进仓库。普通选卡、波次操作、匹配的炮和冰库子集已经实测；**两份仍不能原样整阵运行**：指定出怪、精确改冰时间及原程序隔离等仍受限制；已有有限声明式重复。不支持的功能明确报错，不空操作。|
|[夜间泳池智能无炮](https://github.com/TemporalShards/PvZ-Intelligent-Cobless-script/tree/11217f6d6be5396e361edb6ac92584f47ee06297)|AvZ 2.8.2 / 241030；AScript、ATime/AConnect、协程、逐时刻判断、GetZombieAbscissas 2024‑01‑29；Reisen/mod 可选|阶段三历史基线：7 个函数通过语法检查，另 3 个有缺口，当时没有整阵运行。R4.2 已用固定版本原件，经专用转换器移植后在 Windows 实机完成一次自然 20 波并进入同盘下一轮。这不是原版 DLL/插件 ABI 兼容或任意种子保证；原 TEST 存档回滚、原加速与任意地址读写仍不支持。见[复现入口与实测范围](QUICKSTART.zh-CN.md)。|
|[泳池蟒蛇钟无炮](https://www.bilibili.com/opus/1116098306184839170)（[专栏入口](https://www.bilibili.com/read/cv43147850/)）|作者ココアお姉ちゃん用 **Python 3.9 + pvzscripts**，在 Steam 1.2.0.1096 验证；换到 1051 首波舞王可能不同|有很好的行为验收价值：按阵容判局、管冰和咖啡豆周转、换卡、补阵。不是 AvZ C++ 的编译样例，也不直接导入原作内存读取代码。|
|[从零开始学键控](https://www.bilibili.com/opus/667180206918729730)、[作者入门](https://www.pvz1.com/avz/basic/start.html)、[卡片](https://www.pvz1.com/avz/basic/card.html)、[时序](https://www.pvz1.com/avz/basic/time_rule.html)|作者入门明确针对 AvZ 1 221001。注意“第 n 个卡槽”不等于“编号为 n 的植物”|这是公开语义对照；不伪造 __AVZ_VERSION__。|
|[AvZ](https://github.com/vector-wlc/AsmVsZombies)、[AvZLib](https://github.com/AsmVsZombies/AvZLib)、[AvZScript](https://github.com/qrmd0/AvZScript)|框架、插件与样例是三种不同的兼容面|仅参照用户写法/公开文档独立实现；不打包此外部实现和未经授权的游戏资源。|

## 如何运行支持的 C++ 子集

从仓库根目录，在有 C++17、Python 3 和带用户自备 GL Content 的此分支桌面游戏的机器上：

    c++ -std=c++17 -Itools/avz-next/include tools/avz-next/entry.cpp tools/avz-next/examples/first-wave.cpp -o avz-first
    ./avz-first > example.plan
    python3 tools/avz-next/host.py example.plan /path/to/Lawn /path/to/disposable/saves

MSVC 开发者命令行可用 cl /EHsc /std:c++17 /Itools\avz-next\include tools\avz-next\entry.cpp tools\avz-next\examples\first-wave.cpp /Fe:avz-first.exe，然后在 cmd 下运行 avz-first.exe > example.plan，再用 py -3 启动 host.py。此次未在 Windows 实机运行。不要将源码交给行为未知的构建脚本；**原生 C++ 就是本地程序**。只亲自编译/运行你信任的源码。游戏和 Python 主机只接收有界的数据，不加载或解释 C++。

示例要求给自己留足阳光并选择豌豆射手，保证第三行第二列可种。手动正常进关，不改自然出怪和存档。1-1 第一次进关的教程要求先正常种两株才开始刷第一波，示例不是自动过新手教程的脚本。持久存档由玩家自己选择，测试用新建目录。

- 已实现 Script、SetTime(time,wave)/SetTime(time)、正负 Delay（已有时间基准）、Card(命名植物,row,col)、Card(数字卡槽,row,col)、命名种植列表。相同时刻保持提交顺序；多条下卡不保证整批全成，逐次遵守普通游戏的阳光/地块/卡片冷却。
- 兼容头只承诺已列出的名称/重载；阶段6已支持一个实际原生合法候选列表（Card、card.alternatives）；未知前缀拒绝而不读取隐藏格。按键回调、其他时期协程和插件，不因同名就算支持。
- 时间零点是新波真实刷出后的第一个 update 前边界。已观察波次的非负偏移可跨入下一波。普通生存仅在原生计时已确定时允许负提前量；实时控制器无法追回已经错过的时机，载档中途没有观察到的刷波不猜不补。没有和原版进程逐 tick A/B，不能保证原版全部波次语义。
- 阶段二对普通选卡、默认 TIME 炮列表与冰库已接入原游戏输入；具体范围见下。强制预设出怪、精确改冰激活时间、无条件动态重运行原 C++、屋顶特殊炮时序与插件 ABI 不包含。不支持的已知语句在生成可运行计划前报告缺失，否则不认识的签名直接编译报错。

## 实时控制 v2 与可核实回执

启动标记 -machine-control=stdio-v2，父进程持有标准输入输出。命令是 ASCII 单行，响应为 PVZCTL2 加 JSON；无网络端口。v1 客户端无需升级。以下数字示例不要照抄 epoch/tick，只使用当前快照的值：

- capabilities：声明可用能力与时基；snapshot：在同一次游戏线程读取所有可见植物、僵尸、卡槽、阳光和可拾取物（不会跨页串 tick）；保留普通模式的雾/不可见敌人限制。
- events n：读取编号 n 之后的 epoch/刷波事件，最多保留 64 项；游标太旧返回 resnapshot-required。事件不是所有实体的逐步变更历史。
- nowcard E T maxAge seed row col：根据 epoch E、观察 tick T，在信息仍新鲜时排至下一 tick。maxAge 1..256；轴坐标行列从 1 起。time window 不是操作成功率。
- tickcard E 0 targetTick seed row col：明确绝对 tick；wavecard E wave offset seed row col：相对真实刷波，不能在错过时刻后偷偷补发。0..47 原卡，48..87 模仿者对应普通卡，101..110 表示卡槽 1..10。
- ack id：queued/pending 不是成功；planted 仅在普通游戏卡包记录实际种植后返回。无卡、冷却、遮挡、玩家拖动、非法地形有独立结果；传送带等缺乏同等确认时只报 dispatched-unconfirmed。换关、暂停、回退 tick 会取消旧订单。活动订单最多 256，回执保留最近 256 个。
- v1 加空格再加原 v1 指令：同一连接继续使用老的采集、铲除等输入。返回仍是原 v1 载荷；v1 result 与 v2 ack 为不同编号空间。游戏每 tick 先处理到期 v1 再处理 v2，同一队列内部稳定排序。
- 输入和输出由一个游戏会话的父进程负责；不是把任意 agent 直接变为有系统权限的代码执行器。普通雾中不提供隐藏敌人雷达或修改 RNG 的操作。
- 本版本不保证原生构建可在任意来源脚本上安全运行，不保证高密度全量快照没有 CPU 开销；生产控制系统应限频并加工作负载回归。未开启控制时不创建 v2 对象/线程。

## 可重复验收

单元：dotnet run --project tests/machine-control/Protocol -c Release；
dotnet run --project tests/machine-control/WaveProtocol/Check.csproj -c Release。
实际关卡：建立 Lawn_PCGL Release，根据原 tests/machine-control/BoardSmoke 指南构建同源 UI 驱动，在其游戏输出目录准备玩家自行提供的完整 Content；用示例编译器生成 example.plan，然后：

    python3 tests/machine-control/BoardSmoke/v2.py GAME_OUTPUT /path/to/BoardSmoke.dll /path/to/dotnet example.plan

测试实际点开 1-1、建立临时玩家、收普通掉落并检查阳光、占格、冷却、回执相对波次。真实的作者完整无尽阵、Windows、Android、与原版逐 tick 对齐、AvZ2 第三方插件仍非本阶段验收范围。

阶段二实现与可重复回归见 [PHASE2.md](PHASE2.md)。夜雾泳池的基础合法操作、负时间和隐藏迷雾已实际测试；完整智能无炮、原程序动态重复执行等仍是单独的兼容缺口，不能拿“头文件能编译”替代一整局运行。

对于已经持有的两份指定原件，还可以用 python3 tests/machine-control/WaveProtocol/check_legacy.py 原压缩包.zip 重做编译/链接验收。该检查只读取和核对两份已审阅的源码摘要，不运行链接所得程序，不提取或重新分发原件。

阶段三新增可选的 [AvZ2 实时 C++20 运行器](v2rt/README.zh-CN.md)，与上述 AvZ1 C++17 计划编译器并列；不必替换已有脚本。完整原件依赖与审计命令见 [AVZ2-COVERAGE.md](AVZ2-COVERAGE.md)。

### 默认自动拾取（独立测试支线）
有 `autocollect` 能力的游戏：仅 AvZ 宿主启用默认拾取（间隔 10 游戏 tick，
银币、金币、钻石、阳光、小阳光、大阳光）。普通游戏和普通机器控制旧协议不会自动启用。
AvZ1 使用 221001 公共接口的名字：
`item_collector.stop()`（停）、`start()`（重新开）、`pause()`（暂停）、
`goOn()`（继续暂停的收集器）、`setInterval(10)`（1–3000 游戏 tick）。
在第一次 SetTime 之前声明的配置随计划初始配置送出；有 SetTime 后的调用
会生成 `collectcfg` 波次操作，交游戏线程执行而非由主机猜测波次。
收集器配置必须按 (wave, signedOffset) 非递减声明；倒序声明（即使最终成为
pause/goOn 的空操作）会拒绝。由于不同波的提前量可能与上一波后半段重叠，
配置须避免跨波重叠，不能把编译期的预计算状态当作原版运行时 TickRunner 状态。
脚本有已活动棋盘定时配置时，初始配置先于其注册，防止早到 Stop 被默认值覆盖；
新选卡器预装或无定时配置时仍在注册后启用。
`getStatus()` 在编译计划时只能指示计划所请求的状态，不是正在游戏里的实测状态。
例如从开局禁用并在第一波时恢复：

~~~cpp
void Script() {
    item_collector.stop();
    SetTime(0, 1);
    item_collector.start();
    // ...其余普通操作
}
~~~

游戏线程检查指针/实际命中与忙碌 tick，只走普通拾取路径；不产生额外阳光、货币，
不收关卡奖励和工具，不提前点未能拾取的物品。宿主收到 configured 仅证明配置生效，
实际收取需查看 `autocollect status` 真实点击结果与按类型计数。
宿主正常退出时会尝试禁用；不支持该能力的旧游戏保留既有默认行为，
但显式收集器指令会拒绝而不是假成功。AvZ2 语法见 [说明](v2rt/README.zh-CN.md)。

### 计划操作结束后的只读观察

最后一条计划操作的真实回执不等于关卡结束。如果需要在剩余时间继续普通自动拾取，
CLI 可加 `--observe-after-plan 120`，用最多额外120秒观察同一棋盘，且仍受
`--timeout` 总时间上限约束。它不会补发卡片、炮击、假空操作；棋盘 epoch
或场景发生变化时提前结束观察。这个观察不单凭一次 inactive 断言关卡输赢；
需查看原生结算。

本地可信 Python QA 可调用：

~~~python
def observe(read, receipts, last_snapshot):
    while read.remaining() > 0:
        state = read("snapshot")
        status = read("autocollect", "status")
        # 按自己的真实终局判据结束，勿因暂停误判。
        if state["epoch"] != last_snapshot["epoch"]:
            return
        time.sleep(min(.2, read.remaining()))

receipts, last_snapshot = drive(client, plan, timeout=180, after_plan=observe)
~~~

回调拿到已收齐的业务回执及最后快照；只读访问共用原会话时限。
回调须遵守协作式截止时间（任意本地 Python 代码本身不是沙盒）；
结束、异常和读超时都会进入关闭自动拾取的清理。原 `drive()` 不指定回调时，
仍在最后真实回执后关闭，不会无限等待。

### 有界普通生存重复计划（阶段四）

独立核对 AvZ 221001 正式发行包
[2022_10_01.zip](https://github.com/vector-wlc/AsmVsZombies/blob/master/release/env1/2022_10_01.zip)
的 `inc/avz_time_operation.h`、`src/avz.cpp` 与 `src/avz_memory.cpp`：
原 `OpenMultipleEffective(char close_key='C', int mode=MAIN_UI)` 默认必须离开旧 MainObject 才重入，
仅 `MAIN_UI_OR_FIGHT_UI` 支持同棋盘任意正常退战后再次执行。原 SetZombies 直接改写 1000 槽刷怪表，
还在第10/20波强制旗与蹦极，不可当作普通预览或静默略过。

本版声明式 NEXT-AVZ-PLAN 3 保存 `repeat main` 或 `repeat survival`。
`OpenMultipleEffective()` 与显式 mode0 等到玩家离开旧棋盘、手动进入**同游戏模式的真实新普通生存选卡**；
`OpenMultipleEffective('C', MAIN_UI_OR_FIGHT_UI)` 接受同一棋盘 native 生存轮次严格 +1 的普通换卡。
两者均需宿主 `--max-rounds 1..1000`，并受原 `--timeout` 总时限约束。
不自动从主菜单进入游戏，不自动确认 modal，不处理原版注入式热键；通过 Ctrl+C 停止宿主。
其他取消键或不明 mode 明确拒绝，**重复声明式数据不是重运行任意 C++ 的全局副作用/动态分支**。
旧版 plan1/plan2 格式和 `drive` 单次接口不变，新 API `drive_rounds` 返回每次计划的独立原生操作回执（不等于最终轮次胜利）。
可观察 `roundstate` 的 boardSession 与 native round，并核对首次进入选卡的波号0；普通暂停/失焦导致 epoch
变化但不算换轮。棋盘替换、失败、阶段跳过、已错过的新轮选卡等保守停止。所有操作通过已有
`stage begin/add/arm`、真实 deckpick/deckstart、原生冷却、独立递增 ack id；保持剩余战斗期间脚本的正常自动拾取，原生轮次离开时停用，重登记后按脚本初始设置恢复；
不修改刷怪、时钟、资源、冷却或任何日常游戏路径。普通控制器未启用时没有新扫描。

### Phase 11: explicit natural-roster port (not original SetZombies semantics)

The ordinary SDK still refuses prescribed rosters. A developer explicitly choosing natural-roster compatibility can compile with `-DPVZ_NEXT_NATURAL_ROSTER_PORT`. The resulting plan version 4 contains the declared roster as metadata only. The host also requires `--allow-natural-roster-port`; it never changes the game's roster, reports the actual native street preview and differences, requires a real bound seed chooser, and waits for human warning confirmation rather than dismissing warnings. Plan v1–3 remain unchanged. Natural-roster port uses `boundfire` and `boundrecover`: each waiting operation reserves a visible actual source by ControlId, waits its real native ready state, and terminates on replacement, occlusion, or expiry. It cannot write to timers, make extra cobs, or predict hidden spawns. The exact original 873-byte classic12 C++ file compiles in both modes; in hosts where private namespace isolation is unavailable, the QA harness can read this exact reviewed source with a restricted data-only parser, not execute the original C++ binary. This is not general original C++ runtime compatibility or proof of an original forced-roster strategy's equivalence.
