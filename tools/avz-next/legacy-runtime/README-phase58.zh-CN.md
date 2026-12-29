# 200915 动态传统四炮：独立源码迁移

固定 SDK a02205b9c4780ecff72a25431b1fe517cceb718c；原作者历史 release 82d02d71faff6119b2d37be67140c893a933ce44，固定样本原始 SHA256 015cea1e4a7f713566b4eb9650d31a6eaa3dd179f80d2297a0f28b04bbcb1bf9。此目录不含第三方源代码或原版编译产物。

以前的静态 converter 仍不会把该样本误作普通静态脚本。由用户自行提供固定输入并显式同意独立私有动态迁移：

    python dynamic_convert.py /path/to/source.cpp --output /new/converted.cpp --accept-dynamic-private-port

可以另外指定 --reverse-ledger /new/local-inverse.json，生成用户本机的反向字节差量；它包含原用户输入的必要片段，不应分发或上传。恢复命令：

    python dynamic_convert.py /new/converted.cpp --restore-ledger /new/local-inverse.json --output /new/restored.cpp

恢复必须验证原始精确 SHA，源文件始终保持不变。程序同时输出每一步明确变换及 SHA，拒绝未知输入、无明确批准及覆盖已有文件。

## 动态迁移

- 原版 WaitUntil 使用阻塞游戏主循环的 Script 线程恢复。转换将四个 WaitUntil 明确改成 co_await ATime，原始 DealWave 函数体在转换时从用户输入提取并移到唯一调用处（体 SHA256 38416d535aa70592846c14829bf52637936be3a43e2b33d693d089fe1e5038bd）；20波动态处理循环放入一个拥有生命周期的 ACoLaunch。普通启动队列及两个周期回调仍保留。所有改动可审计，不静默跳过。
- 真实当前私有只读生命实体投影含原生 OneHp；未知装甲抛异常，不以0伪装。旧 raw mainObject 数组改为拥有当前帧值，epoch/tick 验证拒绝跨帧访问。
- 旧 cannon 索引可能为 -1/-2 时原代码直接内存越界，迁移明确跳过无炮索引，不臆造炮；只使用实际 native state 37。
- 同 tick 铲种转真正合法动作，顺序保留；真实终态 ACK 才能结束。错过等待时刻明确失败而非假推进。
- 限制：私有活体紧凑顺序并非原版地址顺序；同 x 平手采用 NEXT 实体枚举顺序；普通隐藏字段不泄漏，实际用户脚本全程尚未执行；原版内部不同线程优先次序不承诺等价；焦点战斗内 Q 关闭有效但主菜单关闭仍缺口；动态快照不是可写原版内存。

## 验证

两份标准 C++20/C++23 严格语法+链接成功，共2/2，原始第三方执行0；保真转换审计 4个等待、动作调用数量一致、可逆字节恢复、篡改输入/输出及覆盖拒绝。自编 wire 测试 C++20/23 两份均覆盖两个明确等待、真实 private armour 值/离屏生命存在、native cannon state、同tick Shovel→Card、4个跨帧陈旧视图拒绝；缺装甲、缺时间窗口、缺终态ACK拒绝。

上述 wire 是独立合成协议，不是该原版脚本实机。实机验证需要显式隔离私有本地场景、exact sync、私有有序出怪和早期 preserveFlagBungees=true、真实 entity armour、native seed cooldown/cobs/cob-state、fight hooks、board keys、Q close、maid profile；不要对普通游戏、玩家正式存档或普通AI启用。编译须使用程序输出的两项显式定义。
