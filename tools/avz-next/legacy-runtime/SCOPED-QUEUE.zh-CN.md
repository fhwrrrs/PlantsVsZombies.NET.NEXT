# 独立 AvZ1 有界作用域时间队列（实验源码迁移）

明确使用编译宏 `PVZNEXT_LEGACY_SCOPED_QUEUE_PORT`（或在包含 `legacy_runtime.h` 之前定义），才启用本适配。默认 legacy runtime 沿用原先仅注册时 SetTime、回调内即时执行且拒绝 SetTime 的行为。使用本适配须由受信任开发者在隔离普通 native 关卡开启现有宿主 `fight_hooks=True, exact_sync=True`；不启用私有修改模式、无系统注入、无任何游戏特性修改。C++20/23。完整原版 AvZ1 ABI、任意第三方脚本或 SimpleAvZ 模板不因此宣称兼容。

- `SetTime(int time,int wave)`、`SetTime(TimeWave)`、`Delay(int)`、`NowTime(int wave)`、`SetNowTime()`、`InsertOperation(fn,description)`、`InsertTimeOperation(...)`、`InsertGuard(bool)`。
- 注册循环的 -65535 是未知/禁止提交游标哨兵，不是实际原生时刻；只有宿主已观察的 wave anchor / confirmed lead 才可用于当前时刻。跨波较早负时刻限制：首波 -1800、旗波 -750、其余 -200，超界拒绝；不推测旧波长，不写原生时间。
- 独立队列在 fresh native fight frame 的 BeforeTick 阶段运行，先于普通 v2 time/battle runner；同一观测时刻按注册顺序进行。当前时刻的插入和显式 direct guard 同步调用；未来项保留至同一精确观测时刻。原版队列允许已经逾期的项运行和旧的波长折算，此处故意拒绝无法证明的时序，不能假称原版等价。跨波重排的原引擎 tie-breaking 未证明；本映射采用固定注册顺序。
- 每个本队列 callback 都有独立游标（需明确设置）。嵌套同步调用 RAII 恢复调用方的游标和 guard；回调退出/异常不遗留 direct 状态。外部普通 AConnect/TickRunner callback 不得隐式借注册游标，也不能调用本队列 SetTime；只有显式 live direct guard 可以在该外部回调直接 dispatch。未知/无游标、direct 中 SetTime、无实际帧、过期、缺失 fight-hooks、溢出均拒绝。没有虚构物体、时刻或动作终态。
- 4096 待执行项上限、每真实逻辑帧最多64个 callback；已知超量在该帧启动之前拒绝，嵌套超量会在上限处拒绝（之前真实动作不可撤销）。游戏输入的独立原生请求上限/ACK策略保持现状。退出真实战斗会清空未执行队列；脚本 stop 后不再派发，断连/取消不假装真实战斗退出。
- 该适配保留原有普通 Card/Shovel 等线路，不增加 native 行/坐标、出怪、伤害、资源、时间或存档改写能力。尚不支持原版强制回跳、闭塞 WaitUntil、通用 raw memory、任意历史 cursor 继承、动态跨 worker 队列续接。宿主必须使用 exact_sync，跳过真实帧会拒绝已知失期动作，不能以当前帧发送错时动作。

## 测试入口

`tests/machine-control/AvZ1ScopedQueue/wire.py <output.json>`：自编 C++20/23 strict wire 场景；使用 `live.py <ordinary-game-dir> <MaintenanceSmoke.dll> <dotnet> <output.json>` 测试实际 native 普通见证（隔离临时档），无需第三方源或私有 profile。
