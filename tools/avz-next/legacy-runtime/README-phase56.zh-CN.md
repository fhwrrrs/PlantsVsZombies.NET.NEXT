# AvZ1 历史脚本实时迁移原型（phase56）

固定 NEXT SDK 提交：388133ba7fa133666c867a6fb9bc5022e7b36dbb。上游样本来自公开官方 AsmVsZombies 固定提交 384bd5888128347ea32da456f20331ea695c2fae（GPL3），本交付不包含其源码或编译产物。只在独立研究目录对用户要求的六份历史脚本做编译、链接测试，不执行它们。

普通 AvZ1 220630 新接口、用法及验证边界参见 [ORDINARY-220630.zh-CN.md](ORDINARY-220630.zh-CN.md)。

## 验证范围

- 各样本以原始 SHA-256 精确锁定，由 convert_legacy.py 选择版本分支，仅逐物理行修改已有版本守卫、诊断语法、include 和入口名称；明确写入历史出怪规则宏（200710/200915/201226/210820/211212=true，220630=false）。既不冒充原版宏身份，也不吞掉下一行语句。独立 check_converter.py 复核每个非预处理普通源代码行，其余只允许显式 namespace 迁移和入口重命名。原始文件从不覆盖。
- 未知 SHA、错误版本、未选迁移模式和已存在输出均拒绝。200915 因真实动态 WaitUntil 与对象视图未完成，仍默认拒绝转换。
- C++20/C++23 严格编译与链接，并且默认不自动执行；实际原版脚本执行数为 0。
- 真实源码迁移不是原版 ABI：legacy_runtime.h 将旧 SetTime/Delay 注册游标映射到真正 AConnect(ATime)，每条调用捕获参数值；真实 callback 内转发动作，不使用陈旧全局时间游标；动态调用 SetTime/Delay 明确拒绝。在同 tick 按源码注册次序处理，不返回伪造对象或成功。
- 各炮/冰/修补器实例拥有 RAII shared_ptr 管理状态，回调持有特定对象，不借用悬空 this。屋顶炮、炮列表/修复、Coffee、Ice3、普通种植铲除都转发真实 SDK 操作。旧卡片浮点列按历史四舍五入到合法格，不改变炮击浮点目标。
- 200710 只支持已核实的10个历史字符串卡名，以真实选卡枚举解析，未审计名称/未声明卡槽明确拒绝；修补阈值、暂停自动储冰按原版时间队列注册。
- phase56 私有 exact-roster 已在上级任务原生隔离场景验证，转换器根据真实历史版本传 preserveFlagBungees 布尔值。必须单独明确用户授权、测试档、private exact-roster startup，普通游戏/AI/通用CLI不打开。自然 roster port 仅作为220630显式非等价备选。
- 关闭键支持已由上级任务原生测试：C 与另一键同 tick 时，C 先于新动作、等待已提交动作终态 ACK、仅一 worker、游戏继续，无重复启动。菜单界面关闭键仍不支持；本转换器要求对200710/210820/211212另行明确接受战斗内关闭迁移，不能将其计为原版完整语义。
- 所有历史样本整局实机、原版精确负时间 lead、自然关卡/跨轮所有组合尚未验证。当前不宣称完全 AvZ1 兼容。

## 使用

由用户提供具有上述固定 SHA 的脚本。默认只报告，不生成：

    python convert_legacy.py /path/to/source.cpp

明确接受未完整执行验证的独立本地迁移后：

    python convert_legacy.py /path/to/source.cpp --output /new/port.cpp --accept-unverified-port --accept-private-exact-roster-port --accept-fight-close-port

其中最后一个选项仅影响带 OpenMultipleEffective 的历史样本；它不允许菜单取消。如果接受的是220630自然出怪迁移，不代表原版固定出怪：改用 --accept-natural-roster-port。

输出 JSON 会列精确的编译定义、原始/转换后 SHA 和未验证边界。用 phase56 C++20/23 编译 v2rt/entry.cpp 和转换副本，包含本目录和SDK include；定义必须来自上述 JSON。不要自动运行下载脚本。若要实际运行，应由用户或审计人员确认其源代码和对应私有原生场景配置。此处不提供任何第三方源文件、二进制或存档。

## 证据文件

- compile-audit-phase56.json：六份两种标准的编译/link结果；源代码未运行。
- corrected-v1-guard-audit.json：修复守卫跨行问题后，旧静态 v1 的24次重测，替代先前历史审计数字。
- converter-evidence.json：普通行保真与拒绝负测。
- self-fixture-evidence.json / key-fixture-evidence.json / cancel-evidence.json / roster-fixture-evidence.json：自编协议/声明夹具，不是原版完整实机。
- phase54-close-cancel.patch：单独贡献的显式关闭键协议增量，已由上级在phase56集成并原生验证，不需要再向phase56重复应用。

## 阶段58 集成说明
正式集成保留本目录独立于旧 C++17 静态计划编译器和 v2rt；本兼容层使用 C++20/23 实时注册。历史源码保留原字节，转换器固定SHA并逐普通代码行复查，仅允许历史版本分支选择、入口重命名和明确添加适配头/命名空间。此处5/6严格链接证据不是原脚本运行或整局完成；动态200915仍需独立结构迁移与验证，未知版本/未知源码拒绝输出。`compile_phase56_audit.py` 的外部样本输入来自用户明确授权的本地固定版本目录，需显式 `PVZ_LEGACY_SAMPLE_ROOT`，生成目录仅供本地编译且不应分发第三方源码。
