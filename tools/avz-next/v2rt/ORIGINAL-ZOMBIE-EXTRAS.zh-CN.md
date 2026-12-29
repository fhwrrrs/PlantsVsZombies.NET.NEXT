# 原版僵尸局部矩形及啃食状态（显式私有、只读）

原版 AVZ2 固定 b964abcc83fffcaa55334a3253abb6781b02772f 的结构字段，与独立本地 C++ 原游戏重建 Zombie.h / Rect.h 的布局互证：

| 原版接口 | 原版结构偏移 | NEXT 真实原始字段 |
|---|---|---|
| HurtHeight() | 0x98 | mZombieRect.mHeight |
| BulletOrdinate() | 0x90 | mZombieRect.mY |
| AttackOrdinate() | 0xA0 | mZombieAttackRect.mY |
| IsEat() | 0x51 | mIsEating |

这里的三项是本体局部原始矩形，不是绝对世界坐标，也不是经水面裁剪、反向或跳跃变形后的实际碰撞矩形。负局部Y合法。不把 HurtHeight 从固定 AVZ2 中错误的注释解释成冷却。IsStealth 未作映射：原名的隐形语义与底层可见标志方向不能未经验证直接等同。

可信本地宿主 API 需完整显式选择 `private_avz=True, private_entities=True, exact_sync=True, original_lawn_coordinates=True, original_full_zombies=True, original_zombie_extras=True`。只有授权私有本地存活生存 held frame 读端点；普通游戏、AI、CLI 默认仍不启用。协议独立 PZX 记录，严格同 epoch/tick 和实际现存实体 ID 校验，原来的 PZD 原格式不变；旧 profile 访问新字段抛异常而不是 0/false。字段超出合法范围时，以明确未知保留，调用拒绝，不伪造结构值。新字段对过期值也拒绝。没有任何原版内存地址、写引用或动作许可；此端点不进入普通帧/trace。

原版接口在显式全体僵尸 AZombie 快照及私有 PrivateZombieObservation 提供。普通可见 AZombie 未提供真实新增字段时访问明确失败。旧程序若将返回字段当可写引用，不属于当前安全源码兼容范围；此实现提供只读值。
