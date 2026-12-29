# 显式同持有 tick 的可见层铲除迁移

普通默认接口和旧 `-DAVZNEXT_MAP_DIRECT_REMOVAL_TO_SHOVEL` 保持原来的快照选目标。新增独立可信本地私有兼容迁移：
`-DAVZNEXT_MAP_DIRECT_REMOVAL_TO_HELD_SHOVEL`（互斥旧宏），并由已授权的隔离生存局宿主 `run_live(... private_avz=True,exact_sync=True,held_removal=True)` 显式协商。普通命令行不启用新私有profile；不能绕过隔离新目录、原生可见和普通点击规则。

- 在当前回调中的普通 card/shovel/cardany/coffeeid 前缀按原顺序通过现有 sync nowop 真实 dispatch，每个核对原生同一持有 epoch/tick、终态 ACK；不支持的混合前缀或以前尚未确认的动作明确拒绝。前缀真实失败时，本次回调后续同帧移除一律明确 prefix-failed，避免误删旧株。这是有意安全迁移边界：原版直接删除可能在种植失败后仍删掉旧株，此语义不支持。前缀实际ACK仍于下一帧按现有普通协议送回。
- 只有完全可见的当前原生目标格、未暂停、无模态/拖拽、当前真实持有生存棋盘/epoch/tick才允许独立读现有植物层。按原有优先列表选唯一真实实体（包含可见真实类型/ControlId），不读取旧缓存帧或私有不可见株；若完整格仍存在不可见活层则拒绝。空格/无候选为空，歧义、隐藏、过期、失活及容量是独立拒绝，全部不派发原生动作、不分配请求ID、不虚构ACK。
- 实际只用现有 identity-bound 普通UI铲子。目标/类型发生变化、外层不可由普通UI点击、冷却/资源/遮挡等真实拒绝均不冒充成功；真实终态才产生新rid，返回实际终态。传输异常/ACK缺失不重试不确定点击，不继续执行移除。不会直接 Die 或扩大普通铲子许可。
- `AvZNext::HeldPriorityShovel(row,col[,priorities])` 返回 `HeldRemovalResult`（status、optional真实request、type、identity、result）。dispatched 时 `Ack(*request)` 已有真实终态；其他状态没有请求和结果。原名 ARemovePlant 仍 void；未派发拒绝有 stderr 诊断。列表预校验全部格/优先级/重复单元及总额度（最多16次查询/普通操作每回调）；已执行项不承诺原子回滚，真实ID才占 serial。空查询亦受限额防止无界循环。
- 普通 C++ `AGetPlantPtr`/同回调快照并未重建或伪造新对象，只有独立查询确知新真实 identity。下一实际native frame 才更新普通值视图。原本依赖原版地址、隐藏目标、立即直接删除、任意层直接删除或失败后继续删旧实体的代码仍不全面语义相同。
- 兼容测试只用自行编写的受信 native fixture 和四份固定 Dicot 本地编译链接（原始文件不变），不会执行第三方编译产物。程序中的测试专用歧义驱动仅显式一次性设置两个同格测试对象，禁止用于普通场景。
