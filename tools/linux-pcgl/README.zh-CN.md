# Linux x86-64 原生构建（PCGL）

此处构建本仓库的 MonoGame DesktopGL 版本，不需 Wine，也不会打包专有游戏素材。Windows、Android 既有项目和打包入口未替换。

1. 准备 Linux x86-64（glibc）、Bash、.NET **10 SDK**、可访问 NuGet 的网络。建议用无 `Lawn_PCGL/Content` 的干净工作副本；构建脚本不移动或删除已有素材。
2. 在仓库根目录运行 `./tools/linux-pcgl/build.sh "$HOME/pvznet-linux"`。参数必须是仓库外尚不存在的路径，其父目录须存在。构建使用锁定的 NuGet 依赖；日志和中间文件在指定目录内。
3. 将自己合法取得、匹配本版本 PCGL 的 `Content/` 放到生成的 `$HOME/pvznet-linux/publish/`，保留文件名大小写。原版 Windows 游戏的 `main.pak` 不能代替。启动前至少应有 `Content/fonts/Arial.xnb` 和 `Content/resources.xml`，此预检不保证素材完整。
4. 在有 OpenGL 和显示环境的 Linux 桌面运行 `"$HOME/pvznet-linux/publish/run-linux.sh"`。需要 .NET 10 x64 Runtime；不需要 sudo。默认玩家数据在可执行文件旁的 `docs/userdata/`。先备份，避免把唯一的存档直接放入测试目录。

Linux 保留本地 IronPython 模组，但不启动网络交互脚本控制台；这不是玩法变化，且仅作用于 Linux。其他改动限于源码引用大小写、Linux 符号路径和平台专用离线玩家接口。没有改玩法和存档序列化逻辑。

[存档转换器与边界](../pvz-save-converter/README.zh-CN.md)另有说明。通过 Linux 构建和存档读取器测试，不代表图形、音频及关卡续玩已验证。
