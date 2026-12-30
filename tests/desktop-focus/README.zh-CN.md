# 桌面版切窗验收（发布版与测试版）

**默认行为：桌面游戏窗口仍可见时，切到其他窗口不会让战斗暂停，也不会打开暂停菜单。** 无须参数或环境开关。Space 手动暂停/恢复与 Esc 菜单保持不变。失焦后不向游戏转发其他应用的键鼠和文字；恢复焦点不是“恢复手动暂停”。游戏音量和系统策略不由这项改动调整。

隐藏或最小化窗口不要求后台继续刷新；Windows 使用当前游戏线程的窗口判定，Linux GL/Vulkan 查询对应 SDL 窗口的显示标志；无法识别时保守不推进。Android 切换应用/系统挂起与桌面失焦不同，保留平台后台语义。渲染标记仍接受真实激活状态，不强行开启后台插帧。逻辑刻率不是显示 FPS。

**外部策略：棋盘可以继续，失焦不向策略授予后台控制权。** 已提交但未到期的操作撤销，精确同步租约失效，失焦期间拒绝新的脚本操作并返回 `desktop-unfocused`；切回不重放遗留命令。严格脚本测试可能因此停止或需要另开一局，这不是游戏自动暂停。需要逐刻证据的长场，避免人为切走游戏或打开菜单。外部测试器自身如另设焦点保护，不能关闭保护或把中途终止算作通过。

## Linux Release 回归（第一方、独立测试存储）

1. 在独立检出目录用 .NET 10 分别构建普通 PCGL Release（含完整依赖）、私有 PCGL Release（`-p:PvzAvzPrivateCompat=true`）以及普通 PCVK Release。为每个独立 QA 目录准备自己已有的合法游戏资源 `Content/resources.xml`。不要用/覆盖发行安装目录或旧存档。
2. 对每个 GL 目录构建 `dotnet build tests/desktop-focus/FocusQa.csproj -c Release -p:GameDir=/绝对路径/GL目录 -o /独立临时探针目录`，只将 `FocusQa.dll` 复制到对应独立 QA 游戏目录。不要覆盖 Lawn.dll；不要将测试程序放入正式发行包。
3. 运行下列命令，输出目录必须不存在。各场使用新的测试存档、第一方设局、游戏音乐/音效 1%。`plain` 完全不接入外部控制；后二者会检验租约和订单取消。
```text
python tests/desktop-focus/verify_focus.py 普通GL目录 /绝对路径/dotnet 新输出1 plain
python tests/desktop-focus/verify_focus.py 普通GL目录 /绝对路径/dotnet 新输出2 ordinary
python tests/desktop-focus/verify_focus.py 私有GL目录 /绝对路径/dotnet 新输出3 private
```
4. Linux 离屏软件 OpenGL 上启动真实棋盘并新建第二个 SDL 窗口；记录窗口 ID、实际 SDL 键盘焦点、MonoGame IsActive、棋盘 tick、暂停位和对话框数。隐藏窗口、Space/Esc 原生游戏 UI 处理后再切窗对照。此测试不是操作系统桌面物理键盘或真实 GPU 显示器测试，不用来测屏显 FPS。
5. Windows 发包前以各渠道的实际包、独立存档运行：开一局，Alt+Tab 到第二个应用约 5 秒再切回，棋盘应有推进且无暂停弹窗；手动按 Space 后切出、切回应保持暂停；恢复后 Esc 仍能打开/关闭菜单。另验最小化/还原、关闭/正常保存、实际使用的渲染后端以及已有输入接管。没有某个平台实测就列“未测”，不能以编译或 Linux 结果替代。
