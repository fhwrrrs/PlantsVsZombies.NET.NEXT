# AvZ NEXT 原版 C++ 源码转换器（阶段37）
原始脚本不修改。转换器仅处理已明确的 token 形状，不碰注释、字符串、未知宏或任意内存地址，不声明原版 AvZ 版本。无法证明语义的部分明确报告，退出 2，不会静默删除源码。转出的文件仍需编译、审查和实测，不是 C++ 执行沙箱。

## 使用
```bash
python tools/avz-next/v2rt/source_map.py /path/to/reviewed/source
python tools/avz-next/v2rt/source_map.py /path/to/reviewed/source --adapt-observations --write-partial --out /new/path/next-source --report /new/path/map-report.json
```
默认仅报告。第二种命令是显式选择 NEXT 公开观测语义，保留原目录、输出新的目录（不得置于源树内）。报告列原文件及新文件 SHA256、每项变换原片段 SHA256、新表达式、位置、语义差异和未决诊断。源内仍有保守诊断或任何观察适配时返回 2，即需人工复核；未启用 `--write-partial` 时不产出不完整文件。未命中的陌生 C++ 结构不是安全证明。仅支持独立普通源文件/头文件树、UTF-8；预处理行拼接、符号链接和注释穿越等需人工处理；绝不把转换结果自动执行。

## 已实现映射
- 旧生存轮次的特定 MPtr/MRef 只读表达式 → `AGetMainObject()->SurvivalRound()`。原生命令需 `--fight-hooks --exact-sync --survival-round`。
- 原版 UI 状态内存判断只在 `AOnExitFight` 内按明确已观察原因区分 `lost` 与 `survival-transition`，未确认退出时拒绝。不是任何场景全局 GameUi() 等价。
- 原版 10.0/TickMs() 查询 → `AvZNext::RequestedHostPace()`，需要 `--script-pace --exact-sync`。返回宿主请求倍率不是物理 FPS；真实原生 tick 不跳跃。
- 完整匹配的原私有动画索引三声明形状 → 当前公开 `AnimationPtr().CirculationRate()`，需要可见动画观测。阈值仍由原脚本、原脚本不同版动画时序仍需实测；不可见/过期报错。
- 固定已审查的炮恢复助手体归一摘要 → 现有真实炮恢复 `AGetCobRecoverTime`，要 `--cobs --cob-cooldown`，采用 NEXT 真实冷却而非原版常数；不生成假补炮。
- 原版最低版本 230501 条件 → 独立 `PVZ_NEXT_SOURCE_MAP_V1` 显式门槛，不假冒 AvZ2 版本。
- 经典从 0 开始的整型循环计数器与容器 `size()` 比较 → 显式 C++ 整型通常算术转换，不改变变量类型或屏蔽警告；非整型 size 返回不通过编译。

仍阻塞的原脚本即时 ACard 指针、aReplay 整局内存回放、未识别私有指针、未来出怪/计时器、直接删除/舞王与第三方 mod 明确提示。保存回滚/自动不保存退出也不是原生普通输入。后续应继续真实适配，不将受限语义改成空壳。

## 回归
```bash
python tests/machine-control/AvZ2SourceMap/check.py
python tests/machine-control/AvZ2SourceMap/matrix.py <pinned-AvZ.zip> <phase36-official.json> <out.json>
python tests/machine-control/AvZ2SourceMap/live.py <native-release-game-dir> <isolated-maintenance-driver.dll> <dotnet>
```
14 条自研测试通过（严格C++23编译和真实SDK wire，含错误拒绝）。固定14份原文 SHA 与 phase36完全一致，外部源仅在新临时目录转换并编译/链接，未执行、未提交外部源。转换后8份语法和严警告链接通过（原文仍只6/14），诊断116→87，另6份编译仍阻塞；统计不等同于游戏兼容度。新增通过链接的 alterit__fe_97_no_cob 和 liang_yi 不代表可实际执行其原版自动回滚或强制出怪行为。

自研旧表达式样例经过6项转换，GCC14.2 C++23严警告编译后真实NEXT GL游戏：独立预成泳池临时档普通选卡、真实tick1向日葵ACK planted、tick41仍见该植物，41帧逐tick无跳帧、41个原生round0观察；宿主0.1x→2x于tick21切换，20个tick实际2.135s与0.188s，无计时器更改。GL Release 从正式基线和阶段36树重建0错误；原始资源加载问题使用独立副本PNG RGBA转换核对像素一致，未改用户原资源。未测试真Windows/Android/Vulkan执行。外部原文可安全隔离执行仍未验证，不能宣布100%。

