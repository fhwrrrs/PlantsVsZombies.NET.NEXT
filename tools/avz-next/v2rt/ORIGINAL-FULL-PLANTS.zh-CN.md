# 阶段75：原版兼容全植物只读快照

仅限可信本地AvZ兼容脚本的隔离调试构建。调用内部 host.run_live 时，显式声明
original_full_plants=True，并同时声明 private_avz/private_entities/exact_sync/
original_lawn_coordinates/original_plant_lookup=True。不是普通CLI参数、AI训练接口或正式游戏模式。
原生另行协商 private-avz-plant-details-v1；只接收生存战斗当前 held tick 与 epoch；
旧原生能力不支持时拒绝，旧C++ wire和未选择本能力的程序保持原行为。

- 实际所有者植物行取自 native 多层植物列表，筛选 !mDead&&!mSquished&&HP>0。
  原版 iterator 的已知条件是 !IsDisappeared&&!IsCrushed；这里额外排除HP<=0，因此不能称为原版全部物理内存槽、DataArray 或已消失对象。
- 每个行使用真实 mPlantMaxHealth、mIsAsleep、mX/mY 及纯 GetPlantRect；
  空值不是0。不认识的字段返回未观察。当前只证明炮的原版编号35/36/37/38映射；
  实际实时烟雾及白天验证了 Arming(35) 与 countdown，其他炮状态不是实机实测证据，
  非炮状态明确不可读取。SDK水平防御矩形仅暴露left/width，native独立记录完整矩形。
- 独立 PRIVATEPLANTS/PPD wire 记录，绑定 epoch/tick/身份、数量、范围、native顺序，
  与公开字段交叉校验；私有记录排除正式trace。公开 f.plants 与动作验证不扩充。
- AAlivePlantFilter、AGetPlantIndex/Ptr/Indices/Ptrs、当前AMainObject::PlantArray和handle
  使用完整独立 dense view（不是原版物理索引）。其他profile保持原逻辑。
  每个完整值、数组、handle、iterator限当前观察；过期owned copy明确拒绝。
  raw pointer 仍借用当前frame，并不提供跨tick悬空指针安全保证。
- 炮/咖啡/维护/铲除等内置动作保持原公开门禁；炮恢复时间的完整dense索引只映射到真实
  当前公开identity，不读取额外隐藏cooldown。没有公开值时保持未知或原失败。
  本能力不赋予新的执行权限，不施加调试modifier，不改变普通游戏/AI。
- 自研原生QA临时生存夹具在实际fog中产生两个炮、坚果与真正native蹦极吊起植物，
  在白天有真实睡眠冰菇。此测试不是第三方完整脚本的运行，也不宣称所有植物状态兼容。
