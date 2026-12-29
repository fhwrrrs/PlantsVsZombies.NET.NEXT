# 显式私有实体详情
仅显式授权的独立本地原版调试场景，须有 private-avz + private-entities + exact-sync、真实生存棋盘和匹配 epoch/tick。普通玩家视图、训练、AI CLI、公开 trace 不增加字段。PrivateCurrentZombieArray() 是实际符合既有活体谓词的 native 实体快照；包含场外/雾中活体，不是普通可见集合，也不是原版进程内存数组。
新记录 PZD 追加完整经验证的当前原生相位映射、倒数、减速/冻结/黄油计数、Y、身体动画归一化速率、原始局部攻击/受击矩形及实际有效水平碰撞区间。旧 PZ/PZH 仍被接受，缺失的新字段明确抛异常，不用0冒充；某字段未知亦保留明确未知。Details 为只读观测来源的 C++ 值（对副本赋值不会修改游戏），保留快照不是当前状态，需要按身份在后续帧重新查找；动画 proxy 进一步检查捕获 epoch/tick，不允许陈旧动画冒充当前帧。
不能等同所有实际原版状态：NEXT 扩展相位没有已核对的原版映射时返回未知。某些各类型 animation/collision 不可用也返回未知，不依类型猜值。
实际原创新 fixture 使用 native AddZombieInRow、ApplyChill、ApplyButter、HitIceTrap 在隔离游戏首次建立五种场外活体，真实更新后连续五帧匹配当前 SDK 值；保留数据与独立测试直接原生字段日志交叉核验，并验证普通视图0、默认 trace 排除 PZD、旧动画拒绝。原版智能无炮样本迁移仍需独立完成界面/生命周期/插件语义，不能将本接口视作整份脚本运行通过。
