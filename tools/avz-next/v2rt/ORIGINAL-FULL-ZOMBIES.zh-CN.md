# 原版全局存活僵尸视图（独立私有兼容测试）

默认机器控制、训练、AI 和原普通脚本只接收可观察实体，真实雾场不向它们暴露僵尸数组，超出画面也不提供。此限制未改。原版 AvZ `aAliveZombieFilter` 等历史脚本直接遍历内存时可包含离屏活体，因此需要独立私有、明确授权、精确 held survival 的源码兼容配置。

仅在拥有授权的独立私有游戏连接上调用 `run_live(..., original_full_zombies=True, private_avz=True, private_entities=True, exact_sync=True, original_lawn_coordinates=True)`。普通 CLI 没有该选项，普通游戏也没有私有原生协议；继承环境变量不能开启 host 配置。私有数据原生查询通过单独授权、精确 epoch/tick 检查，仅回传当前已生成且未死/未进入死亡阶段、有效从波次生成的对象；不提供原始地址或写入权限。普通 `FRAME`、普通 trace 以及 `EnemiesHidden()` 保持真实值。仅该模式 `aAliveZombieFilter`、`AIsZombieExist`、`ZombieArray`、`ZombieTotal`、`ZombieCount` 用单独实际活体快照。原版 `ZombieTotal()` 是物理数组大小、`ZombieCount()` 是当前数量，两者不同。NEXT 的两个同名兼容接口在本 profile 均返回当前密集活体数量，仅可用于与此视图成对遍历；本项目原生 Board 使用 `List<Zombie>`，没有可验证的原版槽位协议，绝不把任意原版索引隐式解释成 NEXT 地址。数组是当前紧凑活体值，不等于原版物理槽位；`VisibleCount()` 在此模式表示该有意选择的全视图数量。

实际数据包括 HP/饰品、行、原版归一 X、真实 Y（也允许负的画面外Y）、当前状态及倒数、冻慢固定倒数、动画、横向判定、来源波次、native 相对速度。未知字段不填假值；`AtWave()`、`Speed()` 在未选择此授权模式时拒绝而不是推测。`IsExist/IsDead/IsDisappeared` 依据当前真实活体选择，仅当前帧有效；旧迭代器、旧动画及旧存活状态不能当新观察。不改变任何普通动作的合法性判定，不能授权对隐藏格修改。原版可写引用/真实内存栈位、已死亡槽位、切场UI对象及所有原版内部数据并非此视图目标。
