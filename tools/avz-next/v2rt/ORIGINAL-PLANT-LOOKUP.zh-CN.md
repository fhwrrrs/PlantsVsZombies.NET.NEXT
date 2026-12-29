# 原版植物层查询语义（独立显式 profile）

原版固定源码 `vector-wlc/AsmVsZombies@b964abcc83fffcaa55334a3253abb6781b02772f` 的 `inc/avz_memory.h:22–49` 和 `src/avz_memory.cpp:40–94` 表明：

- 单项默认 `type=-1` 只查普通主植物，跳过南瓜、花盆、荷叶、咖啡豆。
- 指定普通类型，如果首先遇到另一个普通类型，占格为 `-2`；未发现相符且无普通占格为 `-1`。四种支撑层精确指定则只找该层，不以其它普通植物冒充 `-2`。
- 批量 `AGetPlantIndices` 按原调用约定将同格的每次相关观察结果覆盖先前结果，重复请求格均写入；它显式接收类型，并不把 `-1` 当单项的 wildcard。结果向量和引用输出重载一致；`AGetPlantPtrs` 将负索引转换为空，保留重复格。

宿主内部明确设置 `run_live(..., private_avz=True, private_entities=True, exact_sync=True, original_lawn_coordinates=True, original_plant_lookup=True)` 才激活，旧脚本托管仅在明确兼容场景中使用。没有公开 CLI 隐式启用；普通调用默认不变，不新增私有信息读取或动作许可。编译并不等于已执行原作者脚本。

本方案复用当前真实原生 held frame 的 `privatePlants` 列表排序，逐行交叉核对公开植物 ID/类型/格/HP，返回的索引仍然只绑定当前普通密集 `PlantArray`；不是原版 DataArray 物理槽位或地址。NEXT 原生 Board 使用 `List<Plant>` 而非原版稀疏槽位，因此历史原版内存分配顺序/原始 index ABI 不等价。合法单普通主株与各支撑层查询具备可验证语义；合成多普通株用真实/NEXT 列表顺序说明单项优先和批量覆盖差异。私有植物在公开视图中缺失时该格明确拒绝查询，不把缺失伪造为空。植物完整原版字段和全植物投影需独立实现，不在此桥中扩大读取权限。

### 密集索引的严格生命周期

原版 profile 的 `AMainObject::PlantArray()` 值或其复制只允许在取得它的回调 epoch/tick 内调用 `Count()` 或 `operator[]`；跨帧明确拒绝。普通 profile 仍允许读其原有历史快照；`Count()` 不再声明 noexcept（为同一个返回类型的兼容 profile 抛出失效诊断），普通调用结果/历史语义未变。

`AGetPlantIndex/Indices` 仍返回传统 `int`，不能凭该数值检测是否来自过去；**禁止保存旧 int 后与新帧数组混用**，并不提供原版物理槽位兼容。已固定的 LiangYi `processor.h:297–314` 为同次 UsePumpkin 调用获取索引再立即读取的审计形态，而 alterit/H2O 相关调用以同帧存在/位置判断为主，不授权其他跨帧存储用法。

显式安全方式：在当前原版 profile 的数组上用 `HandleAt(index)` 得到不可由任意整数直接构造的 `AvZNext::PlantObservationHandle`（真实 ID+epoch+tick），用 `AvZNext::ResolvePlantHandle(handle)` 读取当前值；过期 handle 拒绝，不自动重绑定或授权动作。需要未来持续观察时应每次按合法当前位置/类型重新获取，或另行实现明确身份重查语义。它不是原内存地址，也不保证原种植物永久存在。
