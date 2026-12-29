# AvZ 2.8.2 (241030)：FE 智能无炮源码兼容审计／第三阶段验收要求

## 结论（不是整阵兼容承诺）

参考源码：[TemporalShards/PvZ-Intelligent-Cobless-script，commit 11217f6d](https://github.com/TemporalShards/PvZ-Intelligent-Cobless-script/tree/11217f6d6be5396e361edb6ac92584f47ee06297)。以该 commit 的原件字节为准。该程序是**夜间雾泳池无尽**的动态策略，不是只会依次种卡的定态 AvZ1 炮阵。它一边注册波次操作，一边在每个战斗 tick 查看自身阵型、敌人和剩余资源，动态启动更多协程，依赖原作特有的判定、对象布局、地址和插件。

目前阶段二可复用：实际普通选卡、已承诺刷新时间的提前量、合法用卡、普通成熟玉米炮和冰库等原生路径。已在隔离真资源白天泳池和夜雾泳池做单项验证；**没有启动 FE 原程序，也没有通过 FE 的整阵生存验收**。本表是按原件调用做覆盖目标和明确差异，不按符号数量算百分比，不把虚拟空函数算作支持。第三阶段新增接口须以其源码/实测报告独立更新实际验收列。

### 版本、依赖与可重复的只读预检

- [FE 原件 README](https://github.com/TemporalShards/PvZ-Intelligent-Cobless-script/blob/11217f6d6be5396e361edb6ac92584f47ee06297/README.md) 指定 AvZ2 241030，另有强制扩展 GetZombieAbscissas 2024-01-29。它报告原作者在原版环境的长期随机出怪成绩，并且使用 SL；不属于 NEXT 成绩。
- [AvZ 2.8.2 2024-10-30 发行条目](https://github.com/vector-wlc/AsmVsZombies/blob/master/release/env2/2.8.2_2024_10_30.zip) 和[官方变更日志](https://github.com/vector-wlc/AsmVsZombies/blob/master/CHANGELOG.md) 确认 2.8.2 新增动画代码/指针以及容器对象 Index/Rank/Id；后来的 2.8.3 亦改了“存活对象”过滤边界。现行 master 已发展到新版本，不应用它的语义冒充 241030。
- FE 的 global.h:3–7 强制包含 GetZombieAbscissas/GetZombieAbscissas_2_0.h；global.h:120 使用该插件的未来横坐标结果作为策略依赖。本审计没有取得或编译该插件，也无法确认它的内部算法、许可或在 NEXT 上的等价性。只能验证 FE 对它的实际调用与必要版本。
- avz_more.h:3 直接包含原版 libavz.h，其扩展通过 MRef/MVal 访问原版 Windows 内存结构，并构造继承自原对象的访问器。这不是合法游戏原生查询接口。
- main.cpp:10–16 的可选 mod 分支声明了 HEADER_MOD_EXIST，无论找到头文件与否均定义它；main.cpp:236–238 用的是 #ifdef 而不是按值判断。所以原件即便未找到 mod，后面的 mod 调用也会进入编译分支。仅“不安装可选插件”不足以让原件通过，不能偷改源码/伪造空函数骗过该依赖。
- 该 FE 源码自身还使用 C++20 协程、ranges、format、contains，及省略 lambda 参数列表却写后置返回型的现代语法。GCC 14.2 自写严格探针：前四项 C++20 通过；省略参数列表的后置返回型在严格 C++20 未过、严格 C++23 通过。因此如追求原文法不改，建议 GCC14/C++23，或明确记录旧工具链扩展；不能把独立语法探针当成 FE 编译通过。
- 固定原件 hash 并逐项作词法审计：main.cpp 45 处 AConnect（44 timed、1 hotkey），global.h 4 处按键 AConnect，共 49；13 处 ACoLaunch，34 处 co_await（main 22、global 1、processor 11），5 处 ASelectCards。含各分支的源码出现次数，不是运行次数。每一种节奏的选卡都由 7 张基础卡+3 张变化卡组成，**实际需要已经合法购买第 10 卡槽**；九槽隔离测试不可声称满足。

复验（Linux，Python3，GCC14；本工具不安装任何外部依赖）：

    python3 tests/machine-control/AvZ2Audit/audit.py /path/to/the/pinned/FE/source > fe-audit.json

程序固定核对 README、LICENSE 和五份源文件的 SHA256，无链接、无第三方源码执行、无插件构建。仅复制这五份经过核对的普通源文件至全新临时目录，以 -E -nostdinc -nostdinc++ 做原件的**预处理门槛**；刻意不接入原 SDK/预测或注入插件，也不伪造版本宏。实测 GCC 14.2.0 返回 1，同时报告强制预测插件与 libavz.h 缺失。仅手写的通用语言探针使用 -fsyntax-only。原件没有生成对象文件、没有链接、没有执行。因此完整原件目前是 **BLOCKED（预处理未过）**，而不是已通过或已证实 C++ 语义兼容。

### 原件的完整独立函数片段：真正 C++ 编译证据

在不安装/编译外部预测、地址或注入插件的前提下，另做了原文普通控制相关的独立函数语法编译：

    python3 tests/machine-control/AvZ2Audit/compile_subsets.py /path/to/the/pinned/FE/source > fe-subsets.json

工具先复核相同的 7 个完整文件 SHA256；按指定的含首尾行号区间，保留 CRLF 和原始字节（逐区间 SHA256 同时输出），只在新的临时翻译单元前包含标准库与独立 NEXT AvZ2 头（tools/avz-next/v2rt/include/avz.h）。类/命名空间的原始边界同样逐字节取自原件，不编入其他方法，不写虚假声明、桩或替代函数。编译参数为 GCC14.2 严格 C++23、-pedantic-errors、-fsyntax-only；不链接、不执行，临时源片段不随仓库分发。

对 SDK 头 SHA256 c2c8bc6d6549397880bcb8715f968df0d00fdb90b74a7562d2c118d5687a532d 及后续 efa089e8976fc4e4408507fb704d9366404d05081d3eb50fc0167d733a3cdaae 两次实测结果相同：

|原件确切范围（含首尾行）|结果与边界|
|---|---|
|global.h:182–186 完整 PlantHp|通过；直接使用 AGetPlantPtr/AGrid/植物 HP。只是编译证据，未执行。|
|global.h:17–18、60–71、89–99、157，取原 Judge 类边界和完整 IsExistAsh、IsZombieExist、IsExist|通过；三项查植物、活体过滤、位置与血量判定可被独立 SDK 类型检查，**不表示雾中能读取敌人**。本项是三方法片段，不是完整 Judge 类。|
|avz_more.h:9、42–50、55–67、70–82、228，取原 cresc 命名空间边界和 GetPlantCoord、GetDefenseRange、GetExplodeDefenseRange|通过；前者使用场景读取，后二者使用公开枚举，是纯 C++ 范围助手；旧几何数值未经 NEXT 原作等价验证，不意味着碰撞/预测语义正确。|
|global.h:17–18、89–92、102–105、157，IsRefreshZombie 依赖检查|阻塞，AZombie 未提供 ExistTime。未给原类伪造字段或返回值。|
|avz_more.h:9、170–181、228，CardCD 完整原函数|阻塞，AMainObject 未提供旧版 SeedArray 数据布局。NEXT 的剩余冷却与原版 elapsed 字段不同，不能按臆测补齐。|
|util.h:24–37、main.cpp:53–61、169、avz_more.h:9、184–188、228、main.cpp:495–518，含原独立帮助函数/常量的完整 WhiteLevel|阻塞；编译器实际缺 AGetZombieTypeList、ASelectCards、Processor 策略依赖。所有含 AConnect 的原分局仍依赖复杂 Processor 或 Windows 按键/调速功能。没有假造 Processor 或预判隐藏怪物来使 callback 通过。|

合计 3 个正向编译用例、7 个完整原函数语法通过，其中 2 个只是枚举纯 helper；3 个负向依赖检查保留实际缺口。源文件、片段与 SDK 摘要记录于 JSON，可换新版 SDK 复验。完整 FE 原翻译单元仍在前述预处理门槛阻塞，不宣称整件可编译或可运行。

## 逐项优先级与普通模式边界

优先级含义：P0 是可用的普通控制核心，先做；P1 是可由 NEXT 原生语义独立实现但需要对照；P2 是高阶功能，不应阻塞基础自动化；R 是单独授权的研究/TAS 范围，普通模式绝不能偷偷启用；X 是原作 ABI/地址/第三方 DLL，不能直接迁移。以下证据用原件文件名和行号定位；所有示例描述为行为，不复制外部游戏内部实现。阶段二已有的是控制核心能力，并不等同这些 A 前缀函数已经编译或实机通过。

|优先级 / FE 接口|原件真实用法和依赖|阶段二能力、第三阶段验收与限制|
|---|---|---|
|P0 AScript、AOperation、AStateHook|main.cpp:190–244 将 5 种节奏封装为 operation；processor.h:38、530–561 用战斗进入/退出 hooks|普通外置 C++ runner 登记可信脚本，进入实际关卡后按生命周期运行。不能使用原作注入或自动任意改选关。跨关回合范围不明则显式取消/重登记，不保留失效指针。|
|P0 ATime、AConnect(timed)、ANowTime、ANowWave|main.cpp:322–599 注册正/负波内时点，当前或指定历史波计时；processor.h:133–252 以当前波捕获计时|阶段二真实 -599/+10/-95 已有。C++ 侧须按真实逻辑边界执行 callback；注册与执行分离，不在筹划阶段提早求值。提前量只接受已承诺的原生刷新闸门，不确定时拒绝；不自动固定波长。正偏移跨波不漂移。|
|P0 ACoroutine、ACoLaunch、co_await(predicate/ATime/ANowDelayTime)|main.cpp:345–360、428–443、605–614；global.h:174–176；processor.h:133–272 动态嵌套任务|独立 C++ 协程状态机。谓词在新的真实 tick 上评估，按已知波时或相对 tick 等待；保留捕获值生命周期、顺序、可取消和超时。不能把所有谓词当 true；时间失效应报错。外部实时轮询可能错过 tick，只有握手式 observer/队列的证据可宣称严格每 tick。|
|P0 ATickRunner::Start、ONLY_FIGHT|processor.h:524–555 每战斗 tick 观察、危险格、铲南瓜、吹气球、补大喷、垫材和修南瓜|在普通战斗生命周期每真实 tick 更新可见状态；回调和事件按可验证顺序执行，加数量/执行时间上限，异常或断开取消。不可重复执行同 tick 或在暂停/回退/菜单上继续。|
|P0 ASelectCards（vector+interval）、ACard、AGrid、APlantType 常量|main.cpp:322 等五种选卡、global.h:162–176、processor.h:289 起；使用 10 槽、模仿冰/核、同格补荷叶及条件下卡|阶段二有普通 chooser 和下卡回执；第三阶段 A 前缀重载须保留真实枚举/模仿编码、间隔语义（未支持则明确说明）、所有合法性和槽位限制。未解锁的卡/预警不被强行放行。保留用户确认原警告，不强设 10 张。|
|P0 AIsSeedUsable、AGetSeedIndex、SeedArray/IsUsable/Cd/InitialCd|avz_more.h:170–182；main/processor 多处冷却谓词|可见卡槽快照、真实 CanPickUp/cooldown 已存在；可新增物价、冷却原值和合法索引。缺失卡返回显式不存在。未来冷却预测不是未来阳光或格子承诺。|
|P0 AShovel(row,col[,type])、AGetPlantIndex/Indices/Ptr|global.h:172、184；processor.h:310–342 选择南瓜后按类型铲除、检查永久阵型|v1 只有普通点击铲的基础。应通过原生 hit-test 和允许移除的顶层植物提供指定类型安全控制；目标不符拒绝。指针式 C++ 查询只可引用本地不可变快照/稳定身份句柄，跨 tick 刷新必须验证代次。不要像原 ABI 指针那样读取或写入游戏任意内存。|
|P0 AGetMainObject: Sun/Scene/GameClock/CompletedRounds|main.cpp:244、processor.h:355、758–801 等每 tick 去重和回合记录|普通可见阳光、模式、波次、tick 已有。场景枚举和完成轮数须有原生转换证据，不能随意将阶段号直接乘二。如果坐标是游戏逻辑 800×480 与原版 800×600 的关系，务必核实同一网格映射。|
|P1 AAsm::GetPlantRejectType、NIL/NEEDS_POT/NOT_ON_WATER/NOT_HERE|avz_more.h:163–167、global.h:166–176，判断放卡、补基座、铲占位|语义实现必须来自本项目 Board.CanPlantAt 等函数，而不是编译原汇编 AAsm。返回码映射区分地形、缺基座、占据、冷却、阳光等；只读预检不调用会修改状态/RNG的函数。永远以实际普通动作回执为准。|
|P1 aAlivePlantFilter、Plant Type/Row/Col/Hp、AGetPlantIndices|main.cpp:248–271、processor.h:310–372|已有可见植物快照。需保留一格多层植物、模仿者、死亡/被蹦极抱走等语义、零基成员/一基接口区别。2.8.2 与 2.8.3 的存活过滤不完全一致，证据不足的边界标为差异。|
|P1 aAlivePlaceItemFilter、APlaceItemType::LADDER/CRATER、Row/Col/Value|global.h:20–28、avz_more.h:111–121，识别梯子、核坑|可从 NEXT 原生 GridItem 对象独立导出玩家允许观察的数据，如可见梯/核坑及自然剩余时间。无对应的值以 unknown/unsupported 表示，不默认为 0，避免危险格误判。|
|P1 冰道/攻击宽度语义数据|avz_more.h:16–38、129–158；通过 Windows MRef/MVal 取得值，GridCD 等取冰道/核坑倒计时|可以提供有边界的地面格查询，从本项目真实对象字段计算；原文字段访问方式 X。不得通过兼容声明把原版地址重解释为任意指针，也不做任意读写桥。|
|P1 AGetZombieTypeList，TypeExist/Or/And|avz_more.h:185–208；processor.h:40–72 进关时按怪种确定五种节奏|普通模式只可依据原游戏合法可见的选卡预览信息；若其完整性未知则返回明确 unknown，不交付隐藏刷新名单/真实种子或预测未来刷怪。不能把未观察到的类型视为确定不存在。|
|P1 AAliveFilter/AIsZombieExist/aAliveZombieFilter 及 AZombie Type、Row、Abscissa、Ordinate、Hp、ExistTime|global.h:89–105；processor.h:232–251、566–589、758–820 等，按类型、位置、HP、刷波过滤|非雾中只读可见活实体快照；API 需区分“没有目标”和“此信息不可观察”。普通雾中现有全敌人过滤是刻意限制，不把隐藏实体放进本地 C++ 容器。没有合法可见信息的 FE 动态策略应返回不支持/停止，而非伪造无怪。|
|P1 可见僵尸的 State/StateCountdown、SlowCountdown、FreezeCountdown、BulletAbscissa、HurtWidth、AttackAbscissa/Width、AnimationPtr/CirculationRate、IsHammering、Index|global.h:110–155、avz_more.h:84–99、214–223、processor.h:736–855 判断冰车、巨人、小丑和当前血量|必须从 NEXT 正常实体的语义状态独立映射，特别是坐标、碰撞尺度、动画进度、冻结和减速时间，不直接移植原版硬编码数值。可见/可观察边界仍生效。压力判断函数应对 fixture 和真正实战比对，不能将不可见对象当 0。|
|P1 ARangeIn、aRandom.Choice、日志 ALogger/AConsole/AOperation|main/global/processor 用值范围、策略随机选格和诊断日志|普通 C++ 实用函数可独立实现。本地 host 可拥有独立、显式种子的 PRNG（不重设游戏 RNG）；日志只输出玩家允许信息，不用原版 Windows 控制台/游戏私有日志桥。|
|P2 AConnect(key/AKey)、ATerminate、AMsgBox、AGetInternalLogger/ASetInternalLogger|global.h:194–230、main.cpp:203–282，热键、结束和日志|可用本地宿主 explicit-key event 与安全退出替代，按键冲突/原玩家窗口焦点要记录。提示与批准由正常宿主 UI 处理，不伪装游戏 HWND；缺平台功能明确失败。|
|R ASetGameSpeed、TickMs、ASkipTick、AAsm::SetImprovePerformance、AccelerateGame/RemoveFog|main.cpp:235–238、277–283，global.h:194–221|普通模式不改速度、跳帧、隐藏波信息或游戏判定。单独性能研究模式可做明确标记的隔离场景；不在普通 API 提供假的成功。尤其 RemoveFog 不是普通可见信息查询。|
|R ASetPlantActiveTime|processor.h:155、198 原文在核、冰落子后改变其生效时间|不能当普通键控等价；自然默认值恰为同一数值也须先验证，没有实际改写时只允许标明“已自然匹配”，不能假成功或向游戏写计时器以通过脚本。|
|R ASetReloadMode、AOnAfterInject/AOnBeforeScript/AOnEnterFight/AOnExitFight、ABackToMain/AEnterGame、TEST 的 SL/存档覆盖|main.cpp:63–160、203–238。默认模式不自动 SL，TEST 走原 Windows 存档路径重读覆盖|普通宿主可独立提供正常关卡生命周期和用户可控退出；批量测试、快速重载和原版存档覆盖是不同授权边界，不能偷偷覆盖用户存档或复现原版历史回滚。原注入 hook X。|
|X GetZombieAbscissas 预测插件、MRef/MVal、ZombieAZM/MainObjectAZM、AGetPvzBase()->Hwnd、Win32 MessageBoxW/GetAsyncKeyState|global.h:3–7、120、194–230；avz_more.h:16–38；main.cpp:207–223、274|绝不能冒充二进制/指针 ABI、原版内存结构或 x86 插件。可另设计仅针对已见动态的统计预测并公布误差与失效条件，但它是新的算法能力，不等同原插件。未经独立许可和实现验证不得打包原插件，绝不把插件执行/地址访问作为“成功”。|

## 关键设计决策和建议验收顺序

1. **核心在游戏 tick 边界。** 以明确的回调注册、事件队列、回执与快照编号串起来；分离脚本控制线程与模拟线程，普通禁用模式零开销优先。用自写 C++ 例覆盖 timed callback、条件延续、相对等待、多 task 同 tick 顺序、断开和已知刷新期限。
2. **语义快照。** 同一 tick 获取一致数据；返回稳定实体 id、可见状态和明确的缺失原因。坐标、卡数、模仿者、格子占用、冰道/核坑等从本项目原生 API 实测。不能为通过 FE 预检而使用假的 AZombie/内存布局、伪造版本宏或空回调。
3. **普通游戏合法行为测试。** 先做可重跑的独立自写晚池计划；从真正的 chooser 进入实际夜雾无尽，并用原有行为产生正常回执。在不修改时钟或敌人条件下核对关卡特性：例如夜晚不做日间睡冰储存，雾中不泄露隐藏敌人，普通用卡继续遵守阳光、冷却、占据和玩家选择。
4. **FE 迁移验收另列。** 优先提供玩家明确许可的观察面及替代预测。如果原件现有脚本仍依赖隐藏实体、强制计时或地址/插件，则不能零改动普通运行；提供最小源迁移建议，明确哪些策略在普通信息下无法复现。准备已经合法拥有 10 卡和指定阵型的独立环境后，逐个自然波、逐类敌人、分派五类节奏测试；受限功能不出整阵通关率。
5. **保持版本和兼容证据分离。** 完整原件经过哈希/只读词法分析，整件预处理仍阻塞；从原始字节提取的7个完整函数独立语法检查通过。完整源、函数片段、自写探针与真实关卡的结果分别报告。只要完整原件仍无法编译/运行，就不把“C++ 源码兼容目标”改写为“完全兼容”。

尤其要避免：为了让 AvZ2 无源码改动而重新引入原版进程注入、内存偏移读写、隐藏信息、强设刷怪、手动修改冷却和存档覆盖。“普通玩家模式”与声明式研究能力应分离，研究行为也不是 ABI 兼容。

## 阶段四增量：原件语法与真实可见值

保持原作者源码、预测插件及 Windows 原生内存接口未运行、不分发。固定 241030 发行原件
[b964abcc](https://github.com/vector-wlc/AsmVsZombies/tree/b964abcc83fffcaa55334a3253abb6781b02772f)；
原 FE 源码仍固定 11217f6。新增独立语义：

- 原 `CardCD` 的 `AGetMainObject()->SeedArray()[index]` 只读、带边界快照，不是数据结构地址。
  `ASeed.IsUsable()` 使用真实 mActive；`Cd()` 和 `InitialCd()` 用实际刷新进度与总历时，
  保持原 `InitialCd()-Cd()+1` 的最后一个 tick。普通点击是否可执行仍由 `AIsSeedUsable`
  和原游戏最终合法操作回执决定。不可见/传送带/无效/历史旧帧等不可用资料明确未知。
- 可见原生僵尸的 `ExistTime/SlowCountdown/FreezeCountdown/FixationCountdown` 对应
  NEXT 真实 age/chilled/ice/butter 四个计时器。原始类型、位置与隐藏边界保留；
  雾、风暴、隐身、地下、离屏、cutscene 不读出战斗槽。不模拟动画代码、预测未来位置或原始内存指针。
- 选卡公开街边预览：`--preview-roster` 明确请求一次真实玩家可见 roster，
  `AGetZombieTypeList()[type]` 为只读三态对象；不能查询不可证明存在/缺失的类型，
  同 Board/场景/轮次来源票据仅绑定首个真实活动帧，不读取未来刷怪槽。原版这个函数
  返回内部可写 bool*，故不宣称与隐藏原始表等价或兼容指针改写。
- 新旧 wire 同时支持：READY1/2 保留旧 S/Z 与 ITEMS；READY3 单独 SEEDCD，READY4 单独 ZDETAIL，
  READY5 startup roster；本阶段组合 READY6、带 roster 的 READY7；额外显式授权选卡的 READY8
  在启动时输出有限 DECK 意图，本局所有真实选卡动作受同棋盘、同轮次、同场景票据限制。顺序为
  ITEMS → SEEDCD → ZDETAIL → END。每部分单独协商游戏 capability，缺项不造零，录像解析严格验证，
  旧录制逐字重放。包含 roster 启动的记录还不作为可回放输入。

GCC14.2 严格 C++23 重新对 7 个 byte-exact 独立函数组运行原件语法检查（未链接、执行真实外部源码）。
前 6 组通过：PlantHp、3 个既有 Judge 函数、3 个几何 helper、IsRefreshZombie（及依赖 IsZombieExist）、
CardCD、TypeExist/TypeOr/TypeAnd，共 12 个不同完整函数；WhiteLevel 仍有 Processor 等依赖。
原版 `GridHitCD` 仍缺自然状态/动画/碰撞几何。见 tests/machine-control/AvZ2Audit/compile_subsets.py；
原 FE 整个翻译单元仍受外部预测插件、内存访问和非普通控制 API 阻塞。

新增原式 `ASelectCards(const std::vector<int>&={}, int=17)`（及 initializer-list）在 AScript 登记期
仅在 `--preview-roster --select-cards` 双明确启用后可用。须为完整有序的真实可选卡槽（最多10）、
正间隔；模仿者正确转换 AvZ2 到游戏枚举。原版立即跳过、空/部分随机补全、战斗中强行改卡和
同步等待原版帧时序不实现。宿主通过票据绑定正常 chooser 操作，最终在同一原生入口原子检查顺序，
实际第一帧再次核对原生卡槽，不绕过锁定/解锁/警告/modal。普通初始卡冷却仍原样生效。
完整 WhiteLevel 尚依赖未支持的 Processor 原件函数，ASelectCards 语法缺口已填但不等于执行该分局。

## 阶段10滚动源码覆盖（不等于二进制 ABI）

|原版接口或完整脚本|阶段10能力|边界|
|---|---|---|
|ACobManager RoofFire/RawRoofFire/RecoverRoofFire|真实原生炮源、时钟绑定、空目标落点 387cs|实碰撞可提前；非原版弹道修改|
|ACobManager Plant/FixLatest|真实选卡、有限阳光、普通铲种、模仿转化、原生 CD 及 ACK|状态异步，失败明确，不保证每个阵容都能补炮|
|GetRoofFlyTime/GetRecoverList/Ptr|公开当前原生状态与屋顶时序|不可见为未知，绝不假造预测|
|完整官方屋顶十炮|原文严格 C++23 编译链接|强制出怪明确拒绝，不能计作游戏内完整运行|
|用户 classic12、PD+ICE2+PSD=1|原文严格 C++17 编译链接|强制出怪/私有计时缺失，尚未完成全局原样运行|
|FE/Processor|阶段6–9公开信息子集|未来信息、原版私有内存接口不实现；仍需完整脚本回归|

## 阶段11：AvZ1明确自然阵容移植

- 默认 `SetZombies` 仍明确拒绝；只有显式 C++ 编译宏与宿主 opt-in 才将原文阵容转为可见元数据。不强制任何类型、数量、波次或随机选择；实际街边预览缺失/不确定/额外类型公开披露。真实选卡通过同 Board 票据及普通 UI，自然 warning 由真人或独立 QA 的普通按钮确认，不自动改 warning 状态。
- `boundrecover` 独立原生炮源身份预约，与普通旧版未确定 recover 行为分开；当前公开冷却排序、同值循序、真实 Ready、合法普通点击；冲突/更换/超时明确返回。
- 原文 classic12 两种模式的严格 C++17 编译及来源哈希已核对。Linux namespace 私有探针不可用时，QA 只允许严格读取这份已审核原文并解析55条时间表为数据（不执行原 C++ 二进制）；自写独立 C++ 源码实测入口可作为 exporter 运行证据，两类证据始终分别报告。
