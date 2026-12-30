# PvZ NEXT 实时文字 CLI（桌面 GL / Vulkan）

这个入口启动一份正常游戏，让人或本机工具在终端读菜单、选关、选卡和执行普通对局动作。游戏使用自己的正常时钟，不会等人或模型思考。无网络监听、服务商 API、训练代码、模型权重或改档操作。可选的 C++ AvZ 键控和本入口不是同一种协议；一个进程只选一个模式。

## 开始与交回

需要 Python 3.10+、已构建的桌面游戏、合法自备的游戏资源。以下在仓库根目录执行，示例路径请替换：
```powershell
python tools/live-ai/pvz_play.py start --game 'D:\PvZNEXT\Lawn.exe'
# 或：... start --game 'D:\PvZNEXT\Lawn.dll' --dotnet 'C:\Program Files\dotnet\dotnet.exe'
python tools/live-ai/pvz_play.py --session '<启动时返回的 session>' status
python tools/live-ai/pvz_play.py --session '<启动时返回的 session>' console
```
进入文字终端后依次输入：
```text
show
control ai
show
```
玩家一开始拥有控制权。`control ai` 仅表示把当前独立会话交给 CLI，而非启动自动玩家。默认使用新的独立存档；要写已有存档，须显式指定 `--saves` 和 `--allow-existing-saves`，且不能与别的实例同时写。只在用户明确要新建档时传 `--bootstrap-profile Player` 或对建档动作指定 `--name Player`（1–12 个 ASCII 字母、数字或连字符）。程序不附带游戏资源。

按 `show` 实际显示的 `do E S ID` 操作；E 是场景与控制权世代，S 是单次观察号。例：`[940] 更多玩法 / 选关 → do 6 20 940` 只说明该次观察可选 940，勿直接复用示例。动作后先输出游戏回执，再输出一次新观察；菜单的 `menu-activated` 仅表示原生控件已接收操作，**以随后界面确认为准**。菜单动画中只需重新 `show`。新观察取代旧观察；租约最多 300 个游戏刻且不超过 3 秒。超时、控件被遮挡或界面变更不会改投其他目标。若人手输入太慢，请用分离式客户端即时提交，勿通过放宽时限或自动重发绕开检查。

`control human` 把操作权交还玩家；`release` 结束控制会话，默认不关闭游戏。仅 QA 模式显式 `--exit-game-on-finish` 会在交回后关闭这份测试实例。终端 `exit` 只离开终端；会话无命令超时（默认 120 秒）也会交回。实际送入游戏的玩家操作会交回；切走窗口本身不是操作，无需重新抢焦点。

## 界面、战斗和边界

- 标题、新建档、主菜单冒险、更多玩法、已开放小游戏/生存页和无尽关卡：列出稳定选项 ID 和当前能否执行，可左右翻页或返回。未开放、被遮挡、未生成的入口不会强开。不同存档界面不同。选关成功请核对随后 `mode`、`phase`。
- 选卡使用实际可用卡和卡槽，等待飞行动画结束。开始前检查原生警告；需要玩家决定的确认不自动代答。
- 支持的普通棋盘显示卡槽、阳光、行列、植物/可见僵尸、可收集掉落物、玉米炮就绪和冷却；按 `legal` 中实际动作种植、铲层、拾取或发炮。坐标行列从 1 开始；`fire-cob` 绑定源炮和目标行，可传 `--col100 875` 表示目标第 8.75 列。掉落拾取要求屏上命中同一对象；普通礼物/巧克力和关卡奖励分开。交互卡片、奖杯等在 `p.specialDrops` 标明 ID、坐标和不能普通拾取的原因；奖励阶段的 `p.award` 使用单列的领关卡奖励命令。不会为了种植、铲除或发炮而替你领取奖励。受雾或其他限制而不可见的敌人不会伪装成可信观察。
- 可暂停/继续、领关卡奖励、结算继续/返回、进入及关闭设置。结算操作以当时控件为准。其他未支持的小游戏特殊玩法、传送带、商店、购买、改系统设置、用户管理/删档、覆盖或重开等，不因能进入该界面就被宣称可自动操作；遇到未知弹窗或确认请由玩家决定。CLI 不是任意鼠标、键盘或内存命令执行器。
- `owner`、`phase`、`modal`、`dialog`、`readOnlyReason`、`menu`、`deck`、`legal` 可直接读取。紧凑模式去掉重复旧掩码；全量观察保留旧 723 位掩码以供兼容，它不涵盖新动作。以 `legal` 为准。

## 程序接入：逐行 JSON

一次性读取（单个 JSON 对象一行），或持续运行 `--jsonl … console` 输入同样的命令：
```powershell
python tools/live-ai/pvz_play.py --jsonl --session '<session>' show
python tools/live-ai/pvz_session.py cmd --session '<session>' '{"op":"state","compact":true}'
```
后一个命令是原分离式接口，每个请求一个回复；相应 `act` 需传 `epoch`、`snapshot`、`id` 以及必要的 `name` 或 `col100`。CLI 只接受本机私有会话目录及父子进程的 stdin/stdout，不监听端口。`--jsonl do` 成功或失败均先输出真实回执，再输出新状态；不要把第二行错当第一行。若显式使用本机外部工具的 JSONL 标准输入输出连接（实验选项 `--agent-command`），需加 `--allow-menu` 才能让工具自主选择菜单；新建档和危险确认不会委托。持续 JSON stdin/stdout 客户端可使用 `pvz_cli.py`；为不同提供者另起的外部服务、认证和模型不包含在仓库。

DSH / 支持 shell 的客户端可读 [操作说明](../../skills/pvz-next-play/SKILL.md)。离线验证：`python tests/live-ai/check_mailbox.py`。自行持有资源时可在新的独立测试档上跑 `python tests/live-ai/check_menu_entry.py <Lawn.dll> <dotnet>`；尾参数 `endless`、`award` 分别核对选关选卡和冒险结算。测试不会导入训练库。

普通掉落、可用卡片、奖杯和叠层的单独正式入口回归：[测试说明](../../tests/live-ai/BattleDrops/README.md)。
