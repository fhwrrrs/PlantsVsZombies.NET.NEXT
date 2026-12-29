# 固定历史 Reisen：仅 default / DEMO 编译审计

仅接受完整历史单源组（官方 `b964abcc83fffcaa55334a3253abb6781b02772f`，`reisen__fe_24.cpp` SHA256 `3828c22fd953ebd8bcc2625cc68b1e61c6a1c0c244270fbb68d06d958aa4f00d`）。不适用于其他版本、附加 C++ 文件或修改过的源码。

```
python tools/avz-next/v2rt/source_map.py ORIGINAL_DIR \
  --adapt-observations --private-compat-observations --private-reisen-scenario \
  --private-maid-debug --reisen-default-demo-only --write-partial --out NEW_AUDIT_DIR
```

输出仍明确是 `requires-review`，返回码 2：仅供隔离审计，不能宣称可运行或发行。原输入不改；仍须单独授权既有私有场景、真实出怪条件、女仆调试及 DEMO 波长等。仅在固定文件的 inactive `#ifdef TEST` 中，将已有的 `ABackToMain(false)` 阻塞诊断标为 review-required（保留原调用和原风险说明）。不删除该分支，不改活跃玩法。入口和每个原 TEST 条件前的明确 `#error` 拒绝任何已定义 TEST 宏，包括 `TEST=0`、同时定义 DEMO，或编译器预包含头文件定义 TEST。普通映射和未经此选项的原阻塞保持不变。

原 TEST 的死亡自动重进、跨 worker 退出/读档计数、实际重入后 UI 判定尚不能等价；不得通过 `#undef TEST`、静默删代码或伪造成功绕过。默认/DEMO 编译存在也不是策略通关证明。

`tests/machine-control/AvZ2SourceMap/reisen_gate.py` 读取合法固定参考 ZIP 的原始源码，对两种模式的预处理结果逐字比较，并仅执行严格 C++20/23 编译/链接（不运行第三方结果），验证误设 TEST 硬拒绝及错源上下文拒绝。该测试不需要、也不读取原版存档。
