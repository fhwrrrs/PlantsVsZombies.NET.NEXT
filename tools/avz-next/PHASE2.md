# AvZ C++ 源码兼容：第二阶段

**支持的是一部分经过核验的 AvZ 1 221001 源码语义，不是通用 AvZ1/AvZ2 或二进制插件兼容层。** 本阶段用玩家自备资源跑了真实日间泳池及夜雾泳池的基础功能，验证脚本能通过游戏原有操作选卡、按波次种植、发炮和存冰。C++ 侧自写，游戏只接收有界的操作数据，不加载原生脚本 DLL 或执行外部插件。

## 能怎样使用

|功能|可验证承诺|限制|
|---|---|---|
|普通选卡|按脚本顺序从游戏原有卡片选择器加入、删除，模仿冰也使用原选择器；合法卡组选满后才可开始|保留锁卡、已选卡、重复模仿、容量限制以及原版建议/警告弹窗。弹窗出现时停止，让玩家决定|
|波次负提前量|在选卡界面登记一次操作表；只交给**这个棋盘**。下一波的真实刷新倒计时一旦确定，就可在指定负时间执行；相同 tick 的命令按登记顺序|不是猜测一波持续多少秒。普通生存模式内，首波计时需确认不会受血量触发；后续一般只承诺锁定后的最后 200cs，旗帜警告以原生倒计时为准。时间错过就报 missed-lead，绝不事后补种。未覆盖所有模式或原版逐 tick 等价|
|玉米炮|rawPao 指定炮、pao 默认 TIME 炮序、recoverPao 等自然装好；支持独立炮列表、自动发现（行后列）、两位小数准星。通过游戏原有点炮和点目标的流程并核对实际开炮，非准备状态及禁区拒绝|默认 TIME 按上次成功发射后的位置循环搜下一门能用的炮。recover 等待当前列表的真实成熟；本阶段未实现原版为多个同时等待操作跨列表预留炮的完整竞争语义；存在等待中的恢复炮时，其他并发炮命令保守返回 cob-reservation-unsupported 而不是悄悄抢炮，输入目标限 0.50–9.50 列、以 0.01 列表示，普通控件仍有像素取整。未支持屋顶飞行时间和 SPACE 模式|
|冰库|ice_filler.start 依顺序查找空格，使用普通冰和所选择的模仿冰；coffee 反向找已变身且睡眠的可唤醒冰菇；实际扣阳光、保留冷却|只针对日间可存冰棋盘。控制器从不改唤醒/激活时间；**不冒充 Ice3(298) 精确机制**。切换关卡或激活状态即清除冰库配置|
|实时 AI|v2 读取同一 tick 的可见场面；nowop 带 epoch/tick/最大年龄；有真实结果回执；普通 v1 仍可使用|不同进程的请求不能保证抢在一帧之内；过期必须再读快照。渲染帧率不是游戏计时。关闭控制接口时没有后台执行脚本|

## 协议和复验

- 启动 `-machine-control=stdio-v2`。保留阶段一 `NEXT-AVZ-PLAN 1`；需要选卡、负提前量或扩展动作时由同一 C++17 兼容头输出 `NEXT-AVZ-PLAN 2`。主机先检查 capability，再选择真实卡组、确保操作已登记，最后做正常开局。不接受第三方可执行文件作为主机输入。
- `deckstate` → `deckpick seed` / `deckremove slot` / `deckstart`。 `stage begin` → `stage add wave offset verb ...` → `stage arm`，或 `stage abort`。每局最多 256 条待执行操作。
- `waveop epoch wave signedOffset verb ...` 和 `nowop epoch observedTick maxAge verb ...` 支持 card/list/auto/rawcob/fire/recover/ice/coffee；`cobs` 显示真实可见炮械的阶段；`ack ID` 等待 planted/fired 等而非把 queued 当作成功。
- 区分真实玩家场景与 QA 夹具：PoolSmoke 为**新建的隔离存档**准备已解锁冒险的游戏进度、9 槽、模仿者与玉米炮购买标记，并放入两门真实炮和有限阳光。**这不是从零合法建立的阵、不是凭空在正式游戏造炮、也不是完整通关。** 后续选卡、发波、种植、冷却、发射、弹道及冰菇消耗均用真实游戏更新；生产库不含这段初始化。游戏资源、存档和第三方源文件不在仓库。
- 构建：分别 `dotnet build Lawn_PCGL/Lawn_PCGL.csproj -c Release` 与 `dotnet build Lawn_PCVK/Lawn_PCVK.csproj -c Release`。单测：`dotnet run --project tests/machine-control/WaveProtocol/Check.csproj -c Release`、`dotnet run --project tests/machine-control/IceProtocol -c Release`、`python3 tests/machine-control/WaveProtocol/host_test.py`。
- 在 GL Release 输出旁放置合法、匹配的 GL Content 后以 `dotnet build tests/machine-control/PoolSmoke/PoolSmoke.csproj -c Release -p:GameDir=/绝对路径/到/GL输出` 编译测试驱动，按实际本机设置游戏输出、测试 DLL、dotnet 路径，为以下脚本依次传这三个路径：`PoolSmoke/check.py`、`CobSmoke/check.py`、`IceProtocol/check_pool.py`、`WaveProtocol/live_pool.py` 和 `PoolSmoke/fog.py`（均在 tests/machine-control）。各项分别创建并删除临时 QA 存档。无头 Linux 可用 SDL offscreen 和软件 GL，不代表 Windows/GPU 实测。
- 两份原脚本始终只做未修改的编译和链接。出怪表、跨轮重注册、精确改冰时间等没有被偷偷忽略或降级；有任何不支持项就不会输出可执行操作表。原样整阵运行仍为 **0/2**。AvZ 2 夜间智能无炮、完整协程/插件和 Python 的蟒蛇钟尚未验收。

