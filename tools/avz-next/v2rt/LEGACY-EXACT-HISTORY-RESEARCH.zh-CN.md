# 独立私有实名历史槽研究（旧五环不变、未接 native 生命周期）

在37dd10c基础上新增 `legacy_exact_history.py` 与纯C# `LegacyNamedHistory`。现有 ordinary / AI / legacy QA 五槽接口完全不改。仅新独立 private profile可构造；C#条件编译 `PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT`，原生类未被GameBridge调用，不接受任意文件路径、任意脚本数据或建立通用存档服务。Python构造还要求原 source_map `verify_legacy_save_context` 完整固定文件组（含pokey8 judge.h）以及同pin `legacy_ring_candidate_plan` 的真实模式、初旗标、+2、−10吻合；仍明确 `runtime_rewrite=False`，原输出门保持阻塞。

## 槽位和边界

旧正key 0/2/4/6/8 固定分别slot0/1/2/3/4；仅shallow_dream专用 −2→slot5。不是sequence%6。sequence只标记捕获顺序，存档备份按完全相同的signed旧key覆盖。浅梦连续12次第一方合成捕获实际序列 `5,0,1,2,3,4,0,1,2,3,4,0`，−2 旧条目的SHA、序号、槽始终不变。其他组连续6次`0,1,2,3,4,0`，固定五槽；非浅梦负key、其他负key、奇数key拒绝。重复回滚后浅梦有可能出现 −8/−6/−4 等历史名称：这不是已证明第六槽能覆盖的范围。当前restore成功后停止，任何 rearm 拒绝，必须另有分支历史、真实Continue及新的独立证据后再拓展这部分，不能用正key别名。

C#类只接受同一实例生成的不可复用 ticket、两种不同的类型化 native provenance（`NormalLoaded` 与 `NaturalNormalWritten`），以真实来源 bytes 只读复制、计算SHA、严格值比对；最大每槽4MiB，最多5槽20MiB、浅梦24MiB。旧同key历史 entry 在覆盖以后不再允许恢复；恢复bytes返回拷贝，不改历史；原生读回SHA匹配后停止本会话，未调用任何磁盘接口。Python独立核对profile、mode、pin、generation、actual save round/wave/tick/flags、board session、next chooser、native receipt的key/slot/sequence/source/hash；仅认可`private-native-exact-legacy-history-v1`，新ABI与旧ordinal capture不可混用。

## 推荐最小 native 接入，待实际实施/证实

