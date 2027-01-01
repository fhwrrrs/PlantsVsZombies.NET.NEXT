# R57–R62 与 TemporalShards FE 原作者 V7.2 迁移

本分支叠加 R57（普通维护、真实种植回执）、R58/R60（自动拾取公平/密集队列）、R61（可选按键和随机名单源映射）、R62（随机名单跨轮和按键启动）。原普通 SDK 与一般转换器仍从 README.zh-CN.md、SOURCE-MAP.zh-CN.md 开始；默认无需启用私有功能。旧 worker 和游戏二进制不会自动获得更新，必须重编译。新兼容代码不依赖开发者的个人路径或私有测试资源。

## R62 普通跨轮与新增按键（与下述私有FE独立）

原普通策略若使用本版本受审随机名单选择，在 C++ worker 构建时选择显式原版名单实现 (不能与其他名单实现混用)：

```powershell
cl /nologo /std:c++latest /EHsc /Zc:preprocessor /DPVZNEXT_AVZ2_LIVE_EXACT_ROSTER_PORT /Itools/avz-next/v2rt/include tools/avz-next/v2rt/entry.cpp path/to/strategy.cpp /Fe:strategy.exe
python tools/avz-next/v2rt/host.py --game path/to/Lawn.exe --trusted-script ./strategy.exe --saves path/to/new-test-save --random-roster-list --legacy-exact-roster --preview-roster --select-cards --background --exact-sync --fight-hooks --max-rounds 3 --persist-rounds
```

已确认的普通按键事件可选 --board-keys / --board-key-press；需要真实游戏窗口内合法聚焦事件，不捕获系统级热键，也不合成桌面按键。真实后台运行与前台按键所有权应按原业务分别选择；不要将私有FE选项和普通后台配置叠加。一般转换器的 --help 及 SOURCE-MAP.zh-CN.md 列出有条件、需审查和明确拒绝的语法映射。未启用时保留原默认行为。
## 固定原作者专用适配，不是任意脚本通用承诺

