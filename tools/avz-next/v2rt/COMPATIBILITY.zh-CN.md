# AvZ / NEXT C++ 兼容验收矩阵（阶段36最终普通可移植范围候选）
范围：C++源码迁移，针对游戏公开状态与普通合法动作；不承诺旧32位进程地址、二进制ABI或修改原版行为。现有NEXT普通游戏默认不受脚本影响。本阶段独立候选，未推送、未合并、未发正式版本。

## 一、公开接口族与真实验收
|接口/行为|当前证据和边界|
|---|---|
|C++源码构建|旧接口保留C++17；v2自编C++20/23严警告编译实际验证，RAII容器/智能指针管理自有所有权，明确短期borrow和过期防护；不是原版ABI。|
|选卡/开局|显式原生chooser与完整有序牌组；原生警告不自动确认、同ticket同前缀人工恢复；原版强制出怪默认拒绝，只有显式自然适配披露差异。显式 `--allow-deck-fill` 保留非空声明卡组顺序，按普通可用候选补满，不自动添加模仿者；原版0间隔仅在该选项下改为1cs原生节奏。实际7→10卡同ticket确认，1/1小喷菇ACK。|
|普通实时种植/铲除/拾取|原生逐动作ACK、选择候选格与合法性；ASeedArray的lvalue只读地址/临时值不悬空，批量AShovelPosition全列表预检后普通点击。实际三格3/3，南瓜后内层植物仍在，无效列表0命令；默认拾取可关。原ACard同步Plant*不伪造：显式 `--card-proof --exact-sync` 的RequestObservedCard→真实ACK→ObservedCardPlant返回当前公开值代理，在确切同动作唯一新plant identity并与后续可见帧吻合时才有值，失败/消失/歧义/不可见均空；原ACard仍保留void，ARemovePlant直接删除不支持。|
|时钟/普通调度|AConnect timed/predicate/coroutine、OnWave/At、负时刻已确认lead、精确租约、实际炮/冰核时钟，未知/错过拒绝。AAssumeWavelength、Trig、ASetPlantActiveTime只验证自然事件，不改波次/计时器。ASkipTick为明确host pace迁移，谓词与时刻目标实际帧执行，恢复原节奏，不跳原生逻辑/不跳决策；实机60逐帧、tick40恢复，缺目标帧拒绝。原版私有RefreshCountdown不暴露。|
|炮/冰核/维护|ACobManager可见炮、普通实机发射、冷却、补炮、屋顶实际几何、APlantFixer/AIceFiller、自然I/N及候选；原生实际爆炸与下一观测相差1tick，碰撞可提前，不篡改弹道。公开可见炮阶段35–38、可见Arming实际倒计时仅只读；动画私有地址/AnimationCode不支持。|
|公共实体/地形/生命周期|当前公开HP、位置、碰撞区、动画可见阶段、AliveFilter、种子状态/价格、当前真实生存轮次（普通泳池同板round0→1，2480帧、两次实炮；W2000无尽native round99→100另证）；街面预览三态未知拒绝。雾中隐藏敌人、遮挡炮及私有未来表拒绝。原版读当前round的MPtr/MRef改为SurvivalRound()；无任意指针兼容。|
|日志/节奏|ALogger<AConsole/AFile>与标准put_time；显式隔离输出、限定预算，不覆盖其他文件；本地随机不影响原生RNG。|
|原版键控/菜单交互|显式 `--board-keys --exact-sync` 支持注册时AConnect(char)的A–Z/0–9普通战斗板焦点按下边沿，不监视桌面、菜单、文字输入或未订阅按键；本机真实游戏组件测试K@10、P@40、K@50，仅3次回调，重复、未注册、失焦排除。非物理键盘实测。阶段36提供显式普通菜单点击入口、原生保存确认退出、非阻塞AMsgBox本地通知、AOnAfterInject迁移为本地worker启动注册；原版自动点掉继续/不保存退出/直接启动或回滚不等价。AEnterGame核对显式host菜单模式，运行时自动重开拒绝；ABackToMain()停工后仅请求原生Leave对话框，由玩家确认，不允许false丢档。|
|回放/安全边界|已有公开可见决策带与普通动作回执；不提供原版aReplay整局内存/存档回滚、随机seek、硬地址MRef/MPtr、AGetPvzBase、ZombieList未来50×wave表、强制出怪、舞王作弊、直接写对象、强制动画。原版私有预测GetZombieAbscissa仅应改成当前公开观察策略，不能回填隐藏或未来位置。|

