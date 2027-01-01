# R56: 同盘跨轮保留 C++ 脚本状态

**范围**：实现普通 C++ 全局对象、全局变量以及函数局部 `static` 在同一个受控生存会话内的存续。

原版参考：[AvZ 220630 的 avz.cpp](https://github.com/vector-wlc/AsmVsZombies/blob/4668cbc6de887d677ec6dab2ae0fd8772cf8bc72/src/avz.cpp#L58-L115)。同一模块在换轮时再执行脚本的生命周期，不重新加载每一个 C++ 用户变量。此前 NEXT 的游戏进程未重启，但宿主每轮另起策略进程。

## 使用

1. **用R56的 entry.cpp、include、legacy-runtime 重新编译可信的本地策略 worker**。不能只替换 Python，R55 旧 worker 不支持常驻握手。
2. 在原本能正常运行的同盘、普通模式命令上保留原有参数，把 `--max-rounds 3 --persist-rounds` 交给 `tools/avz-next/v2rt/host.py`，继续使用独立测试存档。在 Python 调用方用 `host.run_reloading(..., max_rounds=3, persist_rounds=True, fight_hooks=True, ...)`。保留已有轮数、完整性、人工确认、权限和后台保护；不要用新二进制覆盖旧验收包或删掉它的使用标记。
3. 去掉 `--persist-rounds` 就回到 R55 的每轮新进程；`--max-rounds` 不变，默认为一次，有界 1–20。模式仅在原脚本声明同盘换轮、原生战斗自然结算且下一次同盘选卡已确认后继续。整次运行的 `--timeout` 必须覆盖所有轮。
4. 结束后，常驻模式下每轮结果提供 `workerPID` 和 `registration`（同一 PID，注册序号依次增长）。这两个字段是进程生命周期证据，并非游戏通关证据。

## 哪些状态保留

- 策略本身的普通全局、静态变量、仍然存活的钩子对象保持正常 C++ 生命周期。作用域内自动变量和脚本显式重新赋值的内容仍按原代码执行。worker 启动钩子执行一次；BeforeScript、AfterScript、EnterFight 和 ExitFight 仍各轮执行。
- 相邻轮之间不复制、不序列化用户内存；棋盘、植物和炮冷却仍只来自游戏。重新检查轮次、进程配置与选卡票据，再重登记脚本。
- 上轮的定时操作、协程、输入订阅、出怪声明、选卡意图、实体观察和操作回执不带到新轮。请求 ID 仍单调递增，旧 ID 不能碰巧匹配新动作；SDK 默认炮、冰、修理器和旧版时间游标在重注册前清理。
- **不要跨帧或跨轮缓存 AGetPlantPtr/AGetSeedPtr 等借用指针。** 此模式不修复任意原版地址/私有内存、原版 ABI、全局热键或第三方插件；没有承诺所有自定义管理对象的内部行为均与原版一致。原来明确禁止的操作仍不支持。
- 跨棋盘、重新开游戏、私有调试、菜单自动返回及轮次独立日志目录不在本模式支持范围。人工中止、失去所有权、未决回执、超时或歧义均不换轮。关闭 worker 后再开会话从正常 C++ 初值开始。

## 可复现回归（无 GUI，不使用游戏或个人存档）

在完整源码根目录，使用 VS x64 开发者命令提示符：

```bat
cl /nologo /std:c++latest /EHsc /W4 /WX /O2 /utf-8 /Zc:preprocessor /D_CRT_SECURE_NO_WARNINGS /DPVZNEXT_LEGACY_SCOPED_QUEUE_PORT /DPVZNEXT_LEGACY_LIVE_EXACT_ROSTER_PORT /DPVZNEXT_LEGACY_PRESERVE_FLAG_BUNGEES=0 /Itools\avz-next\v2rt\include /Itools\avz-next\legacy-runtime tools\avz-next\v2rt\entry.cpp tests\machine-control\AvZPersistentRounds\state.cpp /Fe:state.exe
python -B tests\machine-control\AvZPersistentRounds\check.py state.exe
python -B tests\machine-control\LegacyExactReload\check.py
python -B tests\machine-control\AvZ2Reload\check.py
```

同一策略、宿主 CLI、脚本注册流程与 native worker 均真实运行；**游戏 stdio 由确定性测试替身提供**。旧模式为 `1,1,1`，常驻为 `1,2,3`；两者票据 1/3/5，各组 3 次选卡、3×1000 个计划槽读回、动作/回执 3/3。每局只给少量逻辑帧，不是实战 60 波。另测第二场新进程从 1 开始、旧回调不串轮、Q 停止、失败/早停/错棋盘、未确认离场、无回执等。