## 阶段38：真正同步种植成功确认（不返回原版指针）
新增 `AvZNext::ConfirmedCard(type-or-slot,row,col)`，必须显式开 `--confirmed-card --exact-sync`。C++回调仍在原生同一个持有 tick 时，宿主按原生普通鼠标操作执行 `sync nowop`，核对原生终结 ACK、真实 tick/epoch 及持有状态，然后才返回 bool。未协商、无有效观测、参数错误、持有 tick 丢失、ACK丢失/不一致均失败，不重试不确定点击。收到真实 `planted` 才返回 true，其他普通原生终结结果返回 false；`Ack(LastRequestId())` 可读确认结果和真实tick，但不提供 plantIdentity，不是 APlant*。整个当前 C++ 观察仍是操作前快照，下一次真实观察才改变对象。

同帧先前合法普通 card/shovel/cardany/coffeeid 动作在同步请求前以原输入顺序提交，未观测先后不倒置；其他混合调度/绘图/收集配置前缀拒绝，而非默默重排。现有16动作/帧与原生持有时限仍限制；暂不与 card-proof/effect profile 混用，也不加入离线决策带。若点击已真实发生后才丢失租约，宿主报告失败并终止，不伪称点击未发生、不重做。

转换器只在指针结果严格作为布尔判断的情形映射：直接 if/while 判断、与 nullptr 比较、局部 auto 变量唯一后续用途为 null 判断；另以完整函数体摘要和所有调用用途审查的一种原 lambda 指针返回改为 bool。未知指针解引用、存储仍报阻塞。需要显式 `--adapt-observations`，报告清楚 bool/native ACK 与原版指针的语义差异。

真实GL独立预成泳池：原生tick1先普通铲除R2C3，连续5次确认种卡：向日葵 planted、同卡 seed-not-ready、未选炮 card-not-selected、泳池无荷叶 illegal-cell:NotOnWater、9号卡普通豌豆 planted。6/6真实终结回执全部同tick1；下一真实tick2旧坚果 ID825 已消失、向日葵 ID845 出现。确认前尚无铲除 ACK，确认后仍不改旧帧；无假指针。四次独立实机负例：主动撤销持有、超过2秒原生持有窗口、已真实发生点击后撤销持有（一次 actual click/真实植物存在但不给C++假成功回复）、不支持的调度前缀。另用stub模拟暂停/离场/ACK超时、错误epoch、错误ID、pending等，非物理用户切窗实测。

测试：`tests/machine-control/AvZ2ConfirmedCard/check.py` 4组含多子项，`live.py` 真正序列，`negative.py` 4真实负例；源码转换17项、既有host9/菜单7/离线回放9全部通过。固定14份转换后依然8/14严格C++23语法+链接，但诊断87→83，新增解决3份脚本同步布尔用卡缺口；未运行第三方原文，未合并/推送/发布。其原始未改文件仍6/14；剩6份转换编译阻塞，重点私有回放/强制操作等。

**当前运行安全边界（2026-12-28）：** 固定样本 alterit、artificialabyss、pokey8、shallow_dream、jing_dian_2 的活跃 SaveLoad/SL 路径包含原版文件滚动备份及覆盖，使用固定原版路径/档名。此前静态编译+链接矩阵只验证语法链接，绝不是允许执行这些原版文件操作；不要启动转换后仍含主动原版文件复制的脚本或把它指向玩家存档。完整原生历史恢复与随机延续不可据此宣称。专用显式拒绝现已提供，五个完整固定样本仅可进行编译审计，不允许输出可执行转换文件；隔离存档映射另行验证。详见 LEGACY-SAVE-RING-GATE.zh-CN.md。

### 如何读转换结果（R4.4.1 后续独立审查）
`mapped` 只表示本次已知规则没有留下阻断项，不表示识别了所有 C++ API、编译成功或运行通过。先在新目录生成副本并保留原件，再针对实际使用的编译器严格编译和链接；运行语义仍要独立回归。宏定义内、限定名或运算符优先级不明的写法保留并要求人工核对，不应手动删掉错误来强行使用。

普通 worker 没有注入进程退出事件（`AOnBeforeExit`）；`AOnAfterInject` 仅能在显式协商时作为 worker 启动钩子；`ASetWavelength` 需要专用私有时序配置。这三者不能按普通模式兼容来验收。

固定原作者目录的 `compile_full_port.py` 用 `CXX` 指定编译器（默认 `g++`）。通过标准为 C++20/23 的 default、DEMO 均能严格编译链接、TEST 因已知不支持而被明确拒绝。该入口不运行原作者程序。历史样本检查器必须找齐全部六个固定输入；零样本不是通过。

