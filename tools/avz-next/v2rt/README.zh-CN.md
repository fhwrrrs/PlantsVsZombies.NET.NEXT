# AvZ2 实时 C++：在普通对局里观察，再行动

旧 AvZ1 的 C++17 计划入口仍然支持提前把操作排进游戏。这里是新的 C++20 `AScript`：脚本作为独立进程，读到当前棋盘才决定下一步。它使用自有协议，不支持原版插件 ABI，不开启网络端口。

## 第一次实玩

在仓库根目录编译你自己核过的示例，再用主机启动此分支的桌面游戏。需要玩家自备合法的对应 Content 和独立的测试存档目录。原生 C++ 程序以你的系统权限运行，并不因使用这个工具而进入沙盒。

```sh
c++ -std=c++20 -O2 -Itools/avz-next/v2rt/include tools/avz-next/v2rt/entry.cpp tools/avz-next/v2rt/examples/observe.cpp -o observe
python3 tools/avz-next/v2rt/host.py --game /path/to/Lawn --saves /path/to/new-qa-saves --trusted-script ./observe --timeout 300
```

正常进到有向日葵卡的关卡，留50阳光和第三行第一列。示例只下卡一次，拿到游戏真实的 planted 回执才结束。它不会替你发阳光、绕过教程或解锁卡槽。普通直接启动游戏不会开启控制器。Linux 软件 GL 有真局证据；本阶段没有 Windows 或 Vulkan 实机验证。

## 和原版不同在哪里

- `AScript()` 注册；`AConnect(条件,操作)` 在**新的完整观察帧**才评估，并非注册时执行。条件不消失会重复触发；只想下一张卡，就留存请求号或停止句柄。
- `AConnect(ATime(w,t),操作)` 只有观察到准确波次时刻才执行，错过就记入 `AvZNext::MissedTimes()`，不延后一帧冒充成功。绝对时刻和相对延时是不同的语义：`co_await 12` 是至少12个游戏 tick 后第一个能观察的时机，不保证恰好12。
- `ACoroutine/ACoLaunch` 使用 C++20 协程。卡/植物/可见僵尸均为当前帧视图，请勿跨帧保存指针。动作行列从1起，实体 Row/Col 和卡包索引从0起。雾中的僵尸过滤明确报“不可观察”，不是“场上没有僵尸”。
- `ACard`、`AShovel` 是异步的。用 `AvZNext::LastRequestId()` 保存编号，稍后查 `AvZNext::Ack(id)`。不返回可写 APlant 指针；收到 queued 或显示卡片冷却都不等于真的种下。要求铲除指定植物时不能误铲别的植物。
- 默认每25毫秒轮询，不保证每个10毫秒游戏 tick 都能看到。指令从下一合法游戏 tick 起执行，信息超过32 tick 或换局会拒绝；不会追补漏帧。首份全量，后续差量，同 tick 可复用，不对超过上限的局部快照做判断。不据此声称大场景 CPU、FPS 没有损失。
- 普通模式不向脚本提供指定刷怪、改冷却、读隐藏对象、变速、跨进程内存或强制激活。原件的版本、插件、实际源码验证分别见[覆盖矩阵](../AVZ2-COVERAGE.md)。

## 只复验决策，不动游戏

在启动命令后加 `--record /new/path/match.jsonl`；必须是新文件。会话正常结束后，用同一可信脚本做离线决策对照：

```sh
python3 tools/avz-next/v2rt/research_replay.py /new/path/match.jsonl --trusted-script ./observe
```

只对照实际送给脚本的可见输入和它返回的动作，能定位第一处分歧；不启动游戏，不改存档，也不说明重现了 RNG、隐藏对象或完整游戏状态。文件摘要只用于检测意外损坏。

## 复测

- `dotnet run -c Release --project tests/machine-control/VisibleFrame/VisibleFrame.csproj`：缓存、可见性、完整性、增量。
- `python3 tests/machine-control/AvZ2Host/check.py`、`python3 tests/machine-control/AvZ2Sdk/test_runtime.py`、`python3 tests/machine-control/AvZ2Replay/check.py`：主机、真实 C++ 协程的受控帧测试和离线决策。
- `python3 tests/machine-control/AvZ2Live/check.py GAME_OUTPUT POOL_SMOKE_DLL DOTNET`：真实游戏上的白天泳池、夜雾短程；可另加 `--case coroutine`。新建隔离存档，日间是预置棋盘；不是作者智能无炮整阵。

## 自动拾取
在支持 `autocollect` 的 NEXT 中，AvZ 宿主在首个完整战斗观察帧处理完
脚本的初始声明及普通动作后，默认开启阳光和三种普通钱币的合法拾取。
使用历史 241030 公共接口的名称：
`aItemCollector.Stop()`（停止）、`Start()`（重新开）、
`Pause()`（暂停）、`GoOn()`（仅恢复暂停）、`SetInterval(n)`（1–3000 tick）、
`SetTypeList({4,5,6})`（只收阳光、小阳光、大阳光）。
类型1–6依原版：银币、金币、钻石、阳光、小阳光、大阳光；其他类型不受支持。
例如：

~~~cpp
void AScript() {
    aItemCollector.Stop(); // 整局默认关闭，不会抢先启用
    // 在真实观察 callback 内如需恢复，可调用 aItemCollector.Start()
}
~~~

同一观察帧的多次配置以最后状态合并为一个命令；显式关闭优先派发，启用在普通
请求登记后派发。它不等价于原版进程内精确逐 tick callback。
`configured` 是服务端真实同步配置回执，不表示已经收取物品；
`observedTick=-1` 表示未声明某个拾取 tick。真实余额/物品拾取以游戏
`autocollect status` 为准，宿主退出会尝试关闭。
普通直接启动不启用收集器；旧游戏缺乏能力时保留原来的默认行为，
但显式请求会明确拒绝。不会收取关卡奖励、卡片或工具。

## 从选卡预览按出怪类型选择策略（实验性）

泳池/雾夜无尽可选 `--preview-roster`。宿主等待真正的选卡画面，只读取
街道预览僵尸种类，再启动可信 C++ 的 AScript；玩家照常选卡开战。
首个活动战斗帧前，宿主核验仍是该棋盘、该轮、尚未开始刷怪。
代码例如：

~~~cpp
void AScript() {
    auto types = AGetZombieTypeList();
    bool red = types[AGIGA_GARGANTUAR];
    bool white = types[AGARGANTUAR];
    // 此处依据普通预览选择战术；依然手动完成正常选卡
}
~~~

