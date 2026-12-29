# 原版 AVZ 草坪格中心的完整静态映射（显式、仅离线）

天然雾场中 NEXT 普通格中心投影只返回当前可见列，故普通 `AGridToCoordinate` 对右侧未知列拒绝。这对于普通/AI 观察正确；原版静态格中心几何兼容只在明确的隔离本地范围内补足。

在可信本地宿主 API `host.run_live(..., private_avz=True, exact_sync=True, original_lawn_coordinates=True, original_full_grid=True)` 选择。非私有构建不注册此端点，私有构建未获授权、非生存/非 active、未持有精确 tick、过期帧或 malformed 参数拒绝。默认普通 CLI 和 AI 不开启。无需关闭雾。

- 原生返回当前 `Board.GridToPixelX/Y + 40` 的完整 45 或 54 格中心；公开格中心和 `EnemiesHidden` 完全不改。只暴露静态几何，不读取植物、僵尸、地块冷却、冰道、核坑或未来状态，不赋予对隐藏格的动作权限。
- 宿主严格验证 epoch/tick、状态、行列顺序、数目、整数范围、与所有原公开格一致，以及原版 80 像素格距；用独立 `PRIVATEGRID/PGCEN` 帧给 worker，不进入普通 trace。SDK 双向 handshake，旧协议缺记录、错 epoch/tick、重复、不一致或未授权记录均拒绝。
- SDK 仅在该 profile 中以只读独立网格替代 `AGridToCoordinate` 的查表来源；原版逻辑偏移仍从至少两列实际公开原生格推导，不用硬编码100。普通路径依旧拒绝未知格；原有种植、炮、拾取及任何 native ACK 规则不变。
- 这里不意味着原游戏任意地图/版本的几何全兼容，天然雾池 54 格实际测试为主；多地图、缩放与其他原版接口需独立证明。
