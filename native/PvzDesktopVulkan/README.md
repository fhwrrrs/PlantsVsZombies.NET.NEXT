# Optional Windows x64 Vulkan runtime

The ordinary MonoGame NuGet runtime remains the default and works without optional graphics SDKs. This directory contains the source of the Windows Vulkan runtime implementing DLSS 4.5 SR (M preset), FSR 3.1.6 SR, XeSS 3.0.2 SR, DLSS FG and FSR 3.1.6 FG (3.1.7 swapchain proxy). The complete derived MGG_Hybrid.cpp, including its modifications, is distributed in source form under the Microsoft Public License in LICENSE-MonoGame.txt, not under the game's custom license. No vendor SDK headers, proprietary binaries, models or authentication materials are included.

Build using independently acquired official SDK headers with build-windows-vulkan.sh. This script expects the exact upstream MonoGame source at commit 76ed1c24f7dbe91421023c553978fa723548b22a, populated native dependencies and prebuilt SDL2/FAudio static libraries from that source, LLVM-MinGW, and the official Streamline 2.14.16, XeSS 3.0.2 and FidelityFX SDK 2.4.0 header directories. On a case-sensitive MinGW system, NVIDIA's Windows include spelling Softpub.h may require a case-compatibility include alias pointing at the installed SDK's softpub.h. The optional EXTRA_INCLUDE variable supports this.

Keep the official vendor runtime components in the application directory (libxess.dll, amd_fidelityfx_upscaler_vk.dll, amd_fidelityfx_framegeneration_vk.dll) or in the adjacent application's DLSS45 directory for the corresponding Streamline plugins and NGX runtime. Do not download arbitrary third-party DLLs. Game releases must comply with each SDK's redistribution terms and need not distribute these optional dependencies. The custom native DLL should first be tested in an isolated copy, never directly over a running game.

The default build output is the ignored repository path artifacts/desktop-vulkan/win-x64/mgruntime.dll. Supply OUTPUT_DLL to build elsewhere. The renderer starts with raw Vulkan presentation and only changes WSI owner when an enabled graphics option requires it; startup capability bits represent device/SDK negotiation and context preflight, never generated frame or displayed FPS. Missing runtime files do not themselves constitute an error.

## Maintainer build and deployment

1. Check out MonoGame at the commit above; initialize its native dependencies and build its Windows x64 SDL2 and FAudio static libraries. Use compatible LLVM-MinGW x64/UCRT libraries throughout. Keep the SDKs outside this repository.
2. Point these variables at your own installations. This is a cross-build example; placeholders are absolute paths, not downloadable runtime files:

   ```sh
   export MONOGAME_SOURCE=/path/to/MonoGame
   export MINGW_CXX=/path/to/llvm-mingw/bin/x86_64-w64-mingw32-clang++
   export SDL2_STATIC=/path/to/windows-x64/libSDL2.a
   export FAUDIO_STATIC=/path/to/windows-x64/libFAudio.a
   export STREAMLINE_INCLUDE=/path/to/Streamline/include
   export XESS_INCLUDE=/path/to/XeSS/inc
   export FIDELITYFX_KIT=/path/to/FidelityFX-SDK/Kits/FidelityFX
   bash native/PvzDesktopVulkan/build-windows-vulkan.sh
   dotnet publish Lawn_PCVK/Lawn_PCVK.csproj -c Release -r win-x64 --self-contained false -o out/win-vulkan
   ```

3. Use official **release** runtimes under their applicable terms. Do not copy debug plugins, driver files, archives, or an entire SDK tree into the repo. The optional distribution layout, relative to the application's `Lawn.exe`, is:

   | Option | Official runtime files in the tested layout | Additional requirements |
   | --- | --- | --- |
   | DLSS 4.5 M SR | `DLSS45/sl.interposer.dll`, `sl.common.dll`, `sl.dlss.dll`, `nvngx_dlss.dll` (all four in `DLSS45/`) | Selected adapter supported by Streamline/NGX, Vulkan device extensions/features, matching NGX 310.9.16, SDK accepts the input/output size. |
   | DLSS 2× FG | Same official Streamline runtime directory, plus `sl.dlss_g.dll`, `nvngx_dlssg.dll`, `sl.reflex.dll`, `sl.pcl.dll`, `NvLowLatencyVk.dll` | DLSS-G and companion support on this adapter/driver, compatible presentation mode, size, and valid motion input. Enabling SR in the menu is **not** required. |
   | FSR 3.1.6 SR | `amd_fidelityfx_upscaler_vk.dll` beside the executable | Provider, device, formats and context pass. No FSR FG library required. |
   | FSR 2× FG | `amd_fidelityfx_framegeneration_vk.dll` beside the executable | SDK 3.1.6 generator and 3.1.7 swapchain provider; real queues, surface format/usage and valid scene data. An FG swapchain is requested **only** when this option is enabled. |
   | XeSS 3.0.2 SR | `libxess.dll` beside the executable | SDK-reported Vulkan requirements and XeSS context initialization succeed on the selected adapter. This is SR, not XeSS FG. |

   Engine-owned compiled shaders go in `Graphics/` and are copied by publish. Game content is separate. With only stock MonoGame or no supported vendor provider, the game uses ordinary native rendering and hides these options. The source tree and normal CI do not download, commit, or imply permission to redistribute vendor binaries. Linux/Android/OpenGL/Direct3D are not vendor-effect targets of this implementation.

4. Run the published `Lawn.exe`; use Options in the main menu (not the pause dialog). Controls cycle only among supported, compatible choices. If a current frame cannot supply trustworthy motion or compose the HUD correctly, the renderer uses the original image for that frame, not a claimed generated frame. SDK submission counts and real displayed FPS are different measures.
