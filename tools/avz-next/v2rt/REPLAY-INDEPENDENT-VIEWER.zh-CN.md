# 阶段41：独立历史画面、原现场无污染

使用两个不同的真实 PCGL 游戏进程、一次性新存档路径和同一私有临时交接目录。Live 和 viewer 都是通过显式 `-p:PvzReplayQa=true` 编译的测试驱动，主机仅执行自行编写的本地 C++23 正常种植脚本。未直接执行原版外部脚本。正常 PCGL 游戏编译不会包含此测试入口。

测试流程：Live 记录真实 tick5/30 原生 Board.SaveToFile；正常卡槽种植 tick20 获得真正 planted ACK。临近真实自然落日的 tick，Live 停止 Update/Draw（不重载、删除或替换对象）；独立 viewer 只在其自身游戏进程中重新构造并复载历史 Board，真正绘制 800×480 游戏画面，核对状态投影与像素。控制器结束历史查看后显式恢复 Live。

`tests/machine-control/AvZ2ReplayCheckpoint/independent.py` 采用与阶段40单流 QA 相同的驱动构建方式运行，不启用粒子分流选项。

首轮：历史 tick5 无目标向日葵，tick30 有，两个 native 画面不同且非空。Live PID112、viewer PID90，Live tick628 保持原 Board 和 EffectSystem 对象、原生存档字节和公开状态以及真实 RNG 日志 seed、调用位置67143、不可变日志引用；恢复后真实 tick629 落日 x519、倒数509。63个实际追加 RNG 调用逐个由独立 seeded System.Random 验证一致。

第二轮增加至少一秒显式停止期间保持 Live：证据 JSON 记录真实 holdWallMs、相同对象、相同原生存档 SHA、同一 RNG 日志引用与真实下一 tick。所有断言通过。原生快照字节只存在于本地受限临时目录，退出清理，不进入交付证据。

这证明在研究用不分流的受控 seeded RNG 现场中，以独立进程实现历史画面预览并返回现场是可行的；没有重建/回滚 Live，也不需要改变普通游戏的粒子随机流。尚未实现将该测试接口暴露为用户的 aReplay、真实任意历史继续演进、原版插值、特殊模式或完整游戏内键盘切换，不把这项测试计为原版全部兼容。
