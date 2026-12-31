# AvZ1 220630：普通对局接口

对照 [220630 原版声明与实现](https://github.com/vector-wlc/AsmVsZombies/tree/4668cbc6de887d677ec6dab2ae0fd8772cf8bc72) 的 avz_cannon、avz_tick、avz_memory、avz_card 和 avz_click。这是 C++20/23 的**源码适配**，不是旧 DLL ABI。编译用 v2rt/entry.cpp 与策略源文件，包含 v2rt/include 和 legacy-runtime。用户提供的 qrmd 兼容头仍可与作者源同目录使用。

```cpp
#include "legacy_runtime.h"
using namespace AvZ;
void AScript() {
    SetTime(200, 1);
    pao_operator.resetPaoList({{1,1}, {2,1}, {3,1}});
    pao_operator.setNextPao(2);                 // 列表下标从 1 开始
    pao_operator.setSequentialMode(PaoOperator::SPACE);
    pao_operator.pao(4, 8.8625f);               // 从 (2,1) 发；切换模式不重置游标
    PaoOperator::rawPao(6,3,6,8.0f);            // 指定源，不消耗列表顺序
    item_collector.setInterval(17);             // 游戏逻辑 tick，不是毫秒
}
```

| 功能 | 已接入 | 边界 |
|---|---|---|
| 炮序及指定炮 | setSequentialMode、setNextPao(序号或行列)、skipPao、rawPao(单个或 PaoDrop 向量)、plantPao | SPACE=0、TIME=1；沿用游戏已观察炮、当前身份、冷却和请求。未就绪/缺失/已有请求的指定源不会发射；真实命中仍须游戏证据。序号/源错误会显式报错。需要 --cobs；维护造炮另需底层合法牌组、种植判定及阶段回执。未添加未经本轮核对的 rawRoofPao；屋顶飞行时间并非所有原版炮位弹道。 |
| 存冰和补种 | IceFiller.resetFillList/resetIceSeedList、PlantFixer.resetFixList/autoGetFixList/isUseCoffee；两者均可 pause/goOn/stop/getStatus | 按原顺序存储冰卡偏好；只在底层可见、原生允许的位置行动。自动修补清单按调用执行时的可见同类植物快照生成，不持续跟踪新加入的植物。拒种不能伪装为完成，不会为修补自动铲掉健康植物。 |
| 自动收集 | 全局 item_collector.start/stop/pause/goOn/setInterval/getStatus | 默认运行。范围 1–3000 tick，状态变更由正常 collectcfg 请求发送；本实现只有该全局收集器，不支持额外独立实例。状态为工作器的请求状态，不是游戏已生效的回执。 |
| 牌、植物与僵尸查询 | GetCardIndex、GetSeedIndex、GetPlantIndex、GetPlantIndices、IsZombieExist | 牌槽查询从 0 开始，找不到为 -1；Card 的槽位从 1 开始。植物下标是**本帧快照下标**，不是原生内存槽位；占错普通植物为 -2。单格 -1 跳过荷叶/南瓜/花盆，220630 的咖啡豆不是支撑层；批量 -1 是普通类型不匹配，不作单格通配。隐雾/不完整场景不猜测不可见对象，须使用明确授权并提供相应投影的场景。 |
| 普通牌、铲 | CardNotInQueue、ShovelNotInQueue、Shovel(含浮点列或 ShovelPosition 列表) | NotInQueue 指在当前战斗帧立即提交，并非绕过主机规则；返回不代表已种/已铲。南瓜优先作为真实类型定向操作单独发送。 |

回归：`python3 tools/avz-next/legacy-runtime/run_ordinary220630_fixture.py`。使用真正 C++ worker 入口，测试对端注入确定帧与 ACK，检验发令、拒绝、无 ACK 不成功、存冰/修补重定向、拾取开关、查询与浮点列。它不是游戏实跑、不是两轮 40 波或实机帧率证明。固定原作者脚本仍使用现有 SHA 转换器及其明确 opt-in；未知脚本不自动运行。