`AvZNext::PreviewZombieType(type)` 返回 `std::optional<bool>`，未知值没有
内容；`AGetZombieTypeList()[type]` 遇到未知类型直接报错，绝不当作没出。
原版接口是能够修改隐含出怪表的 bool*，NEXT 不提供指针或修改权限。
普通预览与原版隐藏允许表未必相同，尤其允许但未进入正常预览的种类；
不提供未来哪一波出现、出现数量、隐雾中的实体或位置。
旗帜、雪人、雪橇、泳池装饰鸭子以及无法确定的召唤型缺席均为未知。
目前仅适配真实泳池/雾夜无尽标准选卡器，不能对中途加入的战斗补推测。
已知类型的常见索引用法可迁移 FE 分局判断，但不意味着原完整脚本兼容。
不开该选项则不扫描/读取预览，旧客户端协议不变。本阶段启动预览与离线
录制重放尚未组合，不支持同时使用 `--record`。

### 显式允许脚本自动选卡

在原生泳池/雾夜无尽选卡器启动的同一会话，可同时指定
`--preview-roster --select-cards`，再由可信脚本在 AScript 注册阶段
声明全套合法卡组，例如九槽：

~~~cpp
void AScript() {
    ASelectCards({APUFF_SHROOM, ASUN_SHROOM, AICE_SHROOM, ALILY_PAD,
                  ABLOVER, AFUME_SHROOM, APLANTERN, APUMPKIN, AWALL_NUT}, 1);
    // 后续普通操作使用 AConnect 注册
}
~~~

支持 241030 的 `vector<int>` / `initializer_list<int>` 两种参数形式，
默认间隔17。只支持完整卡组，与真实卡槽数（最多10）相等；重复卡、
多张模仿者、未购买或不可选卡、需要移除原有锁定卡都会拒绝。
间隔1–3000是主机最小择卡节奏，不承诺原进程的精确每cs时刻，
并须等真实卡片动画完成。0极速跳过、空列表或未填满卡位的随机选卡、
战斗中重新选卡不支持。普通警告/弹窗由真人处理，宿主不会绕过或
猜测选项。真正 Play 前和首个活动帧均核对实际卡组；预览棋盘变化
立即拒绝，不会在另一棋盘上继续选择。不开 `--select-cards` 就不会
自动点击选卡器。原 FE 完整脚本及其 TEST 模式（interval0等）仍不兼容。

### 本地实用接口（不修改游戏）

已支持 FE 常用的 `aRandom.Choice(候选列表)`、`SetSeed`（仅脚本进程自己的
随机数，不接触游戏 RNG）、`ALogger<AConsole>`、`AGetInternalLogger()`/
`ASetInternalLogger` 与 `SetLevel`；日志仅向宿主 stderr 输出。
`Debug("N {}", grid)` 和普通 `{}` 占位、转义大括号可用；不支持复杂格式、
文件日志/游戏 GUI、Windows 控制台功能。每条日志最多512字节，本进程共1024条
且不超过256KiB，超出抑制，避免大量日志破坏控制协议或阻塞游戏。
随机默认种子为可重复的 NEXT 本地种子，与原版随机序列不保证相同；可显式设种。
`AOperation`/`APredication`、`AGrid -> APosition` 与 `AGetCardIndex`/
`AGetCardPtr` 名称别名也可用；卡指针只是当前已观察的只读快照（const），
不是原版内存指针。雾区 `AIsZombieExist` 仍会明确拒绝未知，不假装无敌人。

### 第五阶段：按需真实可见观测与多扩展组合

在原有桌面 stdio-v2 基础上，选择需要的脚本宿主开关；未启用控制器时
不会扫描任何新增表，游戏规则、保存、随机数及常规输入不变。

- `--plant-reject`：原版 `AAsm::GetPlantRejectType(type,row,col)` 的基类卡
  编号与 0 基坐标。返回 241030 的 0–13，走当前游戏的原生只读种植判定。
  仅对已选卡和完全可见格公开；模仿者传基类卡类型。未获取或遮挡返回
  NEXT 特有的 `AAsm::UNAVAILABLE=-1`，不是合法种植。仍以正常点击 ACK
  为准，判定不代表已完成种植，也不承诺未来格子状态。
- `--grid-cooldown`：`AvZNext::PublicGridCooldown(AGrid)`（或 1 基行列）
  返回 `optional<ObservedGridCooldown>`，实测冰道、核坑倒计时及
  `Remaining()` 最大值。未知为空，不当作零；冰道和核坑仅限完全可见格。
  这给 FE 的 `cresc::GridCD` 提供了安全迁移方式，不模拟 MVal 原始指针。
- `--zombie-state`：已观察僵尸的 `Ordinate`、`State`（显式原版96阶段映射）、
  `IsHammering`、`StateCountdown`（仅已开始的小丑开盒）及
  `AnimationPtr()->CirculationRate()`（仅当前可见开盒/砸击动作的真实动画速率）。
  后者是值代理，跨帧陈旧代理拒绝；无数据时报错，不使用推定数值。
- `--zombie-geometry`：原版命名只读局部矩形
  `AttackAbscissa`、`BulletAbscissa`、`HurtWidth`，另有 `AttackWidth`、
  `HasHorizontalGeometry` 和当前真实世界矩形 `EffectiveAttackLeft/Width`、
  `EffectiveHurtLeft/Width`；不修改原本的碰撞缓存，不支持 MRef/原始对象写入。

四选项单独开启对应 READY9/10/11/12；多个组合 READY13；与真实预览启动组合
READY14，预览且自动选卡 READY15。组合宿主只消费实际选定的扩展，保留
READY1–8 原协议。固定扩展顺序 ITEMS, SEEDCD, ZDETAIL, ZSTATE, ZGEOM,
REJECT, GRIDCD, END；没有请求的扩展不发送。录制重放支持一般战斗的扩展组合，
不支持带启动预览的录制。雾夜隐藏僵尸仍严格拒绝读取，不伪造无敌人数据。
原版 raw MRef/MVal、x86 注入、私有预测库和原版整份 FE 策略尚未兼容。

### 第六阶段：更多原版调用、可见健康值与事件

- `ACard(type,{grid...})`、`ACard(slot,vector<AGrid/APosition>)` 通过单个真正
  的原生 `card.alternatives` 请求支持有序候选，最多24个不同整格，前缀确定
  非法才跳过、未知则拒绝。实际原生回执仍为 planted/no-legal-alternative/
  alternative-unavailable 等，未伪造返回同步 APlant*。
  `ACard(vector<ACardName>)` 及按原版顺序多卡的常见重载同样支持；
  多卡每张卡产生独立回执，不能保证原版阻塞式精确调用，不提供事务回滚。