- 仅固定 TemporalShards 原作者公开提交 [11217f6d6be5396e361edb6ac92584f47ee06297](https://github.com/TemporalShards/PvZ-Intelligent-Cobless-script/tree/11217f6d6be5396e361edb6ac92584f47ee06297) 的七件源文件（检测原始文件SHA；不分发作者源码或游戏资源）。转换器只在通过固定源审查后生成外部派生副本；原源码不变。生成副本依法继续保留作者的原MIT LICENSE和README；转换器中用于精确结构校验的原MIT代码片段亦保留归属，见 temporal-port/LICENSE-TemporalShards.txt。
- V7.2 对齐实际 held 植物/僵尸/地格/冷却/伤害观察、原槽序、限定预测、原坐标、原作者 scope 性能调用和 Ice/Doom 延迟校时。旧 Win32 原版地址、任意进程内存、TEST/DEMO、回放/任意存档、多板 epoch 不在该固定验收入口的授权里。正常公开启动不启用新QA槽日志与私有逻辑；编译和启动均有特定私有 scope 门槛，不能把该适配当通用内存写入或普通游戏开关。
- 上游 ASetPlantActiveTime 在 AvZ 2.8.2正式版 b964abcc83fffcaa55334a3253abb6781b02772f 和 241030 3a4cd9cce49eb9bf678dd700023c39505ec33fba 的 src/avz_memory.cpp 133–143行语义一致。只在实时时点 delay−10 选择原槽序首个状态2同类型植物，倒计时与10相差不超过3才修正；超差或无对象不写。V7.2 双重槽证据、独立 ordinary planted ACK/身份、原生实时复验；过期、重复、冲突或跨板身份拒绝，不放宽容差，不改变作者动作。未知对象和被占用的独立正常修时授权不会被借用。
- V7.2 在Windows审阅单局实际跑完20波并自然到同棋盘下一选卡；原阵关键植物/4梯完整，115/115回执，worker与游戏自然0退出。最后还活1只红眼，这里的验收标准是自然跨关，不要求末波全清。该局没有出现旧的58帧倭瓜挡冰菇情况，迟观察正向来自真实SDK、host选择和真实C# Plant函数离线测试；不宣称原阵实机执行了新迟观察命令、不宣称 Win32逐帧一致或全策略通用。

## 使用固定作者转换器与 C++ 编译（Windows PCGL）

普通 x64 MSVC Developer PowerShell（不要以管理员运行游戏）。仅需本机合法取得的原作者七件输入文件；不要修改输入文件/换行，否则固定 SHA 审查会拒绝。示例中所有目录由你选择，不提交生成文件、资源或存档。

1. 仅审查（永不生成运行授权）：

```powershell
python -IB tools/avz-next/v2rt/temporal-port/temporal_convert.py $author --sdk tools/avz-next/v2rt/include/avz.h
```

通过时状态 REVIEW_ONLY_NO_LAUNCH_AUTHORIZATION，退出码4 是有意保留的只审查门槛，不是游戏失败。源件不符返回3。

2. 准备并编译固定副本（完全不执行作者，也不启动游戏）：

```powershell
python -IB tests/machine-control/AvZ2TemporalPort/reviewed_case.py --source $author --output $freshExternalOutput --verify-only
```

输出目录必须是仓库外的新目录，且其父目录已存在。生成源保留原LICENSE、README，并有映射/编译日志和 worker SHA。MSVC /W4 构建，原作者已有警告不通过 /WX 的情况不得用删除策略消除。需要仅转换不编译时可直接：

```powershell
python -IB tools/avz-next/v2rt/temporal-port/prepare_sources.py $author $freshExternalSourceCopy
```

3. **可选的一次真实固定验收**（首次请审阅源和生成副本、自己提供合法资源；不会自动运行）。仅供本地专用受审 Windows GL 环境，不用于正式存档：

```powershell
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
dotnet build Lawn_PCGL/Lawn_PCGL.csproj -c Release -p:PvzAvzPrivateCompat=true -o $dedicatedGame
dotnet build tests/machine-control/AvZ2TemporalPort/fixture/FogCobless.csproj -c Release -p:GameDir=$dedicatedGame -o $dedicatedGame
# 在 $dedicatedGame/Content 放置已合法取得的受审 GL 资源包（不随此仓库分发）。
python -IB tests/machine-control/AvZ2TemporalPort/reviewed_case.py --source $author --output $newExternalRound --game $dedicatedGame --run
```

该 fixture 只在明确私有编译开关及原作者独立QA入口中初始化空板原生槽位日志；普通发行板没有额外日志、回调或相关每帧开销。实测固定 seed3/slow FE、stage99、198旗、5000阳光、真实出怪、独立存档，音乐/音效1%，非提升令牌，隔离未切换桌面不干扰用户前台。将要求实际手工输入 RUN-DESKTOP 才能开战，输出为独立记录，勿伪造确认。没有真正 OS 沙箱隔离；只运行信任的已审阅本地策略，勿使用正式角色档。Ctrl+C用于停止。新游戏和 worker 退出码分别记录，worker stderr 独立保留。终局按20波完整连续逻辑帧、实际自然跨关/同盘下一选卡、关键植物及4梯、回执和正常退出判断；残余敌人数如实记录，不要求零才过关。

## 离线测试（不启动游戏、无需作者文件或资源）

普通 MSVC 开发者终端：
```powershell
python -IB tests/machine-control/AvZ2TemporalPort/run_offline.py $newScratch
dotnet run -c Release --project tests/machine-control/AvZ2TemporalPort/performance/ScopeTests.csproj
dotnet run -c Release --project tests/machine-control/AvZ2TemporalPort/native/NativeTests.csproj -- $dedicatedGame
```
后者直接验证编译后的真实 Lawn.dll 的校时方法，不运行游戏。固定来源转换器可选回归（须自行提供原源件）：
```powershell
python -IB tests/machine-control/AvZ2TemporalPort/verify_converter.py $author $existingExternalScratch
```
所有原始来源、生成策略、实际日志及资源仅留于使用者选定的外部 QA 区。源映射是固定版本语义适配，不会虚构原版内存行为，不默默回退到非原策略。