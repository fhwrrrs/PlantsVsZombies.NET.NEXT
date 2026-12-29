# 私有真实死亡清档 receipt 的限定历史正常档恢复（可信测试专用）

原版 SaveLoad 在死亡或非自然选卡退出会从早期正常档备份恢复。NEXT的正常死亡可能在 native GameOver 主菜单 EndLevel→KillBoard→ClearCompletedBoardSave 清除完成关卡的 normal/recovery/automatic 档。一般 native ring restore 要求正常文件已存在，这个安全条件不放宽。

- 私有PCGL编译，fixture先明确建立 fresh private root 和 native save ring，在profile绑定前再次显式 EnablePrivateLossRestoreForFixture；普通AI/原脚本不能启用。
- 只有真实native KillBoard清除完成档之分支，真实 scene ZombiesWon、BoardResult.Lost、当前真实mode/profile/boardSession，绑定已存在的隔离normal档且核验其实际SHA，才准备一次loss receipt。
- 在原生 ClearCompletedBoardSave **照旧执行之后**，读取实际 Probe 确认原正常档确实 Missing，并核验同Board/mode/profile以及固定路径、所有祖先无符号链接。这两个私有hook只观察，不执行删除；正常路径不改。
- receipt记录实际 native loss BoardSession/tick、真实normal文件消失前SHA、after=missing；短寿命的Board对象引用在实际清除后释放，长期receipt只留标量与内部绑定路径，不泄露路径。
- avz-debug-loss-save-ring 查看一次性receipt；restore RECEIPT SLOT HISTORY_SHA 只能真实主菜单无Board、无模态、同profile/模式绑定、历史条目与SHA匹配且目标仍真实Missing（非unreadable/非链接）。一般缺档restore仍拒绝。无需也不能提供路径、数据或外部目录。
- 仅在上述全部条件成立后，一次消费receipt，再走原生 BoardSaveStore.Write 创建正常档，读回SHA核验。重复、错误、未授权或已出现新正常档拒绝；失败写入结果不明仍保持消费状态并报告。恢复后旧sameBoard natural capture停止，不假装新Board身份连续。
- 不还原 recovery/automatic 文件、RNG/粒子/完整进程态，也不声明完整原版 SaveLoad；旧5组源码仍blocked。非恶意并发文件系统sandbox，限新隔离本地可信QA。

## QA
第一次预声明自然无防守样本在合法种植保存→实际Continue、合法铲除后，220秒观察未见真实死亡，保留超时；不能当成功。第二次同初始声明、自然随机不设置、无速度/草车/僵尸/波次修改，窗口900秒、每波实际roundstate记录。实际ZombiesWon后必须真实GameOverDialog17的Main Menu可见按钮、真实UI确认，禁止直接调用KillBoard/手动删档。验证native清档receipt、普通缺档仍拒绝、错误历史/槽/票据拒绝、一次合法历史restore及重复拒绝，真实Continue获得历史植物和可观察状态。结果以证据为准。
