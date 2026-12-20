# Optional desktop Vulkan backend

This is a separate build target. PCGL remains OpenGL and PCDX remains Direct3D;
Lawn_PCVK does not switch APIs automatically and does not change the game clock,
game rules, or save format. It uses MonoGame Native and explicit Vulkan runtimes,
pinned to 3.8.6.1. Vulkan loader/device/display requirements still apply.

Use the .NET 10 SDK to publish in its own directory:

```sh
dotnet publish Lawn_PCVK/Lawn_PCVK.csproj -c Release -r win-x64 --self-contained false -o out/pcvk-windows
dotnet publish Lawn_PCVK/Lawn_PCVK.csproj -c Release -r linux-x64 --self-contained false -o out/pcvk-linux
```

Copy your matching, unmodified **GL** `Content` directory alongside the game
(`Content/resources.xml` must exist; do not copy the DX content). No game
resources are supplied in this target. Run `Lawn.exe` (Windows) or `./Lawn`
(Linux) from that directory with the .NET 10 runtime installed. Do not copy
Vulkan binaries over an existing game directory.

For an isolated first run, put this in the Vulkan directory's `config.json`,
using your own separate absolute storage path (JSON backslashes need escaping):

```json
{"locale":"en","ironpython_enabled":false,"storage_path":"/absolute/path/to/separate-pcvk-saves"}
```

Use a language whose files exist in your Content pack. The desktop Vulkan
backend receives committed text through the MonoGame window; the old DesktopGL
IME rectangle/native SDL hooks are not used. Desktop composition UI behavior
depends on the platform; it should be checked on the target desktop.

Loose alpha textures are rendered into their final GPU texture on the game
graphics thread before resource publication. No same-frame render-target
readback is used for this conversion. Existing XNB loads, render ordering and
ordinary GL/DX code paths are retained. This does not change MonoGame's native
render-target readback implementation or add frame generation.
