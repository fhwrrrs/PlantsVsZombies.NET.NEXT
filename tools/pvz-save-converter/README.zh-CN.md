# PvZ 存档转换器源码：Windows 原版 ↔ PvZ.NET

**转换的是可无损表示的玩家列表和账户进度，不是关内续玩档。** 若需要把正在打的泳池无尽阵型原样搬过去，这一版会拒绝，不会生成一个看似成功却开新局的档。

- 原版：**Windows PC 英文 1.0.0.1051 (Win32 x86)**；不支持 GOTY、其他平台原版、其他重写版的格式。
- .NET：[Mewnojs/PlantsVsZombies.NET](https://github.com/Mewnojs/PlantsVsZombies.NET)，固定 `d0234ee2d1f1ad5229d56312ce7a3e7d988b47c7`，不假定其他提交或 fork 兼容。转换器适用于已核对的小端格式。
- 在 Linux 用 Python 3.10+；只用 Python 标准库，不联网，不需要游戏素材或 SDK。源目录必须是包含 `users.dat` 和对应 `userN.dat` 的 **完整副本**，并且游戏进程已退出。

## 使用

```sh
# 查看完整 userdata（不写入文件）
python3 pvz_save.py inspect --format pc ./pc-copy/userdata

# 单独检查泳池无尽快照，不尝试转换
python3 pvz_save.py inspect --format pc ./copies/o-game1_13.dat

# Windows 原版 → .NET：只验证，不写入
python3 pvz_save.py convert --from pc ./pc-copy/userdata --dry-run

# 验证通过后，写入不存在的独立目录
python3 pvz_save.py convert --from pc ./pc-copy/userdata --output ./out-net

# .NET → Windows 原版
python3 pvz_save.py convert --from net ./net-copy/docs/userdata --output ./out-pc
```

- 有多个原版玩家时，向 PC → .NET 命令附加 `--active-profile "原版显示名"`。原版当前玩家存在程序配置中，不在 `users.dat`；本工具不会读取注册表或修改配置。.NET → PC 时，在原版中手工选 `conversion.json` 记录的 `.NET` 当前玩家。
- 如果源目录还有 `gameN_M.dat`，**默认整个转换拒绝且不写结果**。只有确实只想转换账户时才加 `--profiles-only`。这些关内档仍在原处，输出报告会列出未转换文件。
- 默认发现原版不能表示的 .NET 植物使用统计、成就显示状态、击杀记录、音量等，就拒绝。不要求保留为原版可见的字段时，可**明确**加 `--archive-net-metadata`：支持的 .NET 专有统计和选项值完整记录在输出目录的 `conversion.json`，**原版不会显示、恢复或使用它们**，本工具也不自动回灌 sidecar。花园盆栽、版别特有解锁和时间数据仍严格拒绝，不用此开关绕过。
- 只使用目标目录中的 `userdata/`，外层 `conversion.json` 保留作核对。确认报告存在、输出哈希正确后，先在目标游戏的备份/隔离档案里试。不要合并覆盖正在用的玩家槽；源文件、其他槽和注册表都不会被工具修改。Windows 原版通常在 `%ProgramData%\PopCap Games\PlantsVsZombies\userdata`；.NET PCGL 默认在应用数据路径下的 `docs/userdata`（上游也可改应用数据路径），不要把原版的多一级目录或 Linux C++ 版档案路径相互混用。
- 仅接受目标两版都能用原版 UI 表示的 1–12 位 ASCII 名称（字母、数字和单个内嵌空格）；拒绝大小写碰撞、未知文件、孤立详情或档案、版本不符、异常字段、非零旧尾、出错时不创建输出。原版 1.0.0.1051 以外的同版本外观文件不保证识别；请不要用这个命令替换资源或尝试其他版本。
- 退出码 0 为成功，2 为拒绝（诊断在 stderr）。写入目标必须不存在；没有覆盖选项。写盘失败会回收本次生成文件，若进程被强制停止，未写出最终 `conversion.json` 的目录不要使用。

## 范围

| 文件/功能 | 已实现 |
| --- | --- |
| `users.dat` 和匹配的 `userN.dat` | 合在一起转换；保留 ID、名称、使用序号、冒险等级/通关数、金币、可证实的公用记录与购置槽 |
| 泳池无尽账户最高旗数 | 对应两版 `mChallengeRecords[12]`；不是关卡当前旗数或场上进度 |
| 独立阶段、阵型、实时快照 `gameN_M.dat` | 只读检查或明确排除；没有任何输出 `.dat` 快照的路径 |
| 盆栽、版别独占/非初始解锁、带时间含义的购置槽 | 不猜测，对非默认或不支持的状态明确拒绝 |
| .NET 额外元数据 | 严格默认拒绝；只有选用上面介绍的 sidecar 模式才分离存档外记录 |

## 复测

```sh
python3 -B -m unittest discover -s tests -v
```

测试同时包括人工可读的非零 PC 向量、默认 .NET 玩家文件 fixture、实际运行 CLI、拒绝路径和关内检查；不含用户真实档。附带的 C# Oracle 不是转换器，只用来复跑上游自己读写的交叉验证，细节和现有结果见 [格式证据与已知边界](FORMAT-EVIDENCE.zh-CN.md)。