- 为合法 FE 源码迁移新增独立 `#include <avz_fe_grid.h>`，其
  `cresc::GridCD/DoomCD/IceTrailCD` 仅使用实际已知可见格数据，未知返回
  INT_MAX 拒绝假零，整行冰道读值仍有限。原版依赖 MVal 的实现不能同时包含；
  这一适配不是原版内存布局模拟。经固定 hash 审核的原 UseCard、Plantable、
  Judge::IsExistAsh 完整三个函数已链接并在真泳池执行，无第三方整程序执行。
- 支持原版 timed bool-returning `AConnect(ATime,predicate)` 持续观察直到
  false（仍必须先确切观察到所登记波次时刻，错过明确记为 miss）。
  `ATickRunner` 可持有局部协程并受 Pause/GoOn/Stop/析构管理。实际每个
  已观察新帧，而不是原进程每游戏 tick 回调。详见 AVZ2-EVENTS.md。
- 新显式 `--entity-health` 提供 `APlant::HpMax`、
  `AZombie::OneHp/TwoHp` 的已观察真实值；从旧帧或未知饰品状态读取明确
  报错，不假装0。仅已观察实体，继续不公开雾中敌人或私有对象数据。
  单项 READY16、多扩展 READY17、预览 READY18、预览自动选卡 READY19。
  新 ENTITYHP 表在旧扩展之后、END 前；旧 READY1–15 不变。
- 控制 stdout 每条响应主动另起行，兼容原生诊断可能没有换行的情况；
  客户端严格前缀解析不放宽，普通游戏未启用控制时无影响。

`AStateHook` 完整生命周期、原版全脚本、热键/窗口句柄、私有预测库及
原版内存修改仍未承诺兼容。此阶段清楚区分原始源码调用编译、可执行子集、
原生真实局与仅单元模拟验证。

### 第七阶段：真实战斗边界、原版脚本入口和原生精确预排

`--fight-hooks` 是明确选择的独立生命周期模式。不启用时旧 READY1–19
及旧 FRAME/OP/END 流均不改变；有状态钩的脚本拒绝不支持的旧宿主。
支持 `AStateHook`、`AOrderedStateHook<N>`、`AOnBeforeScript`、
`AOnAfterScript`、`AOnEnterFight`、`AOnExitFight`、`AOnBeforeTick`
和 `AOnAfterTick`。小 priority 先执行，同值按实际登记顺序；初始化后不
允许动态新增钩子。常规进入仅在首个完整 active FRAME 与原生 roundstate
身份、epoch 匹配后执行，不能声称这是原引擎的第一游戏 tick。
退出只根据原生关卡完成、败北、同板生存换轮或棋盘离开确认，不从失焦、
暂停、断线或本地 RequestStop 推断。宿主先收齐终态原生回执，再发送
EXIT；不提供旧帧冒充当前状态。停止的 runner/协程释放后调用 ExitFight，
仅供本地清理与真实 ACK 检查（`AvZNext::ObservedFightExitReason()`）。
暂只绑定一场，换轮后返回，不跨棋盘复用旧回调；暂停引起的 epoch 中断
仍严格停止，不声称可暂停后继续。同一 tick 不重放。暂不支持 lifecycle
录带，CLI 对 `--record --fight-hooks` 明确拒绝。

要在 AScript 中使用原版 `AWaitForFight()`，可额外选择
`--active-script --fight-hooks`，且不同时使用预览/自动选卡选项。
此模式在已验证完整活动战斗帧后才调用 AScript，等待已经由宿主完成，
协程可按原本含义立即启动并等到实际观测到的后续 tick；默认预先登记模式
对 AWaitForFight 抛出错误。active-script 中 BeforeScript/AScript/
AfterScript 随后 EnterFight，不能模拟原版任意注入状态或同步切换 UI。
仍不支持原版 AOnAfterInject、AOnBeforeExit 和所有任意帧回调/热键。

对于真正已知的未来普通种卡操作，可在活动帧使用
`AvZNext::ScheduleCard(ATime(wave,cs), type, row, integer_col)`。
返回本地请求 ID，宿主将它提交到既有原生 waveop 队列；正时间在真实波
锚点+偏移，负时间仅在原生已承诺下一波倒计时恰好匹配时执行，过期
显式失败。只有 actual ACK 才证明落子，不绕阳光、选卡、冷却或命中规则。
普通 AConnect 的任意 C++ 回调仍在实际观察帧运行，丢 tick 仍报告错过，
并不等价于进程内精确时钟。

`aAliveSeedFilter`、原版僵尸简称、`__AMoveToTop` 及
`SeedArray()+index` 的普通公开源码形式可用。后一接口返回拥有的
有界 seed 值快照，箭头只读取该值，不是旧 ABI 游戏内存指针；
不存在卡槽拒绝越界。旧原版完整高级 Processor 依赖的 MRef/MVal
、预测、硬地址、SetZombies 强制出怪、ice3 私有时序、完整炮管理器等
未伪造兼容。详见 `tests/machine-control/AvZ2FightHooks` 的严格测试。

### 第八阶段：原版 ACobManager 普通输入子集

启动时加 `--cobs`，与旧 READY1–19 独立协商。仅当前帧真实可见的自有玉米炮提供
readiness，雾区遮住任一炮格时状态未知。使用 `SetList`、`AutoSetList`（默认首次可见帧
收集）、`TIME/SPACE/PRIORITY`、`SetNext`、`Skip`、`MoveToListTop/Bottom`、
`Fire`、`RawFire`、`RecoverFire` 单/多目标和 `GetUsableList/Ptr`。
Fire 返回本地已派发炮序索引，不是原版同步发炮成功回执，必须检查
`AvZNext::Ack(AvZNext::LastRequestId())`；同帧保留防止重复选炮。
RecoverFire 有可用炮时立即普通点击，否则仅能对明确选择的一门冷却炮进行原生
等待（SPACE 或只有一门候选），不能猜两门冷却炮何者先好。
不同独立源格的 rawrecover 可以并行等待；旧 list recover 仍拒绝无法确定的竞争。
`AvZNext::ScheduleRawFire(ATime(wave,cs),sr,sc,tr,tc)` 为 NEXT 显式精确原生调度，
只对已观察炮源，负时间必须有原生承诺倒计时；不是任意 AConnect lambda 的每 cs 执行。