1. 只在已启 privateAvzCompatibility、可信本地 fixture 已建立 fresh privateProfileRoot、固定 mode/profile/pin/generation 且未启动旧ordinal ring 时创建单一 `LegacyNamedHistory`；授权由本地可信测试入口，不由脚本请求启用。复用现有 `ReadNativeRingNormal` 的具体无链接/正常档/容量/只读防护时，mode须绑定此新实例而不是拿旧ring隐式授权。普通入口、普通AI/CLI既不注册协议，也不分配存储。明确区分新ABI与旧 ring。
2. **初始**：`Lawn_Shared/Lawn/System/Save/LawnApp.SaveRecovery.cs:TryLoadSource` 已经读取 `CurrentBoardSaveStore().Read(source)` 并在 `mBoard.TryLoadBoardBytes(bytes,out error)` 真成功后才进入返回路径。仅 `source == BoardSaveSource.Normal`，且真实同私有profile及固定路径验证通过，记录刚反序列化的确切 `bytes` 的SHA、native Board引用/round/wave/waves/flags/tick，绝不从recovery或任意路径取得。现有 `GameBridge.BeforeUpdate` 才更新 `inputBoard`/long `boardSession`，故不能在 `TryLoadSource` 立即拿旧boardSession；先暂存有界并等待下一次真实 `BeforeUpdate` 同Board身份赋值（无错误/失效、scope仍授权），再确认原生 Continue 与紧随的 chooser（当前测试已有真实 load tick 20706 → chooser20707）。任何非原生正常加载、空档、非轮末20波、第一次 chooser 身份不对明确拒绝，不新建占位档；第一方预设档必须通过原生正常保存生成、再从新建隔离profile真实Continue。合法普通首档无对应轮末证据时也仍拒绝：不能造一个假 `round=-1`。在真实 chooser ACK 后，host才允许 worker BeforeScript 消费初始 `kind=initial-normal-loaded` receipt 并恢复白名单标量。未接入，不把既有 phase77 恢复记录冒称初始ACK。
3. **后续**：在真实 EnterFight scalar ACK 已成功、同Board活跃phase且 ready 之后 `Plan(flagCnt)` 先获得唯一native ticket。原始 flagCnt 只在入战+2（达标特殊停止），host及native双校验。`Lawn_Shared/Lawn/Board/Board.cs:TrySaveManually` 实际 `GlobalMembersSaveGame.TryWriteBoard(... BoardSaveSource.Normal...)` 成功、`mNextSurvivalStageCounter==1`、实际wave==20、actual normal bytes验证后，在现有 `ObservePrivateNaturalRoundSave` 邻接独立新 observer；不得让旧ring副作用混入。捕获的是原生轮末 bytes，不能由任何脚本直接提供。记录receipt包含 `kind=natural-round-save`, `saveAck=native-round-normal-written`, countdown=1, pin/gen/profile/mode/sequence/scriptFlag/key/slot/boardSession/savedRound/savedTick/savedWave/savedWaves/savedFlags/size/sha/source=normal。真实下一轮 chooser 同Board、round+1/wave0/tick+1/独立normal SHA吻合后，固定 Group BeforeScript 才消费。若未预先授权ticket、断线、错误、重进、错误轮、错SHA，停止exact-history；原生正常写档结果不受影响。应在native正常写成功与下一轮之间禁止旧ring合成替代。
4. **恢复**：先从可信 ExitFight 回执完成、所有已下发 native gameplay ACK 已终结、得出历史 signed key，而非脚本给路径或任意slot；使用 exact entry 的不可重用引用、pin/gen/key/seq/slot/SHA校验，普通保存/私有不保存/死亡各自走独立已验证native路径，菜单无Board与普通档双SHA原子替换由原已有安全接口负责。死亡缺档另由实际清档receipt路径单独验证；本纯类尚不涉及创建normal文件。读回再确认，`StopAfterRestore` 停止，不假装 complete RNG rollback，也不自动开始下一worker。后续需真实Continue加载期、实际恢复native轮/波/种子、generation#、旧key分支与重新捕获证明才可定义新rearm。初始/native capture/load ACK目前均只是新拟定ABI，不是已有接口可立即调用。

## 验收结果

- Python完整固定5组，只读本地正品archive SHA；7组测试通过。包含初始缺/错load ACK、错SHA、mode/profile/pin/worker、未预先plan、非自然save、负key容量和正key循环、陈旧恢复与rearm拒绝。三次已有真实原生旧ABI capture / chooser 的SHA有效，但**全部拒绝**作为新exact-history初始ACK，不能重标记成真实新接口。
- 独立 .NET 10 C# 私有限定纯内存fixture 100 assertions通过，以自己的合成字节测试双类型capture、SHA/身份、12次named-slot、旧entry拒绝及拷贝隔离、恢复后停止；非游戏、非真实normal file。旧phase77三自然轮+一恢复是独立先前实证，不能说本轮6个真实轮通过。
- 旧37dd10c C++20/23九组回归仍通过。当前无 `GameBridge.LegacyRing` 生产接口、无实际host生命周期接线、无真实初始normal ACK、未重新跑6轮、未运行原作者脚本，所有5组输出仍blocked。此patch仅提供安全结构/协议拟定和测试，不能宣布原版SaveLoad兼容完成。
