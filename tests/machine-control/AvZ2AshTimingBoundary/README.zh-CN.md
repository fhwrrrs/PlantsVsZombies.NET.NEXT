# 灰烬校时边界与重复普通点击

纯协议用例，不启动游戏：

```sh
python tests/machine-control/AvZ2AshTimingBoundary/wire.py /tmp/ash-boundary.json
python tests/machine-control/AvZ2AshOverlap/wire.py /tmp/ash-overlap.json
python tests/machine-control/AvZ2ObservedAsh/wire.py /tmp/ash-ordinary.json
```

真实云端小场用例（Linux PCGL Release，现有已授权资源和独立 QA 驱动，运行时新建一次性存档）：

```sh
dotnet build Lawn_PCGL -c Release -p:PvzAvzPrivateCompat=true -p:PvzReplayQa=false
dotnet build tests/machine-control/MaintenanceSmoke -c Release -p:PvzReplayQa=false -p:GameDir="$GAME"
python tests/machine-control/AvZ2AshTimingBoundary/native.py "$GAME" "$DRIVER" "$DOTNET" /tmp/ash-native.json
```

其中 GAME 为带有经授权 Content 的游戏输出目录，DRIVER 为对应 MaintenanceSmoke.dll，DOTNET 为 dotnet 可执行文件。不运行第三方作者策略。使用既有独立 fog overlap QA 初始场景：预制真实倭瓜/准备就绪的普通冰卡/真实僵尸；初始条件之后由游戏自然推进，测试驱动不再改冷却、实体或时钟。待验的专用生产校时仍会在严格校验后微调这株已确认灰烬的倒计时，这是待测功能，不是夹具伪造结果。原生 CanPlantAt 真正允许时在同一 tick 同格提交两次普通 ACard，要求真实终局 planted 和 seed-not-ready；随后两种原生观察中的唯一身份、既有 1–3 tick/专用校时规则、真实效果和 worker 正常退出均须成立。不把预制场景当作完整自然 20 波或 Windows 实体机验收。
