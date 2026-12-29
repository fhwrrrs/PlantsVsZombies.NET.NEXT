# TemporalShards 智能无炮：固定源代码私有策略迁移审计

输入固定公开仓库 TemporalShards/PvZ-Intelligent-Cobless-script 提交 11217f6d6be5396e361edb6ac92584f47ee06297（MIT），全文件组 7 项 SHA-256 精确锁定。主脚本 SHA256 e55757867e577bd2a78423199ec6e440b3e24f2e98e42ebeb9b96f0a5c92add8。此交付只含我们独立写的转换工具、原生映射与测试夹具，不含用户提供的第三方脚本、插件源码或编译结果。初始独立审计 SDK 37cfc97ad8ad47334749f1695116a2fe2059bfe0；集成后已在 ca1995bfb04a7002effdf83301a6539f4de1a9d6 复测。

## 使用和可逆性

默认拒绝输出。用户提供原始七文件目录并明确接受未全程测试的本地私有生命周期迁移：

    python temporal_convert.py /supplied/source --output /new/port --accept-private-lifecycle-port

可额外指定 --reverse-ledger /new/local.json，生成用户本机逆向字节差量；其中包含用户输入片段，不应分发或上传。逆向恢复：

    python temporal_convert.py /new/port --output /new/restored --restore-ledger /new/local.json

实测7文件均按原SHA恢复；篡改源或生成文件、未授权、覆盖已有文件均拒绝。原目录保持不动；所有生成文件、源SHA、明确修改及变换片段SHA写入用户本地 port-report.json。TEST 编译明确拒绝，不运行下载脚本。PVZ_TEMPORAL_SOURCE 指向用户提供的固定输入目录可用于重复编译审计；PVZ_TEMPORAL_SDK_ROOT可指向固定SDK。

## 真实映射范围和边界

- 活动的攻击宽度、每格冰道/核坑CD、私有全体真实实体状态、慢冻倒数、动画与绝对/局部几何字段分别映射真实原生值。未知字段/种植拒绝原因不等于可用或不存在，直接失败。明确私有隔离FE/night-pool，普通游戏与AI不打开。
- 原 _Observe 保存的 AZombie* 改为拥有值+epoch/tick身份检查，BeforeTick刷新实际集合再运行计时动作，旧值拒绝，不保留悬空原版地址。这个生命周期不同于原版可能上一tick成员列表但读取活指针字段；不能保证所有同tick策略决策完全相同。
- 注意坐标：原脚本使用 lawn-local X，NEXT原生X含board extra room。phase62 必须显式 --original-lawn-coordinates，SDK 从真实格中心推导偏移，mapper 只验证 active profile 以及逐54格原版中心x=80*col、y=120+85*(row-1)，不重复扣偏移。世界X、绝对几何左端、预测轨迹由SDK一次统一转换，局部offset/width和Y不变。源中植物读取仅HP、位置由原格公式生成，未发现HUD/植物世界X其他引用。已移除独立偏移wrapper；SDK 返回 NativeBoardAbscissa 供核验，不用于策略。
- Zamboni预测移除外部 qrmd/GetZombieAbscissas 依赖，使用实际身份和有条件原生投影；只有明确定义的domain拒绝转换为空（原代码将空结果视为不安全）并清楚计数、stderr；传输/协议错误继续失败。不是通用运动预测。
- 原始策略中的危险阈值、时序、排序、几何近似和优先顺序不主动改写；原 RemoveDuplicates按值无去重效果、无巨人时危险格旧缓存、GridHitCD注释和最大值实现不一致，均保留、不静默修bug。原版 Wait/ACard即时写内存和NEXT的合法真实回执/当前帧语义不完全等价，所有策略整局尚未实测。
- 显式生命周期迁移：原 Windows 模态同意改为用户明确本地profile同意（PVZ_TEMPORAL_PRIVATE_PORT=1）；source default与DEMO仍保持实际 A减速、D加速、S复位（原README称W但源为S），绑定真实focus键与host pace。同意只运行战斗内Q即时关闭；原模态延迟关闭、菜单关闭、OS全局/held键状态不支持。有限监督重复轮次不是原版无限注入。原 AccelerateGame/SetImprovePerformance明确不等价并启动日志说明；RemoveFog由实际独立私有scenario=2完成；不运行未经验证的Reisen/mod插件。
- TEST模式含硬编码原版 game2_14.dat 和副本回滚、进程内UI跳转，当前明确 #error，不允许覆盖任意玩家档，也不静默删除活跃行为。另行设计隔离受控可验证恢复才可能支持。

## 验证边界

默认/DEMO仅编译链接原始MIT源的用户输入临时转换副本，第三方执行0。原创新 fixture 不含第三方代码。真实FE新统一profile原生helper完成2个held帧，无任何种植OP：54格首(180,120)、末(820,545)，实际导出偏移100；实际Zamboni条件预测下一帧完全吻合归一坐标；真正flat tire id不可用得到空+明确拒绝计数；旧值句柄跨帧拒绝，私有trace剔除PZD。未使用波长改变功能，开启fixture capability仅供同一授权私有场景；新隔离档自动删除。此结果不是智能无炮原script全局运行或2000波生存证明。

集成复测：C++20/23 默认与DEMO四次编译链接全部通过；TEST仍明确拒绝。7文件精确逆转和变更/覆盖/未授权拒绝通过。真实组件运行6帧1实际小喷种植ACK；未知汽车运动不产生操作；Jack倒数106→105；南瓜壳1896时初始CD未就绪不发请求。另2002个连续保持帧自然等待CD，tick2001真实补南瓜ACK、tick2002壳1896→4000、底植株身份823保持。逐帧只一次54格校验，拒绝预测保留精确累计数和有限日志（前8次及每1024次）。全局实际源代码运行仍为0。


## Phase78 固定原作直接运行前的门槛

- 转换副本现在同时保留原 LICENSE/MIT版权声明及原README字节完整，用户本地原始文件组继续7/7可精确逆转。转换后的原逻辑只允许明确记录的接口/生命周期映射。
- 当前实机组件已推进原版 full plants、layer lookup；真实原作启动时必须协商独立private owner profile、native selected-card roster/chooser、exact hold、original coordinates、original plant lookup、full plants、grid/plant reject、seed cooldown、plant effects、fight hooks、script pace、reload metadata、board keys及Q取消，不能混普通AI路径。
- 原作者真实后续核/冰的 ASetPlantActiveTime 在确认植物存在后调用，早期SDK仅同tick操作intent，不等价；原作者远端C7–9在private fogless frame的plant reject及effect observer也需要真实全列只读映射。上述接口仍需新验证，不得以当前静态编译冒称整局运行成功。
- 原程序需在用户明示授权的独立隔离环境、固定预成阵型、自然固定seed完整20波下执行。严格现有 bwrap 自写probe重新失败（NETLINK_ROUTE Operation not permitted），本环境不运行任何生成原作者程序，不降低或移除隔离选项、不在主机裸跑。可在支持完整namespace、清环境、无网络、只读根和有限资源且独立环境预检查通过后另行验收。
