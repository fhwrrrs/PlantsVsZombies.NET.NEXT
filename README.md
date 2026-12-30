# PlantsVsZombies.net

[AvZ C++ 中文快速入门：转换、编译、运行与验收](tools/avz-next/QUICKSTART.zh-CN.md)

[→English Version←](./README.en.md)

[中文Wiki](https://github.com/Mewnojs/PlantsVsZombies.NET/wiki)

**实验分支：** [本机键控 API、Python 示例与验证方法](tools/machine-control/README.md)（默认关闭）

#### 介绍
C#写就的植物大战僵尸手机版，现移植至PC端并作为开源项目提交

#### 项目结构
整个项目由**Lawn**、**Sexy**与**Sexy.TodLib**三个模块组成：
**Lawn**包含一些关于游戏机制的逻辑代码以及枚举值等；
**Sexy主库**内含各种资源的管理器与基本的UI组件，并负责实现多媒体支持、输入处理与文件解析；
**Sexy.TodLib**则负责各种渲染工作，包括动画、粒子、过渡曲线等。
**LawnModExtension**是一个新模块，为游戏提供使用IronPython3修改的支持。

#### 安装教程

**正式发行包（推荐）**：从 [Releases](https://github.com/fhwrrrs/PlantsVsZombies.NET.NEXT/releases) 下载对应平台的 Vulkan 版本。发行包不包含原作游戏资源或存档；请使用自己合法拥有的、与 PvZ.NET GL 版兼容的资源。

- Windows/Linux：解压完整发行包，将 `Content` 文件夹放在 `Lawn.exe` / `Lawn` 旁（应存在 `Content/resources.xml`），再启动程序。无需编译或另行安装 .NET。详见包内 `PLAY.txt`。
- Android ARM64：下载未签名 APK，先自行签名再通过标准 Android 安装流程安装。将兼容的 `Content` 放到应用专属外部目录，或首次打开时选择含根目录 `Content/` 的 ZIP；资源有效后直接进入游戏。见 [Android Vulkan 安装说明](Lawn_AndroidVK.Host/README.md)。
- 可选超分/插帧依赖兼容硬件与合法获取的官方运行库；不支持的功能不会显示。不包含 DLSS 5。

桌面发布版和测试版默认切窗不停局；手动暂停及外部脚本接管保护不变。详见[切窗行为和验收](tests/desktop-focus/README.zh-CN.md)。

**从源码构建**：

1.  使用VS2026，.NET SDK 10打开项目的slnx文件;
2.	将资源文件包（请见[联系方式](####联系方式)）解压至资源目录下;
	- PCDX/PCGL版本：解压至`Lawn_PCGL/Content`或`Lawn_PCDX/Content`
	- Android版本：解压至`Lawn_Android/Assets/Content`
3.	(可选)下载Content中文包并覆盖在资源目录下以获得中文支持;
4.	编译主程序;
5.	开始调试或运行。

#### Linux 与存档工具

- [Linux x86-64 原生 PCGL 构建](tools/linux-pcgl/README.zh-CN.md)
- [原版 PC 与 PvZ.NET 玩家档转换器](tools/pvz-save-converter/README.zh-CN.md)（不转换局内快照）

#### 注意事项

1.  这是一个早期版本，有许多不稳定的地方，还请劳烦多多在issue中汇报问题
2.  存档文件目前存放在 `程序目录\docs\userdata` 位置 (从 v0.13.1 开始)

#### 修改游戏
你可以通过两种方法修改，其中各有优劣：
1. Fork本仓库并直接修改源代码或资源文件，发布修改后的版本；
2. 制作IronPython3脚本修改游戏，这种方法不需要修改源代码，而且可以兼容不同版本，但修改的内容有限，且需要对Hook技术有一定的了解。
(Android对于IronPython3脚本的修改支持暂时废弃)
对于第二种方法，可以参考Wiki里的LawnMod API文档中的示例。脚本文件放在 `程序目录\mods` 下，打开游戏即可启用。

#### 联系方式

- 移植作者：2508大帝
- 项目交流群：884792079
- Discord Link：[discord.gg/uXz6g6Adnm](https://discord.gg/uXz6g6Adnm)

### 可选 Vulkan 后端

OpenGL 和 Direct3D 的原入口与默认构建不变。另有 [Windows / Linux 桌面 Vulkan](Lawn_PCVK/README.md) 和 [Android ARM64 Vulkan](Lawn_AndroidVK.Host/README.md) 两个独立构建目标。它们不附带游戏资源；Android Vulkan 的应用 ID 和存档目录独立，不会替换现有 Android 版。