`GetRecoverList` 仅就绪明确为 0、消失 INT_MIN；未知冷却或已派发保留用 -1，
不代表原版精确冷却/锁定，依赖该值做算术的原脚本不能视为兼容。
`GetRecoverPtr` 在多门冷却炮且无可用炮时返回空，绝不虚构最早冷却。
屋顶飞行修正、FixLatest、自动 Plant、私有预测、强制出怪仍不实现。
原版教程源码只作为临时验证输入，不随本项目分发。普通游戏不使用此控制入口。

原版 `ASetZombies` 两种模式可链接但调用时明确终止，禁止人为改出怪列表或假装已生效。
移植者须自己判断策略能否用自然出怪，显式改为 `AvZNext::RequireNaturalRoster({..})`；
仅检查原生街道预览中声明的必要类型，不保证将来的数量、分布或波次。第八阶段可原样编译
官方完整经典十二炮 Connect 脚本，但该原文仍因强制出怪而不能运行。

原版 `ACoroutine ACoScript()` 的源码入口也可编译链接；NEXT 在首次活跃观察时启动
协程，不能据此宣称原版协程初始化阶段的选卡或强制出怪语义兼容。

### 第九阶段：可见炮冷却与原版查询

在 `--cobs` 之外显式加 `--cob-cooldown`。独立协商 `COBCD 1`，既有 COBS 1 / READY1–19 不变。
普通 game 路径及未请求此查询的控制帧不执行额外动画计算。原生根据自身可见炮当前
Arming/Loading/Firing 状态、实际装填/射击动画帧、原生浮点递增与计数器顺序推导到 Ready
剩余的游戏 update ticks。没有修改任何计数器，没有用原版固定 CD 常数替代当前帧。
这个值以该炮继续生存、未悬空、正常更新推进为条件；遮挡、暂停、对象消失或无效动画时
不能假造预测。已观察的 ready 为0、不可确定为-1、无对应炮为INT_MIN。
`AGetCobRecoverTime(APlant*)` / `AGetCobRecoverTime(int)` 的 index 指当前 NEXT 快照而非原版
裸内存索引；借用指针仅当前回调有效。不能保存到另一帧，更不能写引擎内存。

`GetRecoverList` 按当前真实剩余值升序、同值稳定排序；没有源炮是 INT_MIN，已局部保留的
炮为 nullptr/-1。 `GetRecoverPtr` 和多个冷却炮的 `RecoverFire` 可选预计最早可用源炮，
再以真实 ControlId 等待实际原生 Ready；存在未确定时间的多个候选时拒绝猜测。
新增原版常见 logger `#` 简单占位及 `APlant*` 当前快照身份标签，不输出原生或本机地址。
原有 `{}` 简单格式继续支持。日志不提供任意对象裸指针格式化。

第九阶段未承诺屋顶落点修正、铲种炮自动事务、原版完整 Processor、私有预测或强制修改出怪。
原版策略若要求 ACard 同步返回植物指针，仍应改用 NEXT 实际 ACK/下一观察帧确认。

### 第十阶段：真实屋顶时序与补炮

`--cobs --cob-cooldown --cob-repair` 显式协商当前选中卡价格，普通游戏不执行新增观测。
屋顶 `RoofFire`、`RawRoofFire`、`RecoverRoofFire` 以原版公开 387cs 空落点目标为准；NEXT 原生空落点飞行含射击动画为 376cs，因此精确调度在当前观察时钟 +11。真实碰撞可先发生，原生弹道不改变；暂停、对象被替换、目标不可见或错过承诺时钟会明确拒绝。绝对 tick 调度仅接受绑定原生 ControlId 的炮操作，不能任意改变游戏时钟。

`FixLatest` 在实际原生发炮成功并且弹已释放后，才允许确认同一 ControlId 并通过普通铲子输入移除炮，且在此前检查可见预算、完整选卡和合法支持物。`Plant` 在可见空格使用正常卡牌，支持确实需要的荷叶/花盆、玉米投手、模仿者和升级；等待真实卡冷却、真实模仿转化及原生 ACK，不能改冷却或补充阳光。两者共享本地预约和 12000 游戏 tick 界限。`AvZNext::CobRepairFor(row,col)` 返回明确的状态、原因、真实请求与新对象 ID；已种成不表示立即进入 Ready。

屋顶仅明确支持普通屋顶场景，非 Boss 特例。不可将 `RoofFire` 的空落点时序当作每次碰撞的必然落点时钟；原版任意内存访问、强制出怪、未来预测及私有 Processor 行为仍不支持。完整官方屋顶十炮原文严格 C++23 编译链接通过，执行入口明确拒绝强制出怪；用户两份完整原版 AvZ1 原文 C++17 编译链接通过，但尚不能将完整运行计为兼容。

### 第十二阶段：显式离线QA逐tick同步

正常 stdio-v2 的轮询帧仍保持原样，不假装任意回调一定命中每一cs。可信本地 C++ 脚本可明确选择宿主 `--exact-sync`：原生在游戏的真实 pre-update 时钟暂时等待宿主读取该tick公开帧、执行合法普通输入，再放行本次原生更新。`AConnect` 的正/负时间和连续回调因此可在真实tick精确执行；原生 ACK 标记该时刻，下一公开帧确认植物实体。不能读取未来、写逻辑时钟、改变炮弹物理或越过卡牌冷却；未启用控制器的游戏没有此路径。精确租约默认使用协作逐刻：脚本与原生主线程通过短回调交接，已提交的棋盘按约60Hz绘制，不读画半提交状态。默认目标1倍（每个实际原生tick间隔至少10ms）；这是速度上限，不是显示FPS承诺。不能承诺所有依赖实时音频/系统时间的运行与实时模式逐位一致。

每个持有tick硬上限2秒/96个请求，每次会话120000个活跃update；父进程断开、超时、活动epoch切换或上限触发会自动停止持有，让游戏继续，并使宿主后续同步指令拒绝。每次命令绑定真实epoch和tick；旧帧、非法命令不执行。宿主每帧核对原生 lease 持有状态，`sync advance <epoch> <tick> <paceMilli>` 仅允许放行当前真实更新；不会调用额外游戏模拟步。每次精确会话先核对 `sync pacing` 的 `cooperative-v2` 能力（1000=1倍，50～10000=0.05～10倍）。旧阻塞同步及其 cap4 回退已删除，旧环境变量 `PVZ_EXACT_1X_PRESENT`/`PVZ_EXACT_COOPERATIVE_1X` 无效；旧四词 advance 明确报 `sync-explicit-pace-required`。必须成对升级游戏与Python宿主，避免旧宿主误报快进；C++脚本API/转换器不需改写。新版宿主连接旧游戏会在启动worker和占用租约前拒绝；不要用旧宿主连接新版游戏：旧宿主仍可能在首次旧放行失败前合法发出同刻输入，不能把其失败理解为所有先前动作均撤销。以 `--max-frames` 显式限制脚本工作量。选择卡组时可在正常Play以前预备同步租约。

