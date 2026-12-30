# 旧精确阻塞模式退役验收

仅第一方验证程序，不用于用户真实存档、不打包为正式版。使用普通 Release（不加私有、replay QA 宏）和用户有权使用的既有游戏资源。测试驱动复用 PoolSmoke 的新资料/棋盘设置，自然推进；从实际原生时钟读计数并验证回执。没有源码注入、修改器或原作者策略执行。游戏音乐和音效1%，显式英语资源。

1. 构建普通 PCGL/PCVK Release。
2. 以 `-p:GameDir=<普通PCGL输出目录>` 构建本目录，得到 ExactRetirementQa.dll。
3. Linux可用软件GL进行逻辑/绘制调用回归（不是显示FPS）。以下输出目录都必须尚不存在。

    python tests/machine-control/ExactRetirementQa/check.py GAME DRIVER DOTNET OUT_NORMAL ordinary
    python tests/machine-control/ExactRetirementQa/check.py GAME DRIVER DOTNET OUT_PACE pace
    python tests/machine-control/ExactRetirementQa/check.py GAME DRIVER DOTNET OUT_SKIP skip
    python tests/machine-control/ExactRetirementQa/check.py GAME DRIVER DOTNET OUT_PRIVATE_REFUSED invalid-intent
    python tests/machine-control/ExactRetirementQa/check.py GAME DRIVER DOTNET OUT_OLD_HOST old-host --old-host OLD_HOST_PY
    python tests/machine-control/ExactRetirementQa/check.py OLD_GAME DRIVER DOTNET OUT_OLD_GAME old-game
    python tests/machine-control/ExactCooperativeQa/native.py GAME DRIVER DOTNET OUT_ENV0 advance --retired-env 0
    python tests/machine-control/ExactCooperativeQa/native.py GAME DRIVER DOTNET OUT_ENV1 advance --retired-env 1
    python tests/machine-control/ExactCooperativeQa/native.py GAME DRIVER DOTNET OUT_INTENT intent
    python tests/machine-control/ExactCooperativeQa/edges.py GAME DRIVER DOTNET OUT_EDGES

专用私有配置的录制行为另验（不是普通发布构建）：以私有宏单独构建游戏，运行 `check.py PRIVATE_GAME DRIVER DOTNET OUT_PRIVATE private-intent`，必须经明确的测试授权。该固定1x录制协议不授予普通脚本任何私有能力。

`native-state.tsv` 中 native/app/widget 计数验证实际推进连续；`native.csv` 中 clockMark 是原生节拍检查时间戳而不是绘制调用耗时。按1、2、10、0.5倍分别验证相邻刻下限；实际逻辑刻/s与60Hz绘制调用需分列，不能假称实体机实际显示FPS。旧host→新版game应明确拒绝旧放行指令后自动恢复正常；新版host→旧game在启动脚本/占用租约前拒绝能力不匹配。
