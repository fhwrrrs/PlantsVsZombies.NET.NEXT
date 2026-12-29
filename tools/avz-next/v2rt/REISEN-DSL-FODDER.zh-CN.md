# 阶段51：独立 DSL 与真实临时垫材
- 精确固定官方旧、新 Reisen SHA：3828c22fd953ebd8bcc2625cc68b1e61c6a1c0c244270fbb68d06d958aa4f00d / 047394680f19189cec115a8b89e7d8d2d33904e9c92f5b77b5a342ee2aafe9c0。后一份官方最新修正只将旧窝瓜别名 a 改 W；转换器分别核验原样摘要。
- 原样完整可执行并未证明。固定14份显式源映射默认策略主体严格 C++23 编译链接14/14（原诊断116→0）；Reisen 两个固定版本 default/TEST 均链接0错误，DEMO尚有 ASetWavelength 强制波长；TEST 的原版自动退出/重开等特殊行为仍未证明，完整原脚本实机验收0/14。
- OnWave(...) [lambda] 等真实 DSL 绑定按当前原生调度器处理，PrivateNewWaveZombies 要求实际原生刷新锚点、按原生 fromWave 找真实新生 cohort；PrivateZombiesFromWave 只筛实际活体 origin。单独私有实体 profile 才返回 offscreen/出生波次；普通观测不变。第1000轮真实自编 C++ OnWave(1) 在原生 tick600 比对实际出生 cohort 和计划50/50，普通可见帧此时仍0。
- 临时垫材 AFodder：当前所选卡定义基础冷却=750，按实际原生选中卡价格、类型排序；不是待用卡当前动态 mRefreshTime（日常待用0）。新增独立 --seed-base 选中卡定义冷却投影，已有 --seed-cost 价格。只向原生卡片和铲子提交合法操作，需 --card-proof 精确持有 tick；必须拿到真实种植 ACK 与实际控制身份才能铲自己种的那株，替换对象和已有支撑层不误删。原版直接删除及其额外删除荷叶/南瓜/花盆不是等价的输入；本适配刻意只铲自己的确定身份。模仿者48仅在提供实际身份的四字段原生铲除请求中开放，不扩展无身份任意操作。老波触发 PREV_WAVES/CURR_WAVE 需显式私有原生出生波。
- 真实 fog 预置自编测试36帧9/9 native ACK：自动小喷菇 tick5/6种/铲；手动垫材 tick10种、tick14提前铲、tick16替换花盆，原 scheduled 切点未误删其ID；模仿者tick25/27真实种铲；tick30/34只移除自己在花盆上种的向日葵，花盆ID828保留。真实原生卡定义750、实际价格、普通冷却0反例可追溯；源图并非自然通关或原版外部脚本执行。
- 源码转换25/25、host11/11、原 timeline/price-array 单元回归均通过，普通和独立私有 PCGL 0编译错误。下一阶段继续处理 DEMO 私有强制波长的真实定时、扩展公开历史脚本和互动回放，未发布、不合并、不开始AI。
