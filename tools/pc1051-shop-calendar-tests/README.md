# PC 1.0.0.1051 对齐：G01、G02、G05

本目录是独立测试，不是游戏或存档修改器。用新建临时目录和合成档，不读取本机游戏存档；不带资源。需要 .NET 10 SDK 和同一工作树发布好的 PCGL。Linux 示例：

```sh
pub="$(mktemp -d)"
dotnet publish Lawn_PCGL/Lawn_PCGL.csproj -c Release -r linux-x64 --self-contained false -o "$pub"
dotnet build tools/pc1051-shop-calendar-tests -c Release -p:GamePublish="$pub"
cp tools/pc1051-shop-calendar-tests/bin/Release/net10.0/ShopCalendarTests.dll "$pub"/
for zone in UTC America/New_York Asia/Shanghai; do
  TZ="$zone" dotnet exec --runtimeconfig "$pub/Lawn.runtimeconfig.json" --depsfile "$pub/Lawn.deps.json" "$pub/ShopCalendarTests.dll"
done
```

- **G01**：原版 PC 价格为内部币 75/500/2000/8000（显示 ×10）；不改变特定关卡固定槽数。活动槽数 ≤9 时仍写以前的九项核心和 777。十槽局在原槽数字段写入 int32 `-0x53420A`，核心仍恰有九项；旧的 Board 结尾处再写同一标记、一个完整第十包、777。这样旧版代码在预期 777 的位置明确拒绝，不会把种子包错当 Board 数组长度。新版支持读取旧档，并非双向兼容：四级购买档与十槽局不要交给旧版运行；降级前恢复独立的旧档备份。原版 PC 与 NEXT 的局内档仍不是同一种格式。
- **G02**：记录胜场与解锁入口分开。只对新增的标准小游戏奖杯按「三项初始＋不同奖杯数」开放，受当前可开放的上限约束；不会收回历史版本已开放的入口。测试覆盖同关复胜、不同关首胜、旧档超前、非标准小游戏及封顶写盘重读。
- **G05**：保留既有 UTC 日历字段；旧字段反序列化没有 Kind，不可当作当地时间再转换。两判断都要求 PC 整秒差至少 3600，同时当前当地日期晚于上次日期。使用系统当地时区，不写死 Windows/IANA 时区名。使用系统时区数据库，当前 DST 规则变化会影响当地日历，和固定等 24 小时不是一回事。未使用修改系统时钟的方式测试。
- 对照旧版（基线 d95f3e8）时，将测试 DLL 放在**旧程序独立目录**下，以旧程序的 deps/runtimeconfig 传入 `--baseline`。生产函数应重现旧的重复解锁/满 24 小时才刷新；在修订版故意不应满足这些旧期望。

手动复验（使用独立的合法测试存档，不要在唯一的游玩档上做降级测试）：

1. 在旧版用已购三级的档案开日间无尽，选九张卡、正常种植；用菜单离开。保留整份档案副本。新版进同一关点继续，应恢复原九张卡。
2. 用有足额金币的副本进戴夫商店，检查第四档标为十槽、显示 $80,000；确认购买后应扣 $80,000 并售罄，不足额则金币与购买次数都不动。用新档进入日间无尽选十张（最后一张可从卡栏点掉重换）、正常开始，依次点击十槽中心。把向日葵放在最后一槽，点该槽、在有 50 阳光时种在空地上。
3. 正常离开、完整关闭并重开游戏，点继续：检查十张牌顺序、实际种下的向日葵、剩余阳光和该包冷却。不要用在内存原地解码代替这一项。
4. Linux DesktopGL 离屏实际场景已覆盖上述购买、换卡、鼠标种植和进程重启；Windows PCGL / PCDX 可做 Release 交叉构建，不能替代目标系统实机和物理触屏。手机三套布局的坐标命中测试也不是设备实测。
