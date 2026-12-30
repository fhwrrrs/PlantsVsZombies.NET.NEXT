# 炮阵兼容边界和验收（C++20/23 实时 SDK）

这份说明只讨论 PvZ NEXT 游戏内的玉米炮；旧 AvZ1 计划入口和固定历史端口是独立接口，不应把编译通过当作原作者整局通过。

## API 与时钟

- 普通模式需要 `--cobs`，实时以 `--exact-sync` 才能核验逐 tick 的合法实际操作。TIME/SPACE/PRIORITY 是选择策略，不改变原生冷却：TIME 从当前位置依序找可用炮，SPACE 不跳过当前选中位，PRIORITY 依固定列表顺序。优先/循环表中的源是**左侧一格坐标**，炮实际占两格；不要用右格、过期指针或原版内存索引作身份。
- `Fire`/`RecoverFire` 的返回索引仅代表本地选炮/提出请求，**不是发炮成功**。追踪每个请求 ID 及真实终结 ACK。在等待中不要改用另一门炮去冒充成功。列表批量发炮不是原子事务；逐项检查。DSL 单个 packed 行参数先核验所有行；不同 timeline 项以及合法目标但不足炮的情况仍不是事务，不承诺回滚。
- `--cob-cooldown` 返回原生预测条件：已准备好是 0、可确认的剩余 tick 是正数、未知或已本地保留可为 -1、炮不存在为 INT_MIN。不能拿这两个哨兵值直接做冷却/最早炮算术。Ready 状态、可点击状态、真正发炮/落点是不同证据。运行时局部保留阻止同源并行请求，实际恢复等待绑定 ControlId。损失旧炮、重建新炮后必须用新观测获取身份。
- `ScheduleRawFire` 仅对当前已观察源的合法未来波时排程，目标列编码与立即发炮一致。当前波时调度本身按格处理，**不锁定初次观测炮 ID**。若炮在截止时间前被替换，同格另一门可成为执行源；依赖“同一株”不可把本接口当成已证明。独立第三轮 C++20/23 合成协议已经明确呈现原 ID11 → 同格 ID99、原预约仅含坐标、终结 fired 仍获正常完成；这证明 wire 不绑定植物，不是实机重建后已发炮的证据。屋顶的绝对 tick 调度与 rawrecover 则显式携带原生 ControlId，替换拒绝。未经明确证明不要改变既有接口或私有权限。
- DSL 的 P/PP/D/DD 依据名义落点时序建立动作，平地/屋顶有不同补偿；障碍、实际碰撞、帧观察与弹着的时间可能相差。屋顶空目标名义补偿不是碰撞时钟保证。Slope/Flat 仅为对应源区的选择，不是完整原版弹道复刻。对高级策略必须同时核对原生 ACK、实际炮源、真实爆炸事件和波锚。
- 普通 `Plant`/`FixLatest` 依合法选卡、原生阳光、支撑物、冷却与终结回执逐步重建。FixLatest 还要等待真实发射、同炮身份和弹已释放；不能将新建炮当成立即 Ready，也不能自动补资源。不同波时自然出怪与用户策略仍可能丢炮。已停止的 runner 不能登记新的补炮任务；正常独立回调可在未丢原炮时核对实际现有状态。取消已启动的补炮不意味着恢复此前已经由原生执行的铲种。
- 通用转换器只识别明确词法结构。旧 `pao_operator` 需要走对应历史端口，不能导出为假装普通 C++20 SDK 直接可用。现代炮调用仍需按采用的 profile / ACK / 语义审查，报告的 mapped 不等于编译和运行。

## 生命周期：释放同步租约不等于撤销原生队列

在普通生产宿主与真实游戏中，已被原生接受的未来动作可能在 worker 异常退出后仍执行，只要其父控制客户端继续连接。实测 host EOF / sync end 已释放同步租约，但原生先前的 pending 炮单随后真实 fired。因此不能把 worker 报错当作全队列取消。程序希望完全停止时要真实关闭其父控制会话，不是只杀子 worker。在完整父 stdio 断开后，独立只读 QA 观察实际游戏继续更新并越过未来动作期限，未发炮；断开后不可能重查 ACK，不声称拿到了取消回执。
正常UI暂停则导致原生 epoch 改变，旧队列终结为 cancelled-state-changed；恢复后旧 epoch 请求明确 stale-epoch。已出手动作与未派发动作要分别核对。仅记录现实的现有契约，不增加强制取消/自动恢复的行为。

## 快速回归

```sh
python tests/machine-control/AvZ2CobAim/wire.py /tmp/cob-aim.json
python tests/machine-control/AvZ2Cob/check.py
python tests/machine-control/AvZ2CobState/wire.py
python tests/machine-control/AvZ2CobCountdown/wire.py
python tests/machine-control/AvZ2SourceMap/check.py
```

这些启动真实 C++ standalone worker，但观测输入由第一方构造，不计算为原生游戏证据。原生测试需要实际 PCGL Release、合法本地游戏资源、一次性测试档和对应第一方隔离驱动。不要在玩家普通存档或用户正在测试的 Windows 实例上运行。
