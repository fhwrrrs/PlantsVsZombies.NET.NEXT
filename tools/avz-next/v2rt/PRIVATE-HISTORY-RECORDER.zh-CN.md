# 阶段43：源代码驱动的原生私有历史记录

新增明确命名 AvZNext::PrivateHistoryRecorder，使用真实原生 Board.SaveToFile；不是 AReplay 全功能的替身。接口支持 SetMaxSaveCnt、StartRecord(interval,startIdx)、Stop、GetStartIdx/GetEndIdx/GetRecordIdx，实际结果由私有 host ACK 确定，未伪造索引。尚未实现原版历史播放过程中 W/E/R/A/D 跨帧控制、完整回滚、SavePvzState 或任意目录。

只在阶段42的独立专用本地测试入口下、明确使用 PrivateHistory 对象才开放。普通 host CLI 无私有历史开关，不传递原始 bytes 到 C++ worker、不进入普通记录/训练。专门的 native capture 绑定实际 held epoch/tick；前后确认 lease，验证 native 保存成功、大小和 SHA256。Host 只在自己生成、权限受限的临时目录写实际历史，单帧上限2MiB、总字节上限256MiB、索引区间有界、最多2000帧；先按需淘汰最旧帧。失败必须释放 held tick，退出时实际清理临时目录。没有真实玩家存档访问或修改。

## 实测
- 90真实 ticks，间隔5、起始索引8、最大4帧，真实保存16次；停止索引24，实际保留20–23，普通种植获得一个真实 planted ACK；停止后 native tick102→135。临时目录已清理。
- 压力620真实 ticks、间隔10、61实际保存、128KiB限制，保留57–60（4帧、122371B）；620帧共10.32秒（包含 exact-sync 的额外操作开销，并非普通未经测量的帧率），普通种植仍成功；停止后 native tick622→656。临时目录已清理。
- 真实16B不足容量试验：拒绝写入原生 checkpoint，没有残留历史文件，host 停止会话、释放 lease；native tick22→54，原现场继续；临时目录清理。
- 实际 C++ 录制器保存的两份历史（tick61/76）随后由独立第2个真正 PCGL 游戏进程加载；两个 800×480 真实画面非空、像素 SHA 不同、原生 tick/阳光/波次/目标向日葵状态吻合。原 Live 在这一单独录制→预览试验中正常推进而非暂停；阶段41另有独立冻结、同一现场和单流 RNG 无污染证据。两项尚未连接为完整跨帧 AReplay 控件，不能计作原版全部播放兼容通过。
- 合成 transport 5组负测覆盖容量、索引/周期、无效原生 checksum/epoch/size、丢失 lease、参数边界及清理，全部通过。原版外部脚本没有执行。14固定源脚本的完整兼容数暂不变。