## 二、原版14份与两份用户旧脚本
固定官方源 b964abcc83fffcaa55334a3253abb6781b02772f；六份完整原文严格C++23语法及链接可通过，但这不等于能直接运行：均可能依赖规定阵容/精确原版波长/部分牌组。全部外部原文只编译链接，0直接执行。此前严格隔离探测bwrap因NETLINK_ROUTE Operation not permitted失败并按规则停止，未绕过。用户上传classic12.cpp、PD+ICE2+PSD=1.cpp原文另严格C++17链接2/2，0直接执行。

|源文件|严格原文语法/链接|主要未移植或显式差异|
|---|---|---|
|dsl/fang_kuai_8|是/是|原版强制出怪、Trig波长假定；七张部分牌组和0间隔现有显式普通选卡迁移，不保证自然波长吻合|
|dsl/jing_dian_4|是/是|原版强制出怪、波长假定；第29阶段经典四炮数据阵型独立自然迁移完整20波非原文执行|
|jing_dian_12_connect|是/是|强制阵容和典型精确波长；原文只链接，独立数据计划真实炮/冰核动作证据|
|jing_dian_12_co_await|是/是|同上，协程生命周期实测但原文未执行|
|jing_dian_4|是/是|原版强制出怪、ASetPlantActiveTime强制激活迁移为实际时刻验证，独立真20波|
|tian_tai_10|是/是|原版强制阵容；普通屋顶炮、落点、真实时刻与修炮已独立验证|
|alterit__fe_97_no_cob|否/未链接|普通菜单/通知已有显式安全迁移；原版无保存返回、强制重开及私有UI地址不等价；原版私有AGetPvzBase、存档反复重来不可直接模拟；ASkipTick host迁移已覆盖|
|artificialabyss__re_10|否/未链接|普通聚焦键已覆盖；菜单/通知已有显式迁移；ACard同步指针改真实ACK与值代理；aReplay内存seek、私有动画索引/AGetPvzBase/RefreshCountdown未来刷新不可提供；普通炮State/Countdown/冷却/日志/节奏已覆盖|
|h2o__pe_3c8p|否/未链接|普通聚焦键已覆盖；TickPlanterPlus的同步ACard成功/指针需迁移异步ACK与值代理；lvalue seed array、批量铲、公开轮次/日志/SkipTick已覆盖；MPtr/MRef、私有速度/位置预测、原始Fire索引、舞王作弊不可直接支持|
|pokey8__fe_10|否/未链接|普通聚焦键及安全菜单/本地消息迁移已覆盖；AOnAfterInject生命周期改原生工作者；ZombieList未来波、私有judge、aReplay整局状态seek、舞王作弊不可直接支持|
|reisen__fe_24|否/未链接|独立外部mod/mod.h及SetZombiesPlus/main.h依赖，不能虚构实现；依赖包含强制出怪，与自然公平策略不等价|
|shallow_dream__pe_alternative_16|否/未链接|普通聚焦键及安全菜单/本地消息迁移已覆盖；aReplay整局状态seek不可直接支持；AFile及ASkipTick迁移已覆盖|
|jing_dian_2|否/未链接|普通聚焦键及安全菜单/本地消息迁移已覆盖；ACard同步返回需异步ACK与值代理；AOnAfterInject改原生生命周期；私有MRef、ARemovePlant直接删除、aReplay内存回滚不提供|
|liang_yi|否/未链接|原脚本强制AvZ2 2.3.3 230501版本与私有judge；不是新SDK应冒充的版本。曾独立迁移公开判断并链接，原文不运行|

完整失败诊断与精确原文SHA写入本阶段证据JSON。阶段34→35→36的诊断162→137→116，六份原文严格链接成功数稳定；诊断数量含连锁编译错误，不等于独立功能数。

