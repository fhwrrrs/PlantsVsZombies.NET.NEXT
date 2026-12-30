# 真实 CLI 掉落遮挡回归（桌面 GL / Linux）
本用例只针对隔离测试存档。不要在已有存档或日常目录上运行。
它编译单独的测试入口，在正常游戏循环中布置可重复的泳池局面；通过生产 `pvz_play.py` 的 `show`、`do` 和 `--jsonl` 发出动作。八类物品覆盖格心、玉米炮的六个选取点及实际瞄准点。除专设的同格布置、卡片/炮就绪和奖励阶段外，种植、铲除、击发、炮弹及拾取均使用真实游戏代码。测试入口从不编入发布版；它不是原作者脚本的 20 波验收，也不是 AI 胜率测试。

准备：.NET 10、Python 3、可运行的 DesktopGL Release 游戏目录及你合法持有的兼容 Content。不下载游戏资源。发布 CLI 工具保存在 tools/live-ai/。

```sh
# 从仓库根目录运行。GAME 是现有构建的绝对路径，含 Lawn.dll、runtimeconfig、deps 及资源。
dotnet build tests/live-ai/BattleDrops/Fixture.csproj -c Release -p:GameDir="$GAME"
SDL_VIDEODRIVER=offscreen ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1 \
python3 tests/live-ai/BattleDrops/check.py --game-dir "$GAME" \
    --driver tests/live-ai/BattleDrops/bin/Release/net10.0/Fixture.dll \
    --out /tmp/pvz-live-drops-NEW
```

核验：银币、金币、钻石、三种阳光、普通植物礼盒、巧克力各覆盖种植/铲除/发炮/显式领取。通过独立对象 ID 确认前三项没有顺手吞掉掉落；后者仅领取明确指明的对象。额外检查南瓜外圈/本体/荷叶逐层可达、可用种子和奖杯不被覆盖穿透、奖杯领取只能走专属动作。状态和失败原因都能通过 CLI 文本/JSON 获取。触碰判定会随游戏进展变化，不要重试过期快照。
