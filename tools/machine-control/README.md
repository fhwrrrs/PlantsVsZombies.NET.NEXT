# PvZ NEXT 本机键控 v1（实验分支）

用于桌面 **OpenGL / Vulkan** 的正常游戏输入。不修改游戏规则、存档格式或随机数，不向其他进程注入，不提供读写进程内存或执行脚本的接口。它借鉴了向量cwl 的 [AvZ1 起步](https://www.pvz1.com/avz/basic/start.html)、[用卡](https://www.pvz1.com/avz/basic/card.html)、[时间](https://www.pvz1.com/avz/basic/time_rule.html)、[用炮](https://www.pvz1.com/avz/basic/pao_operator_1.html)及[操作队列](https://www.pvz1.com/avz/advance/time_operate.html)思路，**不是** AvZ 的 C++ API / 脚本兼容层。

## 试一株豌豆

先按原项目说明构建桌面版，并在程序旁边放好自己合法取得的匹配 `Content/`。Python 3 标准库即可：

```sh
python tools/machine-control/client.py "D:/PvZ NEXT/Lawn.exe" "D:/PvZ-QA/saves"
```

手动进冒险 1-1，保持窗口有焦点。示例等待第一张卡可用，自然扣费在第 3 行第 2 列种一株，并打印结果。它不自动过菜单、选卡或擅自改你的正式存档。新建独立测试存档即可。普通双击打开游戏，**不开键控、不开新端口、不添加界面**。安卓和 PCDX 不编入此接口。

## 接口

控制器通过 `subprocess.Popen([游戏, "-machine-control=stdio-v1", "-storage=..."], stdin=PIPE, stdout=PIPE)` 直接启动游戏。必须同时重定向标准输入、标准输出。没有 TCP、命名管道、鉴权口令或可供其他程序连接的服务；通道由父进程继承的文件句柄限定。控制模式不启动原有 Windows IronPython 网络控制台，不覆写配置。不要通过远程服务转发这些句柄。

发送单行 ASCII 文字，空格分词。响应仅为 **`PVZCTL1 `** 开头的一行 UTF-8 JSON；其他行为普通日志。总是先等上一条的应答，再发下一条。接收与写回在工作线程上，取状态和输入在游戏线程上。切走窗口时游戏本身可能停更，此时没有新状态或动作，不能用墙钟推测游戏进度。

| 请求 | 含义 |
|---|---|
| `state` / `state 0` | 获取场景及棋盘快照。外层 `epoch` 是可控状态的代号，`tick` 是当前已完成的棋盘逻辑 tick（不是毫秒/显示帧）。`active` 为真才可排队。 |
| `state N` | 植物、僵尸、掉落物各按原列表每页最多 64 项。若 `more` 为真，递增 N。每次皆为**当时**的快照，并非多页的同帧冻结。对象 ID 用来区分同局中的实例。 |
| `at E T seed S` | 在 tick **T** 已完成、下一次模拟前，点击槽位 S。缺阳光、冷却或遮挡不强行选卡。 |
| `at E T cell R C` | 点击第 R 行 C 列的中心。持卡时正常种植，持铲时正常铲除；普通光标可选择已装填玉米炮，再在目标格点击。最高精度是**格中心**，炮仍受原装填/选中延迟约束。 |
| `at E T shovel` | 正常点击已解锁的铲子按钮。 |
| `at E T collect ID` | 正常点击快照中的掉落物，重新检查对象存活、位置和命中，已被收取或被盖住不会强收。 |
| `result ID` | 查排队操作的结果（不是游戏对象 ID）。`pending` 尚未轮到；`dispatched` 是正常按下/释放输入，**不等于**种植或炮击一定成功，请观察下一次状态。 |

**行、列、槽均从 1 开始**。场地 5/6 行、9 列由游戏决定；点击使用棋盘自己的格子坐标、对象和 WidgetManager，不依赖窗口像素坐标、DPI 或图像识别。快照提供本局阳光、已刷波数 `wavesSpawned`、总波数、卡片/模仿卡、可拾取标志与剩余冷却 tick、光标、铲子、可见对象类别/格子/生命或位置等。迷雾、雷雨和隐形挑战不返回敌人列表。v1 不提供未来出怪预测、改波长、游戏加速、刷阳光或自动瞄准。

**排队**：E 取最近 `state.epoch`，T 必须在当前 tick 的未来 1～3000 tick。最多 64 个待执行；同一 tick 严格按提交顺序，窗口焦点和渲染 FPS 不作为计时器。每个命令独立判定，**不是事务**。已收到 `queued` 不代表已经发生。暂停/离开可操控状态、换局或时间倒退，会使旧操作作废。错过目标 tick 不补发；只保留最近 256 个已完成操作的结果。收至控制输入 EOF 会在下次更新时取消队列，游戏继续。正常操作限定冒险、快速和生存的活动棋盘，拒绝暂停、对话框、过场和奖励界面。非控制状态仍可读取有限信息。键控与真人鼠标不要同时操作，若检测到拖动则不发点击。

例如：先等条件 `wavesSpawned == 3`，读取当前 tick，再排将来的命令；这是**观察到波次以后**安排，不能保证精准踩中刷怪当 tick，更不能使用 AvZ 负波长。下面同一 tick 的两条按序操作，不写阳光：
```python
s = client.ask("state")
t = s["tick"] + 50
select = client.at(s, t, "seed", 1)
place  = client.at(s, t, "cell", 3, 2)
# 之后用 client.ask("result", select["id"]) / place["id"]，再查 state。
```

## 验证

- `dotnet run --project tests/machine-control/Protocol -c Release`：真实解析/排队/收发逻辑，覆盖过期局、错过 tick、同 tick 顺序、暂停与倒退、拒绝非法输入、队列/结果缓存上限和坏行恢复。
- `dotnet build Lawn_PCGL/Lawn_PCGL.csproj -c Release`；`dotnet build Lawn_PCVK/Lawn_PCVK.csproj -c Release`。
- 可选真实棋盘回归（需自己的合法 Content）：把 `GameDir` 设为 GL Release 目录绝对路径，构建 `tests/machine-control/BoardSmoke/BoardSmoke.csproj -p:GameDir=...`。把此测试生成的 `BoardSmoke.dll` 复制到那个**测试用**游戏目录，运行 `python tests/machine-control/BoardSmoke/check.py <GameDir> <GameDir>/BoardSmoke.dll <dotnet可执行文件路径>`。它只在临时目录建新存档，通过正常菜单进入 1-1，然后实测同 tick 选卡、落子、扣费、冷却、非法动作拒绝及正常收取阳光。测试驱动不在任何游戏项目或产物内。