## 三、独立迁移真实战斗（并非外部源直接运行）
- 经典四炮真实阵型：夜泳池原码数据45层/10梯子/4炮，十槽逐项确认，独立普通自然20波，终局34235原生transition；22/22普通炮、实际22弹，冰核/樱桃原固定条件不满足均未发，不能算完整原策略。见阶段29。
- 经典十二炮受审查的动作表：55条计划，真实27炮至自然W12失利，25取消；没有把源代码转换动作表称为原C++程序；见阶段11。
- 真实W2000高难普通无炮回归（阶段34，真实GL候选，独立预成阵、stage99 wave19合法快照，实战不改变出怪/钟/阵型）：下表每例实际50个本波战斗敌人、普通下一chooser同板stage100/wave0、flags200、64初始植物层/4梯子对齐。不是2000波从零通关，也非原外部高难脚本直接运行。四组独立迁移源C++20严格警告编译实际运行，并以C++23严警告链接最终SDK。
|类型|实际种植ACK|自动拾取|永久阵型缺失|自然完成|
|---|---:|---:|---:|---|
|慢|15/15|79|0|同板下一chooser|
|变|10/10|74|0|同板下一chooser|
|快|6/6|59|0|同板下一chooser|
|急|9/9|57|0|同板下一chooser|
40/40真实合法种植、共269实际拾取；每组1次原生冻结，慢/变各2真实核坑。慢/变终局仍有2/5个战斗敌人，快/急0；不声称全杀。每组阵型永久缺失0，完整读回校验及原生回执、trace SHA有证据。此是预置单个W2000高难段用户指定的四类回归，不代表所有随机种子。
- 同板真实round0→round1公开状态与两次原生炮、批量普通铲/SeedArray地址及ASkipTick普通逐帧速度迁移均阶段34新实机验证。没有添加原生私有风险行为。

## 四、最终交付范围和剩余分组（不以诊断数当完成度）
1. 已关闭普通可移植高价值缺口：显式聚焦游戏键边沿、部分牌组普通补位/0间隔、安全菜单UI导航/保存确认、本地通知/worker启动、真实ACK后唯一身份值代理。其余旧脚本自动重开、同步即时Plant*、覆盖或跳过原生存档确认不等价；有明确的当前公开异步迁移，不虚构原版同步结果。
2. 分别检查真实策略的公开状态必要性；有必要才补当前公开信息，避免增加只为编译空壳。高阶外部脚本如需完整运行，必须有安全可用隔离执行环境且尊重授权；当前外部原文不运行。
3. 明确非目标：原版内存ABI、隐藏/未来信息、强制刷怪/改计时器/跳过真实逻辑、舞王作弊、直接RemovePlant、任意回放内存/存档状态、未授权第三方mod与硬编码版本。不会以空壳/默默忽略来获得满兼容数字。

## 五、可信本地复现实验（无需现在执行）
1. 保留独立分支和原有存档，确认源码许可/安全性。把固定参考源码的zip准备好，当前仓库中从根目录运行：
   ```text
   python tests/machine-control/AvZ2OfficialMatrix/inspect.py <pinned-reference.zip> matrix.json
   python tests/machine-control/AvZ2OfficialMatrix/link.py <pinned-reference.zip> matrix.json links.json
   python tests/machine-control/AvZ2OfficialMatrix/user_link.py <user-provided-classic12.zip> legacy-links.json
   ```
   以上只对原文严格编译/链接，六份和两份链接产物都在临时目录内自动清理，不执行。当前可复现的高难普通迁移入口是FogCobless2000/check.py的 `play --late-ready --fight-hooks`，使用明确隔离的预置阵型，持续只观察/正常输入。
2. 若用户在自己可信的环境未来确认特定脚本源码已审查、有授权和适当隔离，可以从本地审查过的源码编译自己的可执行文件；不运行来源不明的下载二进制、不使用原版硬址修改。SDK host不是任意C++的执行沙箱。为自己的普通原版兼容脚本举例（非原版强制刷怪脚本的原样运行承诺）：
   ```text
   g++ -std=c++23 -pedantic-errors -Wall -Wextra -Werror -Itools/avz-next/v2rt/include tools/avz-next/v2rt/entry.cpp <reviewed-own-script.cpp> -o <trusted-worker>
   python tools/avz-next/v2rt/host.py --game <Lawn.exe-or-apphost> --saves <new-disposable-save-dir> --trusted-script <trusted-worker> --preview-roster --select-cards --exact-sync --cobs --timeout 300
   ```
   正常游戏菜单由人选择，不注入进程。完整原版若包含ASetZombies、私有MRef、同步ACard回执等，拒绝/编译阻塞是正确的安全结果。若明确接受自然阵容差异，才用已提供的 `PVZ_NEXT_NATURAL_ROSTER_PORT` 编译开关及host `--allow-natural-roster-port`；这不是原版出怪兼容，主机必须披露差异。需要的牌、场景、已摆阵型、自然时间和可见信息都必须由正常原生条件满足。部分牌组需显式增加 `--allow-deck-fill`；游戏内动作键需显式增加 `--board-keys`，在普通战斗板有焦点、注册AConnect(char)才有效；不会采集任意桌面键。对原文精确运行的外部隔离限制仍未解决，不能把可信本地测试建议当本阶段实测通过。