### 炮阵兼容检查
通用 AvZ2 `source_map.py` 不会把旧 AvZ1 `pao_operator` 的已知炮列表、发炮、恢复发炮、屋顶发炮及补炮操作默认为可运行。它们应采用已独立审查的历史转换器及对应入口；通用输出默认拒绝，显式部分输出也仍是待审核状态。对于已知 `aCobManager` 或 `ACobManager::` 公开炮调用以及 `AGetCobRecoverTime`，转换报告提示实际原生回执、观测冷却、屋顶空目标名义时序与补炮权限；保持源码拼写，不猜测其他对象成员和自定义类。该报告不是 C++ 解析器，任意自定义实例或别名仍须严格编译和实际游戏回归。
第二轮补充：直接声明的 `ACobManager` 局部/成员实例在类型声明处提示，而非猜测后续同名成员的静态类型；显式 `AvZ::PaoOperator` 或引入 AvZ 命名空间的该历史类型不能假作 AvZ2。未知对象的 `pao_operator`、`RoofFire` 等同名成员和不明命名空间保留，不主动误判为旧 API。显式 DSL include 即使遇到 BOM、指令前注释及 %: 拼写，也会识别已知炮缩写，保留宏与原文字节。显式 `AvZNext::ScheduleRawFire` 需核对调度时刻、当前可见源格与终结回执；未来波次预约按格执行，不固定原植物 ControlId，不能等同于绑定身份的屋顶/恢复操作。此规则不解析任意 C++ 类型别名、复杂名称查找或间接动态调用。

### R61 公共接口边界诊断及 AKey 可选增量
当前未移植 AGetGraves、AGameIsPaused、AClickGrid、AClickSeed、ALeftClick、ASetAdvancedPause、ASetUpdateWindow、AWaitUntil、AReplay，转换器对已识别的直接调用/类型输出 blocked，不再默认 mapped。ASetWaveZombies 仅精确出怪编译宏+启动配置；ASetGameSpeed 是主机节奏，不写原生游戏速度；AWaitForFight() 只在 --active-script 已进入实际战斗时有效，原 bool/skip 参数拒绝；AItem/aAliveItemFilter 只允许 --visible-items 的真实当前可见掉落。
可选 AKey 是 std::uint32_t（与 241030 类型一致），只新增两参数 AConnect(AKey('K'), callback) 到已有游戏焦点内首次按下事件队列回调。A-Z 大写虚拟键和 0-9；宽值先检查再转换，小写数值不是原版大写虚拟键，拒绝，不监听外部程序。启动时需要 --board-keys --exact-sync；不实现原版 GLOBAL、优先级、重复/战斗中动态绑定、功能键/组合键、全局按键。未知或非法键明确失败，现有 char 重载不改。源报告是词法诊断，局部同名未必是原API，不是完整 C++ 解析，必须正式编译和实际运行验收。

重载以精确 AKey 类型为约束，既有 ATime、条件回调、char 和其他已支持参数不被抢占。原版虚拟键是前台按下状态轮询，R61 默认桥保留游戏自己的首次按下事件队列，即使同观察帧释放也可能回调；R62另提供严格模式，不能声称原键时序或全局触发逐拍一致。

可选 ACreateRandomTypeList：每轮普通同盘精确出怪启动，编译 PVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT，host --random-roster-list --legacy-exact-roster --preview-roster --select-cards --background --exact-sync --fight-hooks；当前游戏配置仅实际 pool/fog/roof chooser 可提供同 ticket 场地值，拒绝未知场地、跨场和跨盘。返回本地列表，不修改游戏；需原生合法 ASetZombies 注册，实际分布/出生以回执为准。原版限制按241030源代码实现但仅共同支持类型、SDK随机源，不追求原随机顺序或任意场景内调用。

### R62 同盘随机列表多轮
--random-roster-list 可与 --max-rounds N（1–20）和可选 --persist-rounds 一起使用，必须保留普通 --legacy-exact-roster --preview-roster --select-cards --background --exact-sync --fight-hooks。每轮新原生 settled chooser ticket/boardSession/round/epoch/fieldScene，经既有成对 exact 名单读回和新票据刷新校验；禁止旧票据、未确认终局、跳轮、换盘/场地或私有组合同盘继续。SDK 清掉旧场景上下文，持久模式本地另存上一轮签名仅用于拒绝错误序列；每轮 STARTFIELD2 独立输送。旧版 STARTFIELD 只保留单轮接口。AvZNext::GetRandomRosterChooserContext() 在明确启动窗口返回只读公开选卡上下文，用于策略自定本地随机种子；SDK 不自动改游戏或脚本随机源。新旧 worker 均应重新编译，不用旧二进制猜协议。

### R62 AKey 严格按下（更正 R61 释放沿描述）
R61 WidgetManager 的队列原本在首次 KeyDown 时入队，不是松开；只是观察帧前已经松开也可能分发。R62 --board-key-press 配合 --board-keys --exact-sync 显式启用 typed AKey 严格观察：首次按下且观察时仍按住、游戏实际棋盘焦点有效才触发，丢弃该帧快速点放、自动重复及跨失焦陈旧事件。普通 char/int 和 Q取消仍走旧队列；未启用该参数时完全保留旧行为。实际验证使用游戏自身 WidgetManager 事件，不宣称物理键盘/系统全局钩子/人工Alt+Tab或精确复制原版Windows轮询。
