# 私有明确确认的无存档退出（仅可信隔离fixture）

原版 ABackToMain(false) 表达不存档退菜单；普通 NEXT Dialog22 Yes 永远实际 TrySaveManually 后 DoBackToMain，不能将先保存再恢复冒充不存档。此功能未开放原版脚本自动退出，不改五固定源组的默认阻塞。

只有 private PCGL 编译、已有 private AvZ fresh root 与 native ring、可信fixture开机显式 EnablePrivateNoSaveExitForFixture 才可使用。不允许普通AI或原脚本开启；普通Release不编入命令。
- 私有 avz-debug-no-save-exit 查看挂起ticket和原生确认回执。
- 请求 avz-debug-no-save-exit request CURRENT_SHA 只接受当前真实正常档SHA与已捕获真实同mode/profile历史条目一致、合法活跃Board、未暂停、无已有modal、无held/pending原生操作、无状态篡改、无正常恢复选择、无level结束/换轮。
- 新的原生Dialog61清晰显示 PRIVATE QA: UNSAVED LEAVE，说明当前Board改动不保存、原正常档保持；按钮 DISCARD AND LEAVE/CANCEL。stdio不支持确认，不接受任意路径，不重用普通Dialog22。
- 真实原生按钮事件消耗一次ticket；必须仍为同亲和BoardSession、真正当前同dialog、同档身份，实际原正常档SHA不变。Cancel只关闭弹窗、原生恢复焦点，不回滚或重新加载Board；其receipt只描述取消、expected hash，不虚称已恢复。
- Yes设置原生 BoardResult.Quit 并进入真实 DoBackToMain 生命周期（停止音乐、关闭模型对话框、普通profile配置维护、正常释放Board/显示菜单）。不调用TrySaveManually、不写回旧存档；退出后实际读取正常文件验证SHA与无Board/菜单，不能核实则明确失败且poison本次私有功能，仍能查看失败receipt。成功后停止旧sameBoard自然capture序列，不谎称重进后身份连续。
- 本功能只确保当前 Board 正常存档不写，不承诺所有玩家profile配置均不更新，也不是原版完整退出脚本回调/内存/RNG等价。绑定的新隔离profile绝非真实用户档。

测试：实际种植合法ACK，普通Save+Leave生成正常档A；真实Continue→铲除合法ACK，私有真实Cancel后仍观察到活跃Board已铲除。再请求真正DISCARD AND LEAVE，正常菜单无Board且正常文件内容/字节SHA/文件inode/mtime完全不变；重新进入真实Continue，原历史太阳花、tick/sun/wave/round相同。未授权私有模式、菜单请求、错误SHA、伪确认stdio、重复挂起均拒绝。没有实际原作者脚本执行；旧5组SaveLoad仍blocked。
