# AvZ2 第六阶段：真实观察帧事件兼容

独立实现，不更改原游戏逻辑、时钟、波次、随机数、存档或控制通信格式；未经授权不能操作隐藏信息。原版源码核对的是 [241030 对应 release commit b964abcc83fffcaa55334a3253abb6781b02772f](https://github.com/vector-wlc/AsmVsZombies/commit/b964abcc83fffcaa55334a3253abb6781b02772f)。

## 范围

* 原公开 [AConnect(ATime, bool callback)](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_connector.h#L94-L108) 返回 true 意味持续、false 停止。NEXT 在时间连接实际触发之后生成真实 ONLY_FIGHT session，每个新活动观察帧执行一次，false 后不再执行；重复样本不重放。原时间连接句柄只能取消尚未开始的登记，不能取消它已启动的独立 session。时间点越过而没有观察到时仍严格计入 missed；观察延时不要求虚假的精确 tick。
* `ATimeConnectHandle` 的 bool 表示登记已接受，不代表成功完成动作或当前活跃；NEXT 的 IsStopped 保留明确的当前状态。无效范围仍抛异常、错过未来时间点仍计入 missed，不能当作原版失败时立即返回 false 的全部细节模拟。
* [ATickRunner/ATickRunnerWithNoStart 直接 coroutine 操作](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_tick_runner.h#L184-L239) 及 [ACoroutineOp、ACoFunctor](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_coroutine.h#L82-L114) 的原公开形式可用。直接协程 runner 在每次新活动观察帧启动一个子任务，Pause 阻止新任务但已悬挂者仍按其等待运行；GoOn 恢复启动；Stop/析构取消尚未完成的子任务及其内部嵌套任务。此取消规则是外置 NEXT 的安全边界，与原版可独立挂起直至退出战斗的任务生命周期不强称完全一致。同步回调和独立的 ACoLaunch/AConnect 协程仍保持其旧行为。严格的 128 协程、256 连接及每帧普通操作预算仍有效。
* 不伪造原版 AStateHook 的进入/退出事件。普通活动 frame 首次观察可能是在战斗中加入，active=false 也可能是暂停、失焦；必须等宿主提供经 native roundstate 验证的真实状态边界才可移植 EnterFight/ExitFight。不存在伪造的 AOnAfterInject、Windows 键盘、句柄、游戏加速或回溯操作。原 FE 完整 Processor 生命周期依然没有全兼容。

## 可复核检查

    python3 tests/machine-control/AvZ2Events/check.py
    python3 tests/machine-control/AvZ2Runner/check.py
    python3 tests/machine-control/AvZ2Sdk/test_runtime.py
    python3 tests/machine-control/AvZ2Events/original.py /path/to/AsmVsZombies-b964abcc83fffcaa55334a3253abb6781b02772f.zip

新 C++20 测试检查准确时间触发、返回 true 的重复执行、false 收尾、取消、漏时间点、重复 frame 防重、ACoFunctor 拷贝、协程 runner 生命周期；旧 Runner 和 SDK 回归独立跑测。合成 wire 测试不是原生游戏进程。

原版官方 [inc/avz_connector.h:47–53](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_connector.h#L47-L53) 的 timed bool 小喷菇原例通过严格 C++20 语法检查。文件 SHA256 `1d2d19f7ae80c9cc19a2f9aa6a137b93e041922d10030d025526ab8fce0cac82`，原范围 SHA256 `4a16890adeec0fa9dbfdd85bc6e9a3e5f39eeca1168efdf4b32ba705eae4713f`，只去除每行注释前缀的代码范围 SHA256 `084553c95f07e1fe786fbb409ef3369b3146faa04ebc3e11bef952d480fd24f1`。原例在实际观察回调内登记（不在尚未观察游戏的外置 AScript 中读时间），没有改其普通 callback body；没有外部程序、插件或内存读写。原例在 ACard 提交后返回 false，NEXT 的实际动作仍需独立 ACK 确认，不把提交等同种植成功。

资源有授权时，独立 native 测试用真实 PoolSmoke fixture 与正常选卡、种植。Driver 必须复制到**隔离游戏输出根**（和 Content、Lawn.dll、Lawn.deps.json 同目录）：

    dotnet build tests/machine-control/PoolSmoke/PoolSmoke.csproj -c Release -p:GameDir=/path/to/game
    cp tests/machine-control/PoolSmoke/bin/Release/net10.0/PoolSmoke.dll /path/to/isolated-game/
    python3 tests/machine-control/AvZ2Events/live.py /path/to/isolated-game /path/to/isolated-game/PoolSmoke.dll /path/to/dotnet

另有原例的可选 Fog native 入口 `original.py ... --live GAME_DIR DRIVER DOTNET`，只有真正取得普通 ACK 才能宣称成功。全源、原版生命周期 hook、原版逐 tick 一致性均不在本阶段宣传范围。

若联合分支已带第六阶段 FEUseCard 的 marker fixture，可用其 `NativePool.dll` 与 `--chooser-marker`，它先确认原生 chooser readiness，再发第一条请求。普通驱动在启动时曾发生游戏日志和 `PVZCTL2` 回执同一行，引起严格协议读取器超时；这两次准备启动都没有进入 C++ 实战（第一回为 driver 资源目录不对，第二回成功进入 chooser 但首条请求超时），不能认定 native callback 成功或失败。marker 方案不放宽协议行解析。

## 第六阶段最终合板真实 Pool 结果

最终 integrated source `1b05cc72c96c69b706e2cfb61c25d00dc6654161` GL Release DLL SHA256 `51c4dac8882846ac8af5430194ed37624178e14ddc2522af60b7cf2362fc94f9`，使用 marker driver、真实选卡走隔离 Pool 入口。队列启动 marker 已确认，普通原生卡组9槽、有限初始阳光1500。仅一次真实成功连接的测试：timed bool session 三次不同观察（首 tick61、最后 tick121），false 停止；随后直接 coroutine TickRunner 启动1、完成1。C++ 宿主9观察、2请求及2回执。向日葵 R2C5 请求 tick121、实际 planted tick123；豌豆 R2C6 请求 tick169、实际 planted tick174；结束阳光1350、两棵真实可见植物。测试进程退出码0。此为**实际 SDK 的合板 native 普通动作验证**，不宣称原版第三方整份脚本实跑、精确逐 tick 或退出战斗 hook 兼容。前两次未连通且没有战斗脚本动作的启动失败仍另计；此次结束未重复测试。

冻结 JSON：`tests/machine-control/AvZ2Events/native-evidence.json`，见其中候选 DLL/源/原始日志 SHA256（日志1021字节）。

**第七阶段新增**：真实入口/退出 hooks、实战 AScript 入口与原生普通卡精确预排已另见 [README.zh-CN](v2rt/README.zh-CN.md#第七阶段真实战斗边界原版脚本入口和原生精确预排)。本文件记录此前阶段原始结论。
