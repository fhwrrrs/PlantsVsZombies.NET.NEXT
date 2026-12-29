# 原版 AvZ 的 lawn X 与 NEXT 的 board X
两个坐标域不能混淆。当前 NEXT 的 native board X 在左侧保留100逻辑像素，第一列实际中心180；原版 lawn X 首列中心80。之前的默认 SDK 仍准确返回 native board X，原版脚本中固定阈值若不转换却会偏一格以上。请为原始 AvZ 数值逻辑明确选择 --original-lawn-coordinates；Python host 参数 original_lawn_coordinates=True，同样适用于连接 v2 SDK 的历史旧版适配器。该模式自动使用真实当前格中心，不改普通游戏、普通CLI、AI训练、native输入行为或原始 wire 观察。
- 通过当前可观测有效格中心 x - 80*col 建立真实偏移。至少两不同列可确认并要求所有实际可观测格一致；未知/跨度不符/未协商一律拒绝。不硬编码100。
- APlant、AZombie、PrivateZombieObservation 的 Abscissa，世界坐标有效攻击/受击/防御左端，AGridToCoordinate 的 X，同一兼容域；Y、矩形宽度、局部offset及计数原样。PrivateGroundMotion 整条条件预测也转换。NativeBoardAbscissa() 仍保留原始值用于核验；不能用它执行原版阈值。
- 原版格号/列浮点向真实游戏的鼠标、种植、铲除、发炮目标仍走现有 native hit-test，不二次换算。AMouseRow/Col 返回真实格位置，不是像素坐标。现有原生炮Target计算已从实际LAWN_XMIN推导真实点击位置，不能再加偏移。
- 原版输入脚本的像素型手写 HUD 和世界坐标不自动视为同一域。APainter 字面参数仍是屏幕锚点；格源HUD需要另行实际board-to-screen转换，尤其屋顶、窗口分辨率和S缩放。此阶段未把该视觉功能冒称完成。
- 原版全体 alive 集合并不等于普通公开观测数组。兼容数值转换不会凭空显示普通不可见对象；需要真正离屏/雾中数据的本地调试脚本另行使用独立私有实体观测或显式迁移，普通AI不泄露。
