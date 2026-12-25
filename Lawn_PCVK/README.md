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
ordinary GL/DX code paths are retained. The stock MonoGame runtime does not add frame generation.


## Optional Windows x64 super resolution and frame generation

The custom native runtime in [native/PvzDesktopVulkan](../native/PvzDesktopVulkan)
adds DLSS 4.5 (Preset M), FSR 3.1.6 and XeSS 3.0.2 super resolution,
and DLSS / FSR 2× frame generation. The Windows build above uses the stock runtime if the optional native artifact
is absent; the Linux build always uses the stock runtime. Stock builds have no
vendor controls and stay native.
Android, OpenGL and Direct3D remain separate targets.

After building the optional native runtime using its documented SDK versions,
publish an isolated Windows x64 game directory from the same revision:

```sh
dotnet publish Lawn_PCVK/Lawn_PCVK.csproj -c Release -r win-x64 --self-contained false -p:PvzWindowsVulkanRuntime=/absolute/path/to/mgruntime.dll -o out/pcvk-windows-graphics
```

The usual Windows publish command also automatically picks up an existing
`artifacts/desktop-vulkan/win-x64/mgruntime.dll` produced by the optional native
build. The explicit property above can select another build of that same ABI.
To publish intentionally with stock MonoGame, keep the optional artifact absent.
The property replaces the Windows x64 native runtime only. It does not include
vendor SDK libraries; obtain the required official runtime files under their
respective distribution terms and place them as described by the native runtime
README. No SDK binary is required for the stock build. Check the resulting
`mgruntime.dll` against the runtime you built instead of mixing DLL versions.

In Options at the main menu, supported SR and FG choices are independent and
cycle through OFF and compatible supported providers. Device and SDK support
determines which choices are visible. Unsupported saved preferences fall back
safely. Cross-provider switches rebuild presentation ownership in the same
process before play; they never require a new save or restart. During gameplay,
a scene with unverified motion, composition or SDK output falls back to its
ordinary captured image. Generated frames are visual only and do not increase
simulation ticks or change game rules. Wide background extension needs proven
opaque source coverage; it preserves the original playfield and may have
letterboxing when that coverage is unavailable.
