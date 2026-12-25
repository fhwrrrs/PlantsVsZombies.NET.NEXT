#!/usr/bin/env bash
# Optional Windows desktop renderer, cross-compiled with LLVM MinGW.
# Existing stock NuGet desktop/Linux/Android builds need none of these dependencies.
set -euo pipefail
source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
: "${MONOGAME_SOURCE:?MonoGame checkout with populated dependencies}"
: "${STREAMLINE_INCLUDE:?Official Streamline v2.14.16 include directory}"
: "${XESS_INCLUDE:?Official XeSS SDK 3.0.2 inc directory}"
: "${FIDELITYFX_KIT:?Official FidelityFX SDK 2.4.0 Kits/FidelityFX directory}"
: "${MINGW_CXX:?Path to LLVM MinGW x86_64-w64-mingw32-clang++}"
: "${SDL2_STATIC:?Existing static SDL2 import from MonoGame dependency build}"
: "${FAUDIO_STATIC:?Existing static FAudio dependency build}"
OUTPUT_DLL="${OUTPUT_DLL:-$(cd -- "$source_dir/../.." && pwd)/artifacts/desktop-vulkan/win-x64/mgruntime.dll}"
mkdir -p -- "$(dirname -- "$OUTPUT_DLL")"
for file in "$SDL2_STATIC" "$FAUDIO_STATIC"; do test -f "$file"; done
expected=76ed1c24f7dbe91421023c553978fa723548b22a
test "$(git -C "$MONOGAME_SOURCE" rev-parse HEAD)" = "$expected" || { echo "MonoGame source must match $expected" >&2; exit 1; }
cd "$MONOGAME_SOURCE/native/monogame"
args=(-std=c++17 -D_WIN32_WINNT=0x0A00 -DNTDDI_VERSION=0x0A000000 -DNDEBUG -DDLL_EXPORT -DMG_SDL2 -DMG_VULKAN -DMG_FAUDIO -DPVZ_XESS3_STUDY -DPVZ_FSR31_PROXY_STUDY -DPVZ_FSR31_SR_STUDY -D_USE_MATH_DEFINES -DVK_USE_PLATFORM_WIN32_KHR -Wno-nullability-completeness -Wno-nullability-extension -Iinclude -Ivulkan -I../../external/stb -Iexternal/volk -Iexternal/vma/include -Iexternal/vulkan-headers/include -Iexternal/sdl2/sdl/include -Iexternal/faudio/include -I"$XESS_INCLUDE" -I"$STREAMLINE_INCLUDE" -I"$FIDELITYFX_KIT/api/include" -I"$FIDELITYFX_KIT/framegeneration/include" -I"$FIDELITYFX_KIT/upscalers/include")
if [[ -n "${EXTRA_INCLUDE:-}" ]]; then args+=(-I"$EXTRA_INCLUDE"); fi
"$MINGW_CXX" "${args[@]}" -O2 -shared -static common/*.cpp sdl/*.cpp faudio/*.cpp "$source_dir/MGG_Hybrid.cpp" "$SDL2_STATIC" "$FAUDIO_STATIC" -lwinmm -limm32 -luser32 -lgdi32 -ladvapi32 -lsetupapi -lole32 -loleaut32 -lversion -lshell32 -luuid -lws2_32 -ldinput8 -ldxguid -lmingw32 -o "$OUTPUT_DLL"
