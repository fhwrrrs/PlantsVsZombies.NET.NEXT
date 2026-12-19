# 证据、架构和验证边界

## 版本及线格式

原版静态样本：English 1.0.0.1051，PE32/i386，SHA-256
`f9669af338964787a3785a7895791297d599295b8bb669b0db49443f736a1322`。
该附件没有执行，也未随包附送。地址为该样本 PE 虚拟地址（基址 `0x00400000`）。

| 类型 | 原版 1.0.0.1051 | PvZ.NET 固定提交 |
| --- | --- | --- |
| 玩家索引 | `0x46A830`：四字节版本 14、两字节数量；`0x468310`：短字节长度的名称、四字节使用序号和 ID | [ProfileMgr](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/System/Save/ProfileMgr.cs#L59-L116)：版本 1，数量/ID 四字节；名称在详情，索引最后另有当前玩家名称和尾标 555 |
| 玩家详情 | `0x468390`：版本 12；原版无额外 .NET 字段；挑战 100、购买 80；`0x469335`：每个盆栽条目 88 原生字节 | [PlayerInfo](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/System/Save/PlayerInfo.cs#L151-L228)：不含单独版本前缀，挑战 200、购买 80，包含多种独有字段、尾标 666；[盆栽](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/PottedPlant/PottedPlant.cs#L22-L57) 的日期字段不同 |
| 关内快照 | `0x482034` 核对头、magic、v2、构建戳；`0x4819D0` 原始 Board 和对象池，`0x481C38` 原版 Challenge 块 188 字节 | [实际 I/O](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/System/Save/GlobalMembersSaveGame.cs#L9-L79) 走 [Board.SaveToFile](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/Board/Board.cs#L9945-L10109)，以 level 开头、码 777 结束。C# 文件中的旧 `SaveFileHeader` 类型和空壳 `SyncBoard` 不是现行格式 |

两版账户挑战记录按 `GameMode - SurvivalNormalStage1` 索引，不能逐项原位置复制。PC 模式 23（水族馆）在 .NET 位于 122；随后 PC 24–70 对应 .NET 23–69。泳池无尽两边模式都是 13，故账户索引为 12。PC 71/72 和 .NET 未映射模式/保留槽如有非零值，本工具拒绝转换。购置固定 80 槽；仅接受已核对共同槽 0–29 中不含各版本日期/计时用的 10/11/12/20，其他槽必须为 0。已启用的小游戏/解谜模块会牵涉两版不同解锁逻辑，因此默认此类账户拒绝转换；不会从记录手工补解锁条件。盆栽与非零 Stinky 时间要单独核对 PC 时间戳、.NET 本地日历时间和枚举转换，不合并进当前范围。

## 架构归因

[Sexy.Buffer](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Sexy/System/Buffer.cs#L120-L247) 和 [读取方法](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Sexy/System/Buffer.cs#L329-L449) 写读定宽 primitive：`WriteLong(int)` 仍是 4 字节，`short` 2 字节，`bool` 1 字节，`float/double` 4/8 字节，UTF-8 名称带 4 字节字节数，日期显式七个 int。所追的玩家索引、详情、关卡及其嵌套对象序列化路径不以对象指针尺寸、进程地址或 struct 对齐作为文件布局。**BitConverter 用主机端序**，不是跨端序协议：Linux x64、Linux ARM64、常见 Windows x86 都是小端；不推断大端平台、不同提交或不同资源包也可兼容。

| 确认层级 | 结果 |
| --- | --- |
| Linux x64 ↔ Linux ARM64（QEMU 上实际 ARM64 CLR 10.0.16） | 两个进程各用原版 .NET 的 `ProfileMgr.Save/PlayerInfo.SaveDetails` 写同一新玩家，`users.dat` 与 `user1.dat` 各自逐字节一致，交叉读取通过 |
| 转换后的非零 .NET 向量 | 真实 x64 和 ARM64 的 `ProfileMgr.Load/GetAnyProfile/PlayerInfo.LoadDetails` 均读取并断言等级 7、金币 43、池无尽 flags12、水族馆/后移小游戏槽、购买槽，不只比较器自测 |
| Windows x86 的 .NET | 固定宽度和小端一致是源码结论；没有 Windows x86 实机互读。也没有任何架构之间的真实**关内**互读测试 |
| 原版侧 | 核验实际原版 EXE 的静态协议。由转换器生成的 PC 正常玩家档在已审核 C++ Linux 移植的真实界面读出 `AstraWire`；不是原版 Windows 游戏内实测 |

.NET 官方 writer 写的是 [MemoryStream.GetBuffer() 的容量](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Sexy/System/Buffer.cs#L8-L28)，且 [File.OpenWrite](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Sexy/System/SexyAppBase.cs#L567-L589) 不截断原文件。合法 555/666 后全零填充与逻辑字段无关，可读入；转换输出只写目标读取器需要的逻辑长度，并已用官方读取器实测。非零尾端不猜测来源也不静默裁剪，默认拒绝。OS 路径和应用数据存储位置会影响找到哪个档，但不是定宽字段变化；Android 的旧目录迁移只是文件搬运，未作为转换方案调用。在线排行榜、平台设置以及未见的附属文件不在此范围。

## 泳池无尽：已识别，不等于能转换

两份不同状态的旧样本可只读识别。用户原版的模式 13、阶段 0、波次 0/20、换关倒计时 0、一棵活植物、六台割草机、七个动画及八十个粒子记录；旧自编样本同样能读出阶段/波次，但使用旧构建戳和 356 B 的 Challenge。未把样本、运行时地址、动画资源或真实存档放进工具包。原版 `0x4132D2` 和 `0x4132DF` 直接证实阶段 `Challenge+0x6C`、波次 `Board+0x557C`；两版的旗数公式同样把阶段和当前波次合成旗数。[.NET Challenge 保存](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/Challenge/Challenge.cs#L284-L333) 也写 stage，但它不是账户最高旗数，也不能单凭 stage 复建实时关卡。

特别检查了“刚好换种、没有活僵尸”这个候选子集。两版切换下一阶段时对**同一** Board 刷新波次和卡槽，并不重建空场；[.NET 的 `InitSurvivalStage`](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/Board/Board.cs#L6949-L6973) 仍使用现有的 Board/卡组，且 [换阶段倒计时到 1 时先保存](https://github.com/Mewnojs/PlantsVsZombies.NET/blob/d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7/Lawn_Shared/Lawn/Board/Board.cs#L7389-L7416)。即使 Zombie live count 为 0，只要仍有植物、割草机、格子、光照/波次、状态或活动效果，就不是可用空档模板替代的状态。旧样本都没有证实所谓空场子集。Win32 对象池持有槽位/代际 ID、动画/粒子和其他引用，.NET 逐字段保存和重新实例化对象；尚未证明两者之间所有引用及运行时重建是双向等价的。当前 `inspect` 核对 Win32 framing、12 个对象池边界和六个尾块，也能报告 .NET 的 Board + Challenge 前缀；**不是完整校验器或游戏加载器**。

继续实现的验收门槛：两版自然游戏保存的同板对照，至少各有一次池无尽中途和“换种”保存；解码比较阳光、波次、关卡阶段、植物位置/血量、格子、割草机、卡槽、随机种子和必须引用；两端生成的目标快照要在隔离备份中实际“继续游戏”，保留上述状态并经历下一阶段、重新保存后反向读取。这些完成前，不写目标快照，也不把阶段数字表写成游戏账户分数。

## 复跑 .NET Oracle（可选）

随包 fixtures 是这次测试新建的 `AstraWire`，不是玩家真实资料。`tests/dotnet-oracle` 需另有上游 .NET 10 的 Linux PCGL publish；本包无 Lawn.dll、MonoGame 或任何专有数据。Oracle 只绕开图形/声音宿主初始化，调用的档案保存、载入和查找仍是原项目实现。

```sh
pub=/绝对路径/上游-PCGL-publish
dotnet build tests/dotnet-oracle/Oracle.csproj -c Release -p:GamePublish="$pub"
cp tests/dotnet-oracle/bin/Release/net10.0/Oracle.dll "$pub/"
dotnet exec --runtimeconfig "$pub/Lawn.runtimeconfig.json" --depsfile "$pub/Lawn.deps.json" "$pub/Oracle.dll" create /新建的测试目录
```

读取已有输出时，把要检查的副本放在另一个隔离测试目录的 `docs/userdata`，使用 `check`；若用测试中等级为 7 的非零向量，则用 `check-nonzero`。ARM64 复测须用 ARM64 的上游 PCGL 与实际 ARM64 CLR（可用 QEMU）；不可用宿主 x64 二进制代替。使用生成器写出后可对照测试中的固定 SHA-256；在生成物中，默认索引和详情分别有 227 与 671 字节的尾端零填充。