### 第十三阶段：AvZ2明确自然阵容和原版精细目标

默认 `ASetZombies` 两种原版模式仍终止。仅当可信脚本明确编译 `-DPVZ_NEXT_NATURAL_ROSTER_PORT` 且宿主同时提供 `--allow-natural-roster-port --preview-roster --select-cards` 时，才能把声明当成元数据；不改变原生刷怪列表、模式或随机分布。宿主始终向使用者输出真实街边预览差异，包括声明中缺失、不确定与自然额外类型。实际选卡同票据绑定、原生警告等待普通UI明确确认、首个活跃帧验证实际卡组；可与 `--exact-sync` 组合。在同一原生普通屋顶无尽选择器中也允许公开街边预览；仍不读取内部刷怪槽。

`ACobManager` 浮点目标不再先把列数粗略舍入为百分位，而先采用原版公开横向逻辑像素约定，再选择可以产生同一像素的现有协议值。保留原生屏幕比例/取整量化、普通两次点击及实际炮弹偏移/碰撞。原版 8.8625/7.625 的逻辑目标分别709/610，不保证不同真实屏幕比例下弹道实际横坐标完全一致。没有修改炮弹物理。

完整官方经典十二炮Connect、屋顶十炮原文显式Port严格C++23编译链接通过；不执行外部二进制。实际真屋顶由独立自写可信C++源验证元数据、卡组、精细目标、真实ACK与落点；不能将此证据冒称整个原版脚本的运行或通关。

### 第十四阶段：普通植物修补和存冰

详见 [R57 普通存冰、补修同帧协调与 `--seed-cost` 用法](R57-ORDINARY-MAINTENANCE.zh-CN.md)。

`APlantFixer`、`AIceFiller` 采用独立 C++20/23 RAII runner，当前公开植物、实际选卡、可支付性及原生 `--plant-reject` 观测。支持 Start/Stop/Pause/GoOn、列表管理、修补HP阈值、存冰顺序/临时位置、指定咖啡位或反向默认优先顺序。`Status()` 为值副本，明确请求、实际ACK和完成状态；停止只停止新动作，不撤销已被原生接收的指令。冰填充ACK表示实际种卡被游戏接受，不等于已变形或可唤醒；真实睡眠冰观察后才可Coffee。咖啡 `coffeeid` 绑定真实ControlId、植物类型、所在格及合法睡眠状态，由原生再次判定；过期身份、已唤醒/遮挡均拒绝。

修补不通过铲除制造可种植条件：已有且低于阈值的坚果/高坚果/南瓜等仅在原生已购买急救特性和 `PlantReject` 允许时正常重种，其他植物若无法合法直接修复则保留，空格可按正常种卡补植；不伪装原版允许强制铲除的行为。观察实际ACK、后续实际HP和实体才报告完成；无足够阳光或卡冷却不动作。此有意限定的合法兼容子集并非所有原版 `APlantFixer` 替换策略（例如仍活着的受损大蒜不能直接急救）。不实现 `ice3` 私有计时、预测未来刷怪、改HP、即时冷却或免费种植。

### 第十五阶段：Processor 公共当前几何与关卡判断

显式 `--plant-geometry --zombie-geometry` 可取得**当前真实可见**植物 `GetPlantRect` 防御横矩形及僵尸原生横向攻击矩形；普通帧不计算植物矩形。以 `AvZNext::CurrentAttackOverlap(zombieId, plantId)` 返回当前横向有符号重合、是否同行、原生最小重合阈值（普通20，Digger5）；可见实体不存在、未协商、雾遮挡则 unknown。这只评估水平几何条件，绝不保证原生选中攻击对象或未来时刻会攻击。无写内存和未来预测。

`ClassifyPublicPreview`/`ClassifyPublicRoster` 是基于原生街边三态信息、无法确定不猜的五类关卡分类（慢/变/纯白/快/急）；枚举未知的逻辑可能性仅用于保守判别，不看未刷出僵尸的内部数据。`CurrentVisibleGigaHpByRow` 和 `CurrentVisibleGigaPeakRow` 仅当前可见红眼总HP，雾等未知为空；无目标不会访问空数组。使用ID/返回值，不保留跨帧原生裸指针。

三段外部Processor原件的公开方法只进行精确字节语法检查。原版私有 `MRef/MVal`、预测 `GetZombieAbscissas` 扩展和完整Processor尚不能原样运行；无伪造这些接口。对比实机原生函数 `GetRectOverlap` 的公开当前矩形只作真实当前几何，非未来撞击时间。

### 原版 ASetReloadMode（有限正常关卡重载）

`--fight-hooks --max-rounds N`（1–20）为显式选择，整趟仍受
`--timeout` 限制。脚本在注册阶段调用
`ASetReloadMode(AReloadMode::MAIN_UI_OR_FIGHT_UI)` 可以在同一棋盘
**正常结束一轮、进入下一轮选卡界面**时重新启动一个 C++ 进程；
`MAIN_UI` 只接受不同棋盘的正常选卡界面，`NONE` 不重载。
没有宿主协商时，非 NONE 明确失败。不将暂停、焦点变化或普通协议
epoch 误判为新关卡，不自动复活、不强制跳波，不修改游戏的随机序列。
有界模式只支持正常选卡可确认的关卡，不宣称覆盖冒险模式自动重开等
原版全部重载行为。每次 C++ 进程有新的静态变量；其原版 DLL
跨场景持久化状态不自动保留。选卡需玩家正常操作，或使用明确支持的
原生预览/选卡功能。与 `--active-script`、离线录制不兼容。

### 可见植物坐标、数组与分层铲除

- `AGetMainObject()->Wave()` 是当前已发布的原生波次；不猜下一波。
- `PlantArray()` 返回当前可见行序的拥有所有权的快照。其下标与**同一帧**
  `AGetPlantIndex/Indices` 一致，越界抛异常；不是原版内存数组指针或写入接口。
- `--plant-position`（包含 `--plant-geometry`）请求可见植物真实原生 X/Y。
  `APlant::Abscissa/Ordinate` 返回游戏逻辑坐标，未知抛异常，可先读
  `ObservedPosition()`。旧版几何 wire 字段不变，额外的 PPOS 独立协商。
  雾区/遮挡不猜测值。
