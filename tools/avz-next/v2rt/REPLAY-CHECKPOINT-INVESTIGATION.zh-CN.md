# 阶段39：原生历史快照调查（非完整 AReplay）

原版参考：固定上游版本 `b964abcc83fffcaa55334a3253abb6781b02772f` 的 [Replay 实现](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_replay.cpp)、[接口](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/inc/avz_replay.h)。原版保存实际游戏 dat、历史索引、鼠标和特殊模式状态；可切换、浏览和回退历史，并在退出时尝试恢复浏览前存档。其插值与原程序私有状态处理不可直接假定与 NEXT 相同。

NEXT 已有 Board.SaveToFile、TryLoadBoardBytes、正常存档恢复中新建 Board 的路径，但 Board 游戏存档不保存全局随机数生成器和静态对象 ID 分配器的完整状态。故仅保存 Board 不是完整时间回滚。

本阶段仅添加隔离 QA 驱动与自编写 C++23 测试；无生产代码、原版源码或普通存档的改动。测试使用真实 PCGL、临时 profile、正常 C++ SDK 种植动作；原版脚本没有执行。复现：

```sh
python tests/machine-control/AvZ2ReplayCheckpoint/live.py GAME_DIR DRIVER_DLL DOTNET OUTPUT_JSON
```

* 正常种植 tick20 返回真实 planted ACK。历史 A tick5，无向日葵、1500阳光；B tick30 有向日葵、1450阳光；浏览前 Live tick66。三次实际 native Board 加载成功，输出 800×480 实际游戏画面，均非空且像素 SHA 不同；绘制前历史逻辑 tick 未推进。
* 4/4 checkpoint 复载符合测试采集的公开语义字段（逻辑时钟、阳光、波次、倒数、植物状态及血量、卡片使用及冷却、僵尸位置/阶段、子弹及阳光）。这不证明所有内部状态相同。
* 反例：正常自然落日事件前 tick524 保存，第一次 tick525 的阳光 x601、下次倒数480；复载同一 checkpoint 后真实 tick525 的阳光 x326、下次倒数572。未固定种子、未强制触发、未修改倒数。真实随机延续不一致。
* 因此尚不能把原版 AReplay 映射为完整功能，不允许静默成功。第三方 14 份参考脚本矩阵不变：原样 6/14、转换后 8/14 编译链接，原脚本直接执行 0/14。

后续必须解决隔离会话的随机数、对象 ID、其它时钟和全局状态，并独立验证实际还原后多 tick 演进及正常输入；单独历史预览只能明确标记为预览功能。禁止将原版私有内存补丁或改变正常玩法的强制事件直接映射为正常游戏行为。
