# 原版滚动存档五组跨 Worker 标量研究（不是运行迁移）

固定官方源码 b964abcc83fffcaa55334a3253abb6781b02772f，已有本地固定 `reference.zip` 只读验证了五个源码 pin、BeforeScript、EnterFight、ExitFight 回调。没有复制第三方源码、没有编译/运行第三方脚本。基线5994a31。

|组别|初始旗标|白名单跨 Worker标量|回滚条件/操作|
|---|---:|---|---|
|alterit|0|usedSLCnt、safe|非 intro：使用次数+1，减10并下限0；no-save|
|artificialabyss|0|usedSLCnt、achieveGoal、cobFixingRow/Col、stopTickSkip|非 intro且未达标；次数+1、减10下限0；no-save；enter清stopTickSkip, >240000置0并达标|
|pokey8|2020|usedSLCnt初值20、isNeedSL|显式 isNeedSL；减10，不截断；默认save，退出清isNeedSL；yzbhsIsFodder此pin常量|
|shallow_dream|-2|slNum、isNeedSL、cobCannonUsable、isNeedSyc|显式 isNeedSL；减10、不截断；默认save，退出清isNeedSL；两个enter布尔重置|
|jing_dian_2|0|usedSLCnt、4个enter重置bool|非 intro：使用次数+1、减10下限0；no-save；三个static lastClock、两个static raw pointer vector、两个static counter仍未迁移|

旧 key 是 BeforeScript 当时 `flagCnt % 10`，EnterFight 才 +2。失败时 ExitFight 查找**增长后但尚未减10**的 key；只按相同 signed key 覆盖；`-2` 不等于 `+8`。shallow 的六个正常入轮 key `-2,0,2,4,6,8` 分别占六个原始文件名，已有 native 固定五物理槽无损表示不可能。前五个保留；在+8候选检查时必须明确拒绝；旧-2并非+8的历史替代。其他组第六个同key正常覆盖。早失败旧key缺失拒绝，不能假造成功。

`legacy_ring_state.py` 只是无I/O、未接入 host 的显式私有可信研究域：固定pin/schema、profile ID、受限ASCII typed packet、完整正常保存SHA、真实连续native捕获序号/槽/轮次/flags/countdown和紧随chooser身份；严格回调顺序、worker编号、native ACK完成、真实terminal类型和恢复ACK双SHA；恢复确认前不提交状态，确认后停止，拒绝无board而未独立证明离场来源。先调用纯 prospective guard `check_next_slot()` 才能在未来宿主实际轮末捕获之前检测覆盖；当前尚未接入原生写档生命周期。当前环不提供初始正常档/恢复后重启自然捕获；这里没有伪造。没有任意路径、文件、原生命令、环境、网络或裸指针串行化。

## 验证边界
- 自研 C++20 和23、严格 `-Wall -Wextra -Wpedantic -Werror`，各9组 unittest均通过；各执行5组×5轮真正独立 C++ 进程，仅从宿主import恢复其固定scalar，并独立计算ENTER/PREEXIT/EXIT合成事件的scalar结果，再退出；实际 game callback **没有**接入，fixture无存档读写。
- 独立C++实算 %10 与Python桥 15个正/负/极限输入对齐。五槽覆盖、早期缺键、第六槽负key冲突、阶段/worker错配、陌生pin/字段、错误bool、SHA/身份错配、未结native动作、无独立离场来源拒绝；恢复 ACK 测试是合成回执，不能视为原生恢复实证。
- phase77已保存的真实原生3个正常档 SHA+chooser证据依次在回放中映射pokey8旧key 0/2/4。这3轮不是本轮重新跑，也不是原作者脚本执行；配套scalar事件仍是自研合成。原运行第4轮因deck-modal停止保留，不宣称5真实轮。
- 所有原脚本输出门仍保持blocked。下一阶段需 native初始正常文件绑定、至少六种signed key保存或可证明确拒绝策略、真实host/entry导入/退出导出ACK、普通/无保存离场与死亡恢复实证、恢复后Continue新board/rearm、jing静态缓存安全映射，以及完整RNG/未序列化粒子差异记录。未经授权原脚本禁止执行。
