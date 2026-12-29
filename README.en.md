# PlantsVsZombies.net

[中文版本](./README.md)

[Wiki(Chinese)](https://github.com/Mewnojs/PlantsVsZombies.NET/wiki)

#### Description
An open-source cross-platform Plants Vs. Zombies project, written in C#, originated from codes in Windows Phone edition.

#### Project Structure
The whole project comprises of three parts, which are *Lawn*, *Sexy*, and *Sexy.TodLib*.
**Lawn** contains the very mechanic of the game system, including picking and spawning zombies, setting on the shooter plants, etc.
**Sexy** works as the intermediate layer between the top-level of the game and XNA framework, providing several managers which help to control multimedia resources, and basic UI widgets.
**Sexy.TodLib** controls of the rendering of graphic FXs.
**LawnModExtension** is a new module that provides modding support for the game using IronPython3.

#### Installation

**Ready-to-play release packages (recommended)**: download the Vulkan build for your platform from [Releases](https://github.com/fhwrrrs/PlantsVsZombies.NET.NEXT/releases). No original game content or player saves are distributed; supply your own lawfully obtained, matching PvZ.NET GL content.

- Windows/Linux: extract the entire archive, place the `Content` folder beside `Lawn.exe` / `Lawn` (including `Content/resources.xml`), and launch. No compilation or separate .NET installation is required. See the included `PLAY.txt`.
- Android ARM64: sign the unsigned APK yourself and install it using Android's standard installation procedure. Place matching `Content` in the application's app-specific directory, or select a ZIP containing a root `Content/` folder on first launch. The game opens directly when valid resources are available. See the [Android Vulkan installation guide](Lawn_AndroidVK.Host/README.md).
- Optional super resolution/frame generation requires compatible hardware and lawfully obtained official runtime files. Unsupported features are hidden. DLSS 5 is not included.

**Building from source**:

1.  Clone into local, use VS2026 with .NET SDK 10 to open the slnx file;
2.	Extract game contents (not included in this repo, see [contacts](####Contacts)) into the content directory;
	- For PCDX/PCGL version: extract into `Lawn_PCGL/Content` or `Lawn_PCDX/Content`
	- For Android version: extract into `Lawn_Android/Assets/Content`
3.  (Optional) Download the Chinese content pack and overwrite the content directory to get Chinese support;
4.	Choose a startup project (the version you have chosen) and compile the main program;
4.	Enjoy!

#### Linux and save tools

- [Native Linux x86-64 PCGL build](tools/linux-pcgl/README.zh-CN.md)
- [Classic PC ↔ PvZ.NET player profile converter](tools/pvz-save-converter/README.zh-CN.md) (no in-progress board snapshots)

#### Notice

1.  This is an early yet unstable version of the project, things may have broken. If so, please report them as issues, which is very important for me. Thanks to all guys who contribute codes and report bugs to this project!
2.	Save files are in `.\docs\userdata` (this had changed since v0.13.1)

#### Modding
There are two ways to mod the game, each has its own pros and cons:
1. Fork this repo and modify the source code or resources directly, then publish your own version;
2. Make IronPython3 scripts to modify the game. This method doesn't require modifying the source code, and is compatible with different versions of PvZ (derived from this project), but the content you can modify is limited, and you need to have a certain understanding of Hooking techniques.
(Android support for IronPython3 scripts are unavailable for now)
1. For the second method, you can refer to the examples in the LawnMod API document in the Wiki. The script files are placed in `.\mods\`, and the game will load them automatically when it starts.


#### Contacts

- Ported by: MnJS (aka. 2508)
- QQ Group: 884792079
- Discord Link: [discord.gg/uXz6g6Adnm](https://discord.gg/uXz6g6Adnm)

### Optional Vulkan backends

The original OpenGL and Direct3D projects remain the default. [Windows / Linux desktop Vulkan](Lawn_PCVK/README.md) and [Android ARM64 Vulkan](Lawn_AndroidVK.Host/README.md) are separate build targets. They do not include game Content. Android Vulkan uses a separate application ID and save directory.