## 本轮实测，不是估算

|日间/夜间|测到的结果|
|---|---|
|日间泳池，可信 C++17 示例 → 可交付 host → 原游戏|真实首波刷于 tick 1800；1201（−599）种向日葵、设炮列；1705（−95）同一 tick 两炮发射；1810（+10）正常下豌豆。实际弹体分别落在行 2、行 4，目标游戏坐标 x629、716（7.70、8.80 列，与理想坐标取整差至多 1 像素）。两枚完成飞行并正常消除。|
|日间泳池，独立波次复验|观察到波 1=1800 / 波 2=4622，三次真正种植回执 1201 / 1810 / 4527，等于 −599 / +10 / −95。较早设在 R6C2 的混合场景入选时通过一次，复验时该命令虽精确到点，但玩家点击路径受遮挡，返回 occluded，未算通过；持续回归改用第二槽睡莲和泳池空格，仍使用同样遮挡检查。|
|真实炮状态机|两个起始炮在 626 前后自然成熟。一次普通射击后同炮自然经历开火、装填、恢复；两门各经过 3475 个游戏 tick。另一次 recover 从原订 4359 一直等到 7833 才真正发射，没跳冷却。依法返回 busy、not-ready、no-such-cob、too-close 的操作不算发射。|
|日间泳池，冰库|原冰+模仿冰已在不同格中成为真冰菇，1500→1350 阳光；咖啡倒序选中第二格，再扣 75（剩 1275）。立即再用咖啡因冷却拒绝。3831 下咖啡，4131 观察到第二格已自然消耗，而第一格仍存在。该观测不是将激活强锁至 298cs。|
|夜雾泳池，独立空棋盘|只在隔离档设玩家资格；原棋盘开局 50 阳光、0 株，无补阳光/预铺阵/改 RNG。首波真实 tick 1800，−599（1201）小喷菇合法种下、醒着、不花阳光；−500（1300）请求日间冰库明确被拒。首波真实已有 1 个僵尸，公开接口仍返回 enemiesHidden=true 和空敌人列表。**并非运行了第三方智能无炮阵。**|

本轮单测：旧协议 **40** 项；波次核心 **31** 项；提前量、预登记、取消、并发预留等 **49** 项；冰库策略 **35** 项；Python 主机 **6** 个场景；另有 C++17 注册/重载检查和两份原件编译链接检查。桌面 GL 与 Vulkan Release 均构建成功。实际关卡验证均为 Linux 软件 GL，不能推断 Windows、Android 或 Vulkan 驱动实机也通过。

## 行为参照

参照 [原版公开发行档 221001](https://github.com/vector-wlc/AsmVsZombies/blob/master/release/env1/2022_10_01.zip) 的炮序接口与行为、[AvZ 1 时序说明](https://www.pvz1.com/avz/basic/time_rule.html)，独立在 NEXT 原输入路线上实现。没有分发原版库、插件或用户脚本；声明与可操作能力以本分支回归结果为准。
