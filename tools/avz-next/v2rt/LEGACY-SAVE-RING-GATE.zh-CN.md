# 原版存档滚动复制：阻止未适配的活跃文件操作

固定公开 `vector-wlc/AsmVsZombies@b964abcc83fffcaa55334a3253abb6781b02772f` 的14个源样本中，精确核验下列5组均含真实活跃的存档覆盖，而非仅未调用的 Replay 调试函数：

|固定组|备份与恢复位置（原文件行号）|原版存档文件名|
|---|---|---|
|alterit__fe_97_no_cob|38–39 / 72–73|game1_14.dat|
|artificialabyss__re_10|271–272 / 313–314|game1_15.dat|
|pokey8__fe_10|279–280 / 287–288|game4_13.dat|
|shallow_dream__pe_alternative_16|44–45 / 52–53|game3_13.dat|
|jing_dian_2|52–53 / 86–87|game1_13.dat|

两条方向分别从原版 userdata 指定存档复制到滚动槽、以及把旧槽覆盖回原档。`flagCnt%10`、每轮累加2及失败减少10形成滚动旧档逻辑，不能用任意原游戏内存回滚或普通重新进入菜单代替。原版源含外部 Windows 路径；**不得直接运行这些未经转换的活跃代码**。阶段39–40的真实原生复载测试也已证明完整 RNG/粒子时序不能宣称原版等价。

`source_map.py` 默认对检测到的原版保存路径、真实/未审核文件I/O插入显式可追溯 `#error`；报告降为 blocked。即使请求 `--write-partial`，整个风险源目录也拒绝写任何转换源码，原输入不变。未知文件用法（例如 filesystem alias/create/remove，直接文件流、Win32原生文件操作）同样拒绝；这是保守的源码迁移门，不是任意 C++ 程序的安全沙箱，不能把未侦测风险视为可运行证明。

仅五组精确 pin 的完整文件组且已核验两条原版方向调用及其余文件效应，才允许 `--compile-audit-only` **只输出报告**（禁止 `--out`、禁止 `--write-partial`、exit 2表示运行迁移仍 blocked）；篡改、缺少依赖文件或仅选单文件则拒绝。内部矩阵在新临时目录仅为语法/链接诊断保留原有复制语句，不运行任何外部脚本，也不保留其编译产物；矩阵明确列 `compile_audit_only`、`legacy_file_output_forbidden` 和 `runtime_migration_claim=false`。源目录不写入，不修改任何游戏或正式存档。

后续仅可在明确授权的新建隔离存档副本中设计宿主真实滚动槽：原生 BoardSaveStore 正常文件真实性、真实轮次/模式、哈希、退出/主菜单与 Continue 的实际状态、自写失败反例，以及原脚本滚动计数的显式持久化。不得接受脚本提供的任意文件路径，不得宣称原版随机/全局原生内存完全复现。目前尚未提供活跃 SaveLoad 的可运行移植。