- `AShovel(row,col,true)` 只接受原生工具命中的本格南瓜层；
  `false` 为原生格中心普通铲。显式南瓜目标可尝试格中心附近的有限环形坐标，
  每次真实点击前重验同一植物身份，不能直接删除植物。普通中心或环形
  没有目标就明确拒绝，不能忽略失败；旧版游戏需更新才支持环形目标。

### 格坐标与旧脚本保留种子指针

- `--grid-centers` 显式请求当前原生棋盘逻辑格中心，额外原生采样仅在
  该扩展开启时进行；浮点列在相邻真实中心做横向插值，纵坐标取最近格
  （屋顶高差保留）。`AGridToCoordinate(row,col)` 与输出引用重载均使用
  NEXT 当前坐标，和原版硬编码800坐标不保证数值相同。支持行有效且列
  1–9；无数据、迷雾遮挡、越界明确拒绝。
- `ASeed* s=AGetMainObject()->SeedArray()+index` 允许原版脚本在
  EnterFight 中取得并保留种子视图。其内存为 SDK 进程独有的 RAII
  对象，按槽绑定原生可见卡身份，每次读重查当前帧，跨tick读最新公开
  冷却而非冻结副本。消失、替换、回调外读、过期数组偏移转换、通过
  借用指针直接赋值均明确拒绝。该指针不是游戏进程内存或可写卡对象，
  不能在新的工作进程中使用。普通 auto/值复制保持独立观察快照。

### 真正的可选脚本 HUD（APainter）

`--script-hud` 允许可信本地脚本在正常战斗中使用
`AArgb`、`APainter::SetTextColor/SetRectColor`、`Draw(AText/ARect,duration)`
并经真实游戏 Graphics 渲染；默认关闭，不属于普通游戏调试画面。
每帧16个、总128个、文本80 UTF-8字节、有效期1–3000 tick，过期/无效
观察明确拒绝；离开战斗、断开或关闭时清除。只增加显示，不修改
游戏行为、随机序列或原生输入。英文优先原生游戏字体；缺字时仅从固定
系统字体位置尝试 CJK 字体，字体集合内存提取单字面，不联网、不读脚本
传入的文件路径、不把系统字体加入包。字形或字体不可用时拒绝绘制；
不会假报绘制成功。此版本不支持自定义字体路径、字体大小/光标命令。
不支持离线录制 HUD；慢于可确认的当前观察会拒绝过期显示，而非给出错误
危险提示。

`AvZNext::CurrentVisibleGiantHammerRate(id)` 返回当前可见白/红眼巨人
正在锤击时的原生动画归一化进度（可选值），缺失、非锤击、遮挡或
已失效观察均未知。不会预测剩余时间、攻击命中或读取原版私有地址。
用于显式迁移旧脚本中动画指针读取；不要把未知当作0或安全。

### AvZ 2 DSL 时间轴和简写（阶段21）

独立 `<dsl/main.h>` / `<dsl/shorthand.h>` 兼容常用公开语法：
`ATimeline`、`At`、`OnWave`、`Do`、`CoDo`、`+`/`&`/`|`、
`_cs`、`_wave`、`_1`…`_20`、波次范围与相位，以及回调内 `now`。
用当前已经观测的原生时钟和既有精确同步宿主；不猜测未来波次，不改游戏推进速度。
`Card/Shovel` 为普通选卡/铲除；`P/PP/D/DD` 为名义炮击时序（平地空目标
实际验证376cs，屋顶仍相应补偿；提前与实体相撞可能自然提前落地）。`A/J/W`
仅按原版名义提前量请求普通樱桃/辣椒/窝瓜，不改变原生引爆/攻击时钟，
其实际起爆/攻击时刻尚未单独验证。`N/I` 和强制激活时间当前不提供。
`Trig()` 默认显式拒绝，只有编译 `PVZ_NEXT_VERIFY_DSL_TRIG` 才可作为实际相邻
波次时钟断言；`Trig(true)` 永远拒绝。风格范围字面量只提供已文档化的
`_1`…`_20` 与 `AWave`，不承诺整个原版 DSL。

`ASelectCards("IINAW LPccc")` 解析明确卡序，普通原生选卡器执行，非法字串拒绝。
中文 `ASetZombies("普杆舞车豚 丑气矿篮偷 红")` 仍须明确自然阵容端口，
仅报告自然阵容差异，不强制出怪。已有测试验证真实原生夜雾十选卡，
然后按原生 tick 1 种下小喷菇。第三方原版脚本语法审计不是完整运行证明。

阶段22增加 `I(row,col[,tryImitator])`、`N(row,col[,tryImitator])`、
`N(vector<APosition>[,tryImitator])` 与 `I(AIceFiller&)` 的显式普通
游戏迁移。必须定义 `PVZ_NEXT_NATIVE_MUSHROOM_TIMING`，宿主需开启
`--plant-reject --exact-sync`。默认运行明确拒绝；原版强制植物激活时间
不予伪装。普通昼间先种菇、下一原生观测 tick 确认后对同 ID 咖啡；
夜间普通种菇。模仿者仅在当前实际可用时尝试，若不可用到普通卡时点
再次检查；普通昼间模仿者在原版名义唤醒时必须已经自然变身，否则拒绝、
不改时钟。候选格要求当前公开合法；不可见、资源不足、冷却或原生点击
拒绝均不作为成功。储冰对象除生命周期检查外仍使用原有普通运行器。
此显式移植能编译完整方块八炮、经典四炮原版 DSL 教程，但不能据此声称
原脚本运行或原版强制定时等价。

### 原生卡价、当前可见僵尸数组（阶段23）

`--seed-cost` 独立启用原生**当前已选、可见**种子价格，不需要
`--cobs`、`--cob-cooldown` 或 `--cob-repair`。底层复用现有原生
价格投影，但宿主只传 COST，不向 C++ 授予炮操作/冷却权限。
`AGetSeedSunVal(type)` 和 `AGetSeedSunVal(const ASeed*)` 获取该时刻
真实显示价格，包括原生无尽升级涨价；未选择、未知、价格未启用、
旧卡槽身份改变或空指针均拒绝，不猜常量。推荐拥有的 ASeed 值或已
有的 SeedArray 固定槽位借用，不缓存临时裸地址。
`AGetMainObject()->ZombieArray()` 是当前已观测数组的拥有快照，
`VisibleCount/Complete/Count/operator[]/operator+/FindById` 支持
当前可见范围；有遮挡时 `Count` 明确拒绝，`VisibleCount` 只表示已
公开数量，即便 Complete=true 也不包含屏幕外敌人，`FindById` 未命中不证明隐藏敌人不存在。`operator+`
返回拥有的观测值（支持箭头语法），不是原版可写原始地址或物理槽位。
旧脚本中保存原生裸指针或直接数组索引调用私有预测仍需要显式移植。

