# 普通双炮真实原生小场
Linux PCGL Release + 对应 PoolSmoke.dll（独立 QA），需要已获授权的 Content。使用新的临时存档；初态预制两门游戏内玉米加农炮/1500 阳光，之后不再改游戏状态。实际通过生产 host.py 普通 exact-sync 调用，发射回执、炮身份、冷却及原生投射物爆炸事件均须满足断言；不代表所有阵型、第三方脚本或实体机 20 波通过。

```sh
python tests/machine-control/AvZ2CobNativePair/native.py "$GAME" "$DOTNET" /tmp/native-cob-pair.json
```

普通 SPACE 反序两炮同 Tick 发射，重复请求不能抢占同一保留源；下一刻 PRIORITY 预订两门自然冷却、同 Tick 实际再次发射。游戏内原生爆炸记录验证目标行、坐标及四枚投射物身份。

配套小数落点即刻/未来校验（两个独立临时档，旧 SDK 需明确提供本地版本；不是远程或非授权来源）：
```sh
python tests/machine-control/AvZ2CobAimNative/native.py "$GAME" "$DOTNET" /tmp/native-aim-new.json candidate
python tests/machine-control/AvZ2CobAimNative/native.py "$GAME" "$DOTNET" /tmp/native-aim-old.json baseline "$BASELINE_SDK"
```

追加场景（每条使用独立新存档，不控制游戏随机种子）：
```sh
python tests/machine-control/AvZ2CobNativeRefusal/native.py "$GAME" "$DOTNET" /tmp/native-cob-refusal.json
python tests/machine-control/AvZ2CobNativeFog/native.py "$MAINTENANCE_GAME" "$MAINTENANCE_DRIVER" "$DOTNET" /tmp/native-cob-fog.json
```
普通泳池拒绝测试第二炮选择过近目标，要求真实拒绝、该炮仍准备、35 个自然 tick 后换合法目标重新发射并确认双爆炸。相同远目标本身并不保证原生拒绝。雾夜采用既有测试驱动按真实能见度初始安放一门可见炮和一门遮挡炮，只走普通模式，遮挡炮状态与冷却未知且无法发出请求，可见炮须真实发射和爆炸。
