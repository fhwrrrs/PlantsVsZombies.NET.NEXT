# 真实初始正常档读取观察（独立私有 QA）

基线7a76b05。新增独立 `GameBridge.LegacyNamedHistory.cs`，只在 `PVZ_MACHINE_CONTROL && PVZ_AVZ_PRIVATE_COMPAT` 构建且可信本地fixture明确 `EnablePrivateLegacyInitialLoadForFixture(pin,mode,generation)` 时有效，先须 `StartPrivateAvzV2` 全新隔离根。固定五组pin/mode，未知、错mode、重复授权拒绝；旧ordinal ring存在时拒绝。无普通AI、普通CLI启动键，不接受脚本给路径/bytes，不写档，不启用原作者脚本输出。

- 原生 `ContinueOrOfferRecovery(resumeBackground:false)` 仅普通normal源成功读取后，`TryLoadSource` 在MakeNewBoard前检查fresh根/路径、真实profile/mode、主菜单/挑战选择页、无Board/模态、原生文件确为normal/非链接、≤4MiB。实际 `TryLoadBoardBytes` 成功后才保留原始读入bytes的有界拷贝及SHA、实际Board引用、保存时间、轮次/波次/旗数。
- 真正 `BeforeUpdate` 已分配新long boardSession，等待正常Continue后真实无模态chooser/active；同Board、profile/mode、SHA和实际state核验。same-round active只允许同round/wave/tick+0/1；若真实20波轮末normal load 后 round+1/wave0/tick+1才可标记 `originalBeforeScriptBoundary=true`（尚未实测）。`TryLoadSource` 普通读档结果不受观察器成败影响；没有写入、没有恢复、没有生成假初始槽。
- `avz-debug-legacy-initial-load` 查询状态；`... take SESSION SHA` 一次只读原生观察metadata，拒绝未命中/错身份/错误SHA/已消费/board或正常档变化。对已消费的 receipt 不再返回 SHA/Board 引用，释放有界byte拷贝。ABI为 `private-native-legacy-initial-load-v1`，明确不同于拟定exact-history捕获ABI；即使是真实正常load也 `exactHistoryCaptured=false`。
- 观察只在主菜单正常Continue调用，背景自动恢复/recovery picker不进入该observer。普通编译不包含私有观察方法。`RingPathIsRegular` 为本地可信fixture边界，不宣称通用抵抗恶意本机并发文件系统攻击。

## 实测

第一方普通游戏通过真实菜单进入泳池无尽，C++23严格fixture普通种植ACK tick1（R1C2向日葵），真实Leave确认写入正常A，实际同一进程重新选关/Continue。读取的真实档23569字节 SHA `0326F74D623A724D9520B8BE0314F05FCE01328FD27F80EC8A473663B7992BC6`；load preview round0/wave0/tick20，向日葵HP300，真实新BoardSession3、prior2，active。一次性原生receipt观察同round/wave/tick20，normal SHA 前后相同。未load早取、错误session、错误SHA、重复取均实际拒绝。没有对正式档写入。

该A为普通同轮存档而非真实旧BeforeScript轮末档，因此 `originalBeforeScriptBoundary=false`、`exactHistoryCaptured=false`。不是原脚本执行，不是六个真实轮。旧六实名槽的数据结构/纯fixture证据保留，尚无实际原生跨轮capture、回滚或rearm，不宣称原版完整存档回滚。按当前高度对齐策略验收，停在可证初始正常读取层，所有旧组输出仍blocked。

同一private-capable二进制未授权此observer的第二次真实游戏回归，也完成种植ACK、普通退出写23569B、正常Continue与R1C2向日葵恢复，SHA前后 `E6F96ACCF530D62B2D5C07A8C996659ADD4356C274D8B665EFDB8C9D2D72B71C` 完全一致；observer查询前、中、后均明确 `private-legacy-initial-disabled`，没有任何 `PVZ_PRIVATE_LEGACY_INITIAL_LOADED` 行。private 与普通PCGL release 编译均0错误，普通Lawn.dll无 `EnablePrivateLegacyInitialLoadForFixture` / `LegacyInitialLoadRequest` / `PreparePrivateLegacyInitialLoad` 私有方法名。58个既有警告，未称零警告。