阶段24：`AAssumeWavelength({ATime(wave,len),...})` 和双参数形式在
显式 `PVZ_NEXT_VERIFY_DSL_TRIG` 下只验证两个真实已观测相邻波锚点，
不写入假定的未来锚点、不提前给脚本未真实观测的触发时间。已观测
波长立即验证，未来波等真实下一波开始再验证；预期不一致将退出并
报告实际数值，不像强制锁波。默认拒绝这个迁移语义。DSL Trig 复用
同一个验证逻辑，ASetWavelength 仍不支持。
`ZombieTotal()` 是当前完整**公开投影**的元素数，隐藏场景明确拒绝，
不是包含地下、屏幕外和未来出怪的原版物理对象总数。
`AZombie::IsExist/IsDead/IsDisappeared` 仅同一当前原生观测帧确认真实活对象状态；旧的拥有快照不可当当前事实，
过期或未捕获活状态的旧/合成记录拒绝，不
猜未知。卡价指针形式只解引用当前观测或运行器拥有的固定槽借用地址，
未知裸地址拒绝；拥有 ASeed 值用引用重载重新校验当前已选卡槽。

阶段25：原版 ASetGameSpeed(speed) 在明确宿主 --script-pace --exact-sync
下移植为宿主请求的**墙钟推进速率上限**，范围0.05～10倍，未显式启用时函数拒绝。
宿主每轮仍只放行真实原生一个逻辑tick，由原生单调时钟按10ms/tick除以倍率节拍执行，
不写原生游戏速度、时钟、逻辑更新、物理或随机数，也不叠加Python节拍sleep。节奏记录保留历史 hostOnly 字段（表示宿主请求而非模拟变速），新增 nativeClock=true 表明实际节拍由原生单调时钟约束。性能不足
时实际速度可低于目标，所以不要将目标倍速冒充显示FPS/实际倍速。
普通精确会话不启用脚本变速时默认1倍，其余普通游戏和非精确轮询不变，不产生新观察或授权。
私有受信录制入口仍可显式固定1倍，原私有能力鉴权不变。

阶段26：原版 ASetPlantActiveTime(type,delay) / AIce3(delay) 仅在明确
--plant-effects --exact-sync 的当前合法普通动作回调中，迁移为
**真实已发生效果校验**。不写植物激活时间。支持当前同帧普通冰/核/
樱桃/辣椒动作或身份绑定咖啡，候选地址不明、多义、原生失败、未观测
身份、丢事件或时间误差超过2tick都拒绝。原版允许至多2cs修正；本端只
报告实际偏差、绝不修正，即使偏差在容忍范围也不代表效果恰好等于目标。
真实原生事件时间与下一观测帧可能相差1tick (实际储冰咖啡1401，
引爆1699，下一观测1700)，不可把下一帧当精确引爆时刻。
底层原生只读观察器默认关闭，仅明确控制会话实际已持有的同步tick内
可启用，普通游戏、其他平台与未启用路径不改变；真实发生的公开可见
己方植物效果队列有限、身份/世代/序列检查，遮挡/隐藏效果不披露。

阶段27精确引擎事件校准：阶段22的效果消失观测比实际 DoSpecial 晚
一个原生tick。现普通 I/N 的昼间名义预置−299（下一tick普通咖啡），
夜间−99；模仿昼间−618（自然变身后+320普通咖啡），夜间−419；
储冰 I() 普通咖啡−298；A/J 普通卡−99；W 仍是条件攻击名义−182。
这些是普通输入调度的提前量，不更改任一植物原生更新或激活计时。
以实际引擎事件为准校验，不能把下一个观察帧当事件刻。
如需 ASetPlantActiveTime 的观察式迁移严格零误差，可明确编译
PVZ_NEXT_EFFECT_EXACT_ONLY；即使±1tick也拒绝，默认显式事件校验
仍按阶段26报告并容许不超过2tick的小偏差（绝不修正）。

阶段28：新增仅显式 --cob-impacts --exact-sync 的原生**真实炮爆炸**
只读追踪，独立于炮操作权限，不披露碰撞对象、敌人数量或伤害结果；
在实际原生炮爆炸伤害分支后记录可见目标、炮弹身份/年龄与实际tick，
遮挡、隐藏目标拒绝披露。不改变飞行、碰撞、伤害或随机数。
平地、屋顶空目标真实引擎爆炸均为普通发炮 +375，下一观察消失+376；
因此平地 P/PP 名义预置−375，屋顶公开387cs名义目标采用+12普通发炮
补偿（阶段10/21的+11是对下一观察帧的旧测量）。GetRoofFlyTime 真实
空目标375cs，原版名义目标387不变。撞到实际可见敌人时仍可能自然
提前；绝不固定或伪造爆炸时间。

选卡警告可选人工等待：`--deck-warning-wait 30` 配合原有 `--preview-roster --select-cards`；默认 0（提示即停止；既有显式自然出怪适配模式延续等待，但改为同一有界严格验证），范围 0–300 秒。脚本主机绝不点击确认，也不替玩家决定。若普通选卡因警告被拒，则必须等用户通过游戏界面处理，并验证同一原生票据和完整已选牌组前缀未变，才允许一次重试；过期、改牌或再次拒绝均终止。Play 弹窗不同，可能已触发原生载入，主机只等待真人完成启动并验证原票据，不会第二次点击 Play；第一实战帧还须确认所有牌槽完全一致，否则不给脚本任何行动机会。

当前帧实体过滤器：`AAliveFilter(std::function<bool(APlant*)>)`（及明确签名函数指针）可直接推导，兼容旧脚本常用写法。有谓词的范围独占RAII选择快照，默认过滤器直接索引当前帧而无需堆分配；同一外循环中调用 Size/Empty、嵌套使用同一个全局filter不再使外层迭代器悬空。输入迭代器支持标准 ranges 查找和遍历；跨原生帧使用旧迭代器明确报错（实体引用只借用当前帧，不是长期指针）。`AMainObject::ZombieCount()` 同义于已支持的完整当前可见 ZombieTotal；雾中不提供完整僵尸计数。`AMainObject::ZombieTypeList()[id]` 同义于原生街面三态预览索引，未知抛错，不是未来波次数组；原版 `ZombieList()` 的未来出怪表没有实现。

