# 阶段42：独立本地原版兼容只读波次接口

真实实现源码兼容的 AMainObject::RefreshCountdown() 和 ZombieList() 读取行为（不提供可写引用或原版地址/pointer）。它们必须在已授权的独立私有生存局、精确持有当前 tick 时调用；超出该作用域抛出明确错误。先前普通机器控制/AI 训练的公开状态约束不变。

## 隔离边界

* PCGL 仅使用显式 `-p:PvzAvzPrivateCompat=true` 编译专用入口；普通发行编译未包含 StartPrivateAvzV2、PrivateAvzRead 方法。
* 此阶段仅自编写 MaintenanceSmoke 驱动能够调用独立启动函数，必须提供尚不存在的绝对临时 profile，普通 StartV2() 永不打开此通道。又需明确 PVZ_AVZ_PRIVATE_FIXTURE=1 及 Python 私有 host 参数，通用 host CLI 没有该开关，原普通 capabilities 不公布私有字段。
* 私有 read 以真实 epoch/tick 绑定活跃且 held 的生存场景；不返回私有内存地址，不改动波次、倒数、僵尸、RNG、正常逻辑或存档。原版 50 槽逻辑顺序使用真实 NEXT mZombiesInWave；首次 Invalid 后的无效尾槽统一为 UINT32_MAX（原生波次生成时不消费尾槽），没有预测或补造僵尸。原版 raw pointer/写入并不兼容。原生 mZombieCountDown 原值真实映射；它不一定等于下一波实际刷新时间。
* 原版源码 converter 默认继续阻断这两个私有观察；只有明确 --private-compat-observations 才标记为需要复核的可用映射，无法一次性跨到普通 CLI。Private wave rows 不进入普通可见帧、训练接口、日志录制或数据集。

## 验证

1. 专用 native PCGL 两轮实际 C++23 自编写测试，各25真实 ticks：刷新倒数1799→1775，每个逻辑 tick减1；20波×50槽共1000逻辑槽、61有效 native 项，两个独立试验不同计划 hash。主机读取和 C++ 逐帧 FNV/有效项/长度完全一致（50/50）；越界访问明确拒绝。
2. 第二轮等待正常游戏自然刷新，tick1800 首波一个普通僵尸，真实 mZombies 列表按类型统计与实际原生计划行吻合。不强制出怪或修改倒数。错误 epoch/tick、解除持有后读取均失败。
3. 普通构建以及专用构建但正常入口两组负测均拒绝私有数据，同时普通 C++ 回调真实运行。二进制检查三个私有符号仅在专用构建出现。GL普通和专用均0错误。
4. Source map 18/18、原 host9/9、原观察回放9/9。14固定参考脚本严格 C++23 编译链接8/14（未实际运行外部脚本），编译错误83→80；RE10 两处 RefreshCountdown、FE10 一处 ZombieList 诊断解除。AReplay、MaidCheats、原版私有低层操作及第三方依赖仍不是本阶段已解决项目。
