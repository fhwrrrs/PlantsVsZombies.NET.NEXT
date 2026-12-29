# AvZ2 241030 战斗帧运行器：独立源兼容子集

本变更独立实现普通战斗模式的 ATickRunner / ATickRunnerWithNoStart、句柄状态和相对于 AConnect 的调度顺序。不是原注入 ABI、不读取原内存、不扩展游戏 SDK 的隐藏信息，也不增加特殊加速、逐 tick 锁步或 TAS。

## 参考及实际行为

核对的是 [官方 2.8.2 发布 commit b964abcc83fffcaa55334a3253abb6781b02772f](https://github.com/vector-wlc/AsmVsZombies/commit/b964abcc83fffcaa55334a3253abb6781b02772f)，而非最新版的头：

|只读原始文件|所核对的事实|
|---|---|
|[inc/avz_tick_runner.h:138–242](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_tick_runner.h#L138-L242)|原公开 RunMode 为 ONLY_FIGHT、GLOBAL、AFTER_INJECT、__COUNT；不是较新 SDK 的 PAINT。Start 有 operation、默认 ONLY_FIGHT 与默认 priority=0；重复 Start 不替换仍运行或暂停的操作；runner 不可复制/移动，析构 Stop。|
|[inc/avz_tick_runner.h:99–135](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_tick_runner.h#L99-L135) 与 [src/avz_tick_runner.cpp:3–10](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_tick_runner.cpp#L3-L10)|优先级宽度 41、以数组正方向遍历，合法范围 [-20,20]，数值越小越先。|
|[src/avz_tick_runner.cpp:58–91](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_tick_runner.cpp#L58-L91)|已停止时 IsPaused 为真；Pause 不重新创建操作；GoOn 不复活停止的操作；Stop 幂等。|
|[inc/avz_connector.h:115–129](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_connector.h#L115-L129)|条件 AConnect 默认进入与 runner 同一战斗管理器、默认 priority=0；条件为真才执行。|
|[src/avz_script.cpp:91–107](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_script.cpp#L91-L107)|真实 GameClock 战斗帧只执行一次：时间操作 → GLOBAL → ONLY_FIGHT。|

为复核版本，以上四个原文件只读字节 SHA256 依次为：

- avz_tick_runner.h: 473d23852ae885d9552aa12b9f34368b20ded3b1304aeb6b2f1ec5a1d817ecf8
- avz_tick_runner.cpp: 3716b4291f8695efeb80644a7b706db319e8e3b2986b52c423a74ca15a3583b1
- avz_connector.h: 1d2d19f7ae80c9cc19a2f9aa6a137b93e041922d10030d025526ab8fce0cac82
- avz_script.cpp: 6f13c5b203330e18a08ed9bda81d0a8e197e6f4730a5c5ce330d64e612a6e608

没有将参考实现编译进 NEXT。

## NEXT 明确支持/不支持什么

- 普通模式只支持 ONLY_FIGHT 上**实际观察到的活动战斗帧**；单个 tick 的重复观察不得重复执行。Start/构造只登记操作，不同步执行回调。若时间操作在本观察帧创建 runner，则它进入当帧随后战斗队列；战斗队列执行中创建的 runner 要到下一次新的观察才可能运行。
- 时间连接先于战斗队列；在同一个战斗队列，runner 和条件 AConnect 均按 [-20,20] 数值升序。包括 FE 使用的 -1。相同优先级采用 NEXT 确定性的登记顺序；原版的对象池槽位复用/执行中插入时机并不在这里模拟。不是与原版每一个调度边界完全一致的保证。
- Start、Stop、Pause、GoOn、IsPaused、IsStopped、构造注册、析构自动停止、不可移动/复制的 owning runner 均可用。已激活或暂停时再次 Start 明确告警且保留旧操作；停止后 GoOn 告警而不复活，重新 Start 才登记新操作。可复制的非拥有句柄能看到同一登记对象的状态；旧句柄不会误控重启后的新登记。
- GLOBAL、AFTER_INJECT、越界优先级一律抛出明确异常。没有为了仿老框架而复现旧代码参数检查漏洞。第五阶段以前仅支持同步 void；第六阶段现支持直接 coroutine 回调以及 timed bool session，安全生命周期、原例编译与实测范围见 [AVZ2-EVENTS.md](AVZ2-EVENTS.md)。既有独立 AConnect/ACoLaunch 协程功能保持。
- 观察可能漏掉真实 game tick，退出时也不回放历史遗漏；不控制游戏时钟、不阻塞游戏以逼出所有 tick。该功能不能当成精确 TAS 或整轮自动挂机关卡的验证。

## 可重复测试

    python3 tests/machine-control/AvZ2Runner/check.py
    python3 tests/machine-control/AvZ2Sdk/test_runtime.py

第一项真实构建 C++20 的实际 NEXT SDK 外置 runner 可执行体，用自写 FRAME/END 线协议发送 7 个帧、5 个不同 tick，包含两次重复观测。验证时间阶段顺序、优先级 -20/-3/-2/-1/0/5/10/20、与条件连接同队列及同优先级顺序、登记与首次执行区别、战斗阶段中新增的 runner 延迟、暂停/复行/停止/重新开始、旧非拥有句柄失效、析构取消、已停止对象生命周期、拒绝无效模式和优先级、300 次临时创建不耗尽槽位。运行已通过；既有 SDK 5 项回归亦通过。这是独立真实协议执行器测试，不是原版游戏逐 tick A/B 或 FE 完整通关。

原件的实际 Processor::_EnterFight（processor.h:528–556）、_ExitFight（558–561）对 541–555 处的真实 runner 调用，另可用此只读精确范围检查：

    python3 tests/machine-control/AvZ2Runner/check_fe_runner.py /path/to/pinned/FE/source

该测试只取原件完整的方法与使用的类边界、成员及纯辅助函数；不编造 AStateHook、危险格/补阵观察函数，不编译插件。不应声称完整 Processor/FE 已通过：所依赖的生命周期 hook、原策略、雾中观测和原版数据不可假装存在。具体失败诊断由程序输出。

实际原件片段预检对 SDK 头 SHA256 3fd0a1740557d27d2a10064cd65d67032ee0cc0178473dc9c95a211418e56da8 返回 exit 1：原 AStateHook 不存在，override 无对应基类；还缺 __AMoveToTop、_Observe、_GetDangerGridVec、_RemovePumpkin、_AutoBlover、_FixFumeShroom、_Fodder、_FixPumpkin 的完整依赖。原 RemoveDuplicates 对 AGrid 的实例化亦未通过（std::hash<AGrid> 等未提供）。这不是单凭函数名统计的推断；是原方法的真实编译诊断。Start 调用的 -1 不再是缺失函数或优先级问题，但完整 FE 仍阻塞。
