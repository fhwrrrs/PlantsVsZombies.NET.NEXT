---
name: pvz-next-play
description: 通过 PvZ NEXT 已启动的本地 live-v1 文字/JSONL CLI 操作菜单与普通游戏。仅在用户要求实际游玩时使用；无网络服务、模型适配或训练依赖。
---

在用户指定的桌面实例或独立测试档中工作。不接管既有游戏进程，不修改存档、解锁关卡或开训练接口。参见 [CLI 中文手册](../../tools/live-ai/README.md)。

1. 检查项目内 `tools/live-ai/pvz_play.py --help` 和用户实际给出的游戏路径；如已有会话，复用 `start` 返回的私有目录，勿重复启动。如果用户确实授权新局，用 `python tools/live-ai/pvz_play.py start --game <Lawn.exe或dll>`。默认新隔离存档，不访问正常存档。不要上传会话目录或游戏资源。
2. 等到 `status=ready`，用 `pvz_play.py --session <路径> console` 输入 `show`、`control ai`。分开的 shell 工具可调用 `pvz_session.py cmd --session <路径> <JSON命令>`（单 JSON 回复）。`--jsonl` 可给文字前端输出逐行 JSON。
3. 从当前 `menu`、`deck` 和 `legal` 选择；不能以“可能有这个按钮”为依据点击。每个 `act` 都携带该次实际 `epoch`、`snapshot` 和 `id`。用 row/col、实体 ID、炮源与目标行列交叉核对。命令文字中的棋盘坐标从 1 开始；炮的 `col100=875` 表示 8.75 列。检查真实回执与随后界面，再发下一动作。`complete=false` 或 `enemiesHidden=true` 时别声称看见全部目标。
4. 一旦租约失效，重新观察并重新判断。超时可能表示执行结果未知：不盲目重发。正常速游戏不会停下来等待思考，不延长租约或强制暂停。游戏窗口可不在前台；发生游戏内真实输入/接管或未知模态弹窗就停止。未授权的购买、覆盖、改档、重开、解锁、退出与确认均不操作。
5. 完成时 `release` 或 `{"op":"quit-control"}`，确认原生交回玩家。默认不关闭游戏。勿把模型、密钥、游戏内容或训练数据写回仓库。