普通可见炮状态：显式 `--cob-state --cobs --exact-sync` 协商同帧只读原生状态 `APlant::State()`（35 冷却/arming，36 装填/loading，37 就绪/ready，38 发射/firing）。只对完整两格均普通可见且状态可映射的炮提供；雾中被遮炮、其他植物或未知状态抛错。它不是原版内存偏移、StateCountdown动画预测或可写字段，37也不能取代普通实际可用判据（悬空等情况不可发）。未启用profile的数据不变，普通游戏不测不改；当前不支持离线记录该扩展。

`ALogger<AFile>("logger.txt")`：明确提供 `--file-log-root <已存在且用户授权的目录>` 才能写；host为每个worker创建唯一私有子目录、报告位置，SDK默认不从继承环境自动取路径。日志安全单层ASCII文件名（.txt/.log、非设备名），独占创建、不覆盖或跟随同名符号链接，RAII自动关闭；共最多8文件、1024行/256KiB与512字节行，支持原 #/{} 格式、日志等级与有界标准 `std::put_time`，默认console行为不变。这个限制只约束SDK日志接口，不是运行不可信C++二进制的安全沙箱；外部参考脚本仍不执行。Windows宽路径实现尚未实机测试。

`--cob-countdown` 须配合 `--cob-state --cobs --exact-sync`，单独协商当前可见Arming(35)炮的真实原生冷却计数，通过 `APlant::StateCountdown()` 只读返回0–3000。其他阶段/隐藏炮/其他植物/未知均拒绝；不是下一波刷新或动画预测，也不可修改计数。老 `--cob-state` wire 不变，普通游戏不测不改。

阶段34公开地面行为：`AShovelPosition`与批量`AShovel({{row,col},{row,col,true},...})`先完整预检，再逐项提交普通原生铲除、实际ACK才是结果；不可用于强制删除对象。拥有的lvalue SeedArray支持只读 `&array[index]`，临时rvalue仍返回值避免悬空；快照仅表示捕获时的当前帧，跨帧应重新观察。`--survival-round --fight-hooks --exact-sync`公开当前实际生存轮次（非生存/未观测返回未知或拒绝），不提供MPtr。`ASkipTick(predicate[, callback])`和`ASkipTick(wave,time)`在显式`--script-pace --exact-sync`下仅提高主机10x节奏上限，谓词停止或目标实际观测时恢复之前上限；没有跳过任何原生游戏tick、未观测目标报错，重叠节奏会话拒绝。完整14份原文、迁移实机与边界矩阵见 `COMPATIBILITY.zh-CN.md`。

### 显式补牌与游戏内按键（阶段35）

- `--preview-roster --select-cards --allow-deck-fill` 仅为已经声明至少一张牌的可信脚本提供普通补位；按当前原生可用普通卡的固定顺序补满、保留声明前缀，不加模仿者，不跨过锁卡，不覆盖警告。原版选卡间隔0只在该选项中解释为安全的1cs，绝非瞬时跳过。开战前后二次原生检查整个已确认卡组。
- `--board-keys --exact-sync` 只接受AScript启动时明确订阅的AConnect(char)（A–Z、0–9，大小写归一）。按下时必须是正常游戏战斗板且无对话框并有焦点；无桌面钩子、文本输入、菜单记录或未注册按钮记录。仅在已授权的精确租约内读取，通过下一次有效held-frame回调，同键同帧合并；不改变正常游戏键处理。停止、失效、改变epoch时清空注册；不适用于脚本已开始后动态注册。
- 普通游戏默认不启用这些扩展。原始私有内存、强制出怪、回滚、隐藏/未来数据与直接对象修改仍不支持。详细14份官方与2份用户脚本原文的编译、链接、实际运行边界见 COMPATIBILITY.zh-CN.md。

### 普通原生菜单和真实种植身份迁移（阶段36）
显式参数 `--menu-start 0..15` 允许一次正常冒险或已解锁生存模式的普通UI点击，原生警告/存档选择由人处理。结合 `--worker-start-hooks`，AOnAfterInject为本地worker启动注册而非DLL注入；AEnterGame(mode)在注册时核对host已授权的实际菜单模式。动态自动重开不支持。`--menu-return` 允许ABackToMain(true)安全停止并打开真实保存退出确认，`--menu-wait 0..300` 可等待真人选择；绝不自动确认，false不保存退出拒绝。
`--script-notices` 提供AMsgBox::Show限量非阻塞本地console通知，不伪造模态框结果。`--card-proof --exact-sync` 支持RequestObservedCard和ObservedCardPlant：必须有同动作唯一新植物ID证明、真实ACK planted、且当前公开观测仍存在才能得到值代理；原即时Plant*没有可移植的保证，ACard仍void。详细见验收矩阵。

### 独立后台键控（桌面，普通 AvZ）

启动时明确使用 `-machine-control=stdio-v2-background`，由启动该游戏的同一个本地父进程使用
原来的重定向 stdin/stdout 管道控制，或通过普通 host 加 `--exact-sync --background`：

```text
python host.py --game <Lawn.exe> --saves <新建测试存档目录> --trusted-script <可信本机worker.exe> --exact-sync --background --preview-roster --select-cards --cobs
```

这不是键鼠模拟或系统级后台输入。原生选卡、种植、发炮与回执仍经过该游戏自己的合法操作检查；
后台 host 以 `background state` 检查 `background-owned-v1` 后使用
`background claim` 确认独占会话，再进行控制，原有 cooperative-v2 精确节拍协议不变。
普通 `stdio-v2` 或私有兼容/录制模式不能使用该授权。未 claim 不接受动作。
失焦、切到其他应用本身不终止会话；不抢回焦点、不读其他应用的键鼠输入，窗口可见时继续绘制已提交的游戏帧；最小化或隐藏时只推进已授权逻辑，不绘制。
恢复前台不代表接管；实际游戏内操作、暂停、关闭、断管、超时和旧 epoch 仍有效。
用户接管后由 `background state` 返回 `revoked=true` 与原因，旧 lease/待处理操作取消，
同一会话不能再次 claim；需要新启动。关闭游戏或 Ctrl+C 可停止。
启动窗口的初始激活遵循宿主窗口系统，后台模式不强制隐藏窗口。
最小化、隐藏仍依赖窗口后端持续派发 Update，系统挂起、锁屏休眠、图形后端暂停不保证继续。
普通无控制游戏的切窗、最小化、手动暂停策略不变。


## R57–R62 与固定 FE 原作者迁移

见 [TEMPORAL-ORIGINAL.zh-CN.md](TEMPORAL-ORIGINAL.zh-CN.md)：普通跨轮、维护、拾取与随机名单/按键功能，以及仅显式私有配置允许的固定原作者 V7.2 源转换、独立验收入口与边界。