## 六、阶段35新增实际验收（前一候选）
- 部分牌组真雾夜十槽，从原生街面预览、7张声明[8,9,14,16,27,10,25]到补[0,1,17]、同ticket确认后实际小喷菇ACK tick1，2帧；无锁定/不可用卡绕过。
- 真雾夜普通游戏widget边沿测试：注册K/P，无原版键盘全局钩子；测试驱动只在原生WidgetManager中分发正常游戏按键。K10、P40、K50各一次；X20未订阅、K30无焦点以及重复KeyDown均不触发。实际小喷菇ACK tick10、60逐帧，非物理键盘或Windows运行实测。租约解除、失效、退出清空订阅；不在普通未授权游戏注册或采集。
- 编译语句兼容不是100%原文直接执行兼容。最终候选是普通合法当前可见行为范围的可移植SDK，不承诺八份私有/外部依赖的原文无改动运行，以及任何未经验证的原版第三方脚本。是否合并或正式发布交由用户后续决定。
- 最终候选新GL复验未开启上述两项的普通W2000急速旧策略：预成阵64层/4梯子完整读回、实际战斗敌50，真实9/9合法种植、53实际拾取、1冻结，原生tick6406自然进入survival-transition，tick6905同板stage100下一chooser，flags200；初始植物层、永久阵型、梯子缺失均0，终局战斗敌0。共有1228个非精确快照帧，不假称逐tick；随机运行的拾取个数不同于阶段34，属于正常情况，不作为等价性随机保证。

## 七、阶段36最终新增验收、接口迁移示例
- 普通生存模式3的原生三步菜单点击实际进入LevelIntro；其街面预览协议不支持，明确停止后另用泳池无尽13完整原生回归。仅QA驱动在全新临时档预置解锁，不是从零解锁通关；生产接口只点击真实可用按钮，绝不写模式、配置、奖杯或存档。
- 真实泳池无尽13：More Ways→Survival→对应开启卡，通过普通WidgetManager鼠标与ScrollWidget子控件命中，十张原生选卡ticket绑定；本地AOnAfterInject迁移worker启动执行1次，并输出两条AMsgBox非阻塞通知。tick1合法种植ACK、第二次同卡seed-not-ready；tick2当前帧可见且ID与同一次原生点击新植物唯一吻合，返回向日葵id823值；普通铲除ACK tick2，后续值代理为空。总3帧3次原生终结回执（1种植、1失败、1铲除）。不把该证明称为即时原版指针。
- 在无测试人类输入时，原生Leave确认仍开，board=true/scene=Playing，返回human-confirmation-required。独立另一运行由测试驱动等待800ms后模拟人类真实Yes，实际回主菜单及写出正常存档文件；生产控制器没有确认对话框的命令。原版不保存退出false、原生临界/保存恢复、未解锁或遮挡按钮拒绝。
- 宿主参数：`--menu-start 13 --preview-roster --select-cards --exact-sync --card-proof --worker-start-hooks --script-notices --menu-return --menu-wait 60`。明确选模式；原生已有存档提示必须真人处理。AEnterGame(mode,...)只能在注册/worker启动核对同一授权mode；无动态重开。AMsgBox::Show是限额本地标准错误通知，而非阻塞系统消息框。ABackToMain(true)只在正常已观察战斗、无待处理动作中停止worker并请求保存确认；不支持false。
- 对依赖即时ACard返回指针的旧脚本，明确改为异步逻辑：
  ```cpp
  auto request = AvZNext::RequestObservedCard(ASUNFLOWER, 1, 2);
  // 在之后的正常 AConnect 或协程观察回调：
  if (const auto* receipt = AvZNext::Ack(request)) {
      if (auto value = AvZNext::ObservedCardPlant(request)) {
          // 当前公开值代理，不是原版对象指针；消失或无法证明时为空
          // 可使用 value->Id(), value->Row(), value->Col() 等公开值。
      }
  }
  ```
  只有单次exact普通card点击承诺该身份证明；不宣称定时或批量候选、消耗型、歧义和同期看不到的植物有值。真实ACK依然区分成功/失败。此为普通可移植接口范畴，原版外部二进制直接运行依旧未执行、私有修改/回滚/第三方依赖不在目标内；不追求虚假100%。
