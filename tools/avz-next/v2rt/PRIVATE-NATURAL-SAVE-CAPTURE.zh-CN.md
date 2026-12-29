# 专用独立自然轮正常存档捕获研究（未开放原版SaveLoad）

- 只在私有PCGL显式本地fixture第二重授权时活跃；未允许从C++脚本或普通AI启动。绑定已有 fresh profile 与单一无尽模式。
- 真实 Board.TrySaveManually 的 TryWriteBoard 正常档成功之后，只有实际轮末倒数1、当前wave等于该轮真实波次总数，才读取刚写入的正常档。没有写盘，不调用 Board.TryLoadBytes，不改变游戏正常规则、波次、随机数或仿真速度。
- 当前固定槽顺序为捕获序号0..4循环，不声称等于旧signed flagCnt %10。必须保持同一Board、连续native round、同模式/current profile。任何无法核实的路径、链接、大小、回合不连续、私有游戏状态改动均拒绝并停止捕获。正常写档不受影响。
- 原有只能在主菜单无Board、无模态进行双SHA认证恢复的接口保留；natural capture 模式不允许手动capture覆盖环。回滚后停止这个历史序列捕获，不假装回滚后Board身份连续。
- QA使用单次预先声明的5自然轮，首次原生选择器前成熟合法64层标准形成（六行各七冬瓜，末列高坚果，泳池垫荷叶），明确不是从零。此后无人工改场景、无速度/RNG/波次注入，无第三方作者代码，原生UI选卡。每次真正自然退出当前轮并进入下一轮 chooser，校验原生保存字节 SHA 与捕获完全相同，同BoardSession不变；逐轮记录checkpoint。失败作为实际结果保留，不择样重跑。
- 未实现原版BeforeScript/ExitFight时点协调、no-save/default-save exit差异、跨Worker持久状态、signed负余数及完整随机/未序列化粒子回滚。五个原版源组仍默认阻塞。
- 此为本机可信fixture研究，并非验证恶意并发本机文件系统的沙箱。不能任意提供档案路径。

## 续跑与中间证据
使用专用实际游戏构建及fixture驱动，`tests/machine-control/AvZ2NaturalSaveCaptureQa/live.py GAME_PATH DRIVER_DLL DOTNET OUTPUT_JSON 5`。产物路径中的 `OUTPUT_JSON.checkpoint.json` 在每次验证成功后原子更新；stdout/stderr 需单独保留。若实际运行超时或失利，读取此检查点和日志，不把中断或部分样本称为全部五环完成。当前测试终点是第5轮自然存档/第6轮choos­er，不是恢复实证；恢复必须另有真实菜单、退出确认、原 native Continue。
