# 显式私有原生正常档存档环（最小菜单可行性，不是原版 SaveLoad 兼容）

专用 PCGL 构建 `-p:PvzAvzPrivateCompat=true` 才编入新功能。先通过已有 private AvZ 专用入口建立全新隔离储存目录，再由本地可信 QA 驱动显式调用 `EnablePrivateNativeSaveRingForFixture(mode)`；普通启动、普通AI、未显式启用的私有模式均不开放。当前没有 C++脚本包装/自动开启键。

仅在原生主菜单无活动 Board、无模态、非私有状态篡改/冻结/失效时可操作。五内存槽 0–4，每槽最多4MiB，模式固定为五种原生生存无尽之一，profile 固定于第一次成功捕获。仅访问原生 `BoardSaveStore` 正常档、固定实际文件名，目录必须位于启动时全新隔离根内，任何祖先/目标符号链接拒绝。该约束并非可防护恶意本机文件系统并发竞争的通用sandbox。

- `avz-debug-save-ring`：查看当前支持的最小菜单能力。
- `avz-debug-save-ring capture SLOT`：读取实际正常档，捕获字节及 SHA256。
- `avz-debug-save-ring restore SLOT SAVED_SHA CURRENT_SHA`：验证历史条目、当前正常档哈希与绑定身份，原生原子替换正常档，读回哈希复核；失败若写入结果不确定，禁用本次 ring，不隐瞒。
- 不能指定任意文件路径、不能修改恢复档/自动档、不能直接活跃 Board 回滚；不重启进程时只应在可信隔离本机 QA 操作。

## 五组原版源码迁移仍禁止

固定原版源码 b964abcc83fffcaa55334a3253abb6781b02772f：alterit、artificialabyss、pokey8、shallow_dream、jing_dian_2 的十条真实旧文件复制只可精确pin编译审计，不允许生成运行版。source_map 报告只列候选语义计划，无代码降低、无旧路径迁移许可。

- `AOnBeforeScript` 原版 hook 位于 `src/avz_script.cpp:36–50`，MainObject 初始化后、AScript前，可在选卡阶段。旧捕获作用是取上一轮既有正常档，不必位于主菜单。
- `AOnExitFight` 位于 52–67（165 异常路径也可触发），包括自然选卡、失败或主动退出，不能统一在任何退出执行。
- 三组 alterit/artificial/jing 的回退判断是非 LEVEL_INTRO（artificial 另有达标终止条件），且明确 no-save 请求；两组 pokey/shallow 只在 isNeedSL 为真时回退，默认退菜单存档。
- flagCnt 每轮+2，rollback减10（部分 clamp 至0）；shallow 初始-2 的 C++负余数不是正模（-2与8旧键不同），pokey 初始2020且 usedSLCnt=20，必须真实核验，禁止把所有历史旧键静默压缩到五槽。五槽API只证明最小可行性。
- 旧代码持久全局/静态值跨 ASetReloadMode 多次注入运行，NEXT 当前 fresh worker 生命周期不同，至少需要受审计的 scalar schema、跨 worker ACK 和原版回调顺序验证。未知状态不默认映射。

## 后续 checkpoint（勿称已完成）

NEXT Board.cs:7635–38 的自然无尽轮次倒数1调用 TryToSaveGame，是可研究的捕获点；必须验证真实 normal save 写成功、native round/wave/slot identity及内容，绝不把普通时点的手动存档充当轮末存档。之后同时验证原样自然轮正常继续、同board选卡、5轮完整滚动、早期无槽失败、负余数初始边界。回滚需要跨 worker 保存明确脚本标量并延迟到真实菜单无board、原生 Continue 打开前，不允许无声改变“是否保存”的语义。原版死亡/非intro回调顺序、随机流、未序列化粒子/进程状态仍不等价；本API仅恢复原生正常存档字节与可验证的加载状态。
