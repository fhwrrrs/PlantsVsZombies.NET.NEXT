#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
: "${PVZ_VK_DEPS:?directory containing pinned source trees (see README.md)}"
: "${ANDROID_NDK_HOME:?root of Android NDK r30}"
: "${PVZ_VK_OUT:?output directory, not part of the source checkout}"
deps=$(realpath "$PVZ_VK_DEPS")
mkdir -p "$PVZ_VK_OUT"
out=$(realpath "$PVZ_VK_OUT")
[[ $(sed -n 's/^Pkg.Revision *= *//p' "$ANDROID_NDK_HOME/source.properties") == 30.* ]] || { echo "NDK r30 required" >&2; exit 1; }
bin="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin"
c="$bin/aarch64-linux-android29-clang"
cpp="$c++"
m="$deps/upstream/native/monogame"
sdl="$deps/SDL2-2.32.10"
obj="$out/obj"; lib="$out/lib/arm64-v8a"
mkdir -p "$obj" "$lib"
if [[ -n ${PVZ_VK_VERIFIED_SDL_SO:-} ]]; then
    cp -- "$PVZ_VK_VERIFIED_SDL_SO" "$lib/libSDL2.so"
else
    mkdir -p "$out/sdl"
    printf 'include %s/Android.mk\n' "$sdl" > "$out/sdl/Android.mk"
    "$ANDROID_NDK_HOME/ndk-build" -C "$out/sdl" -j"${PVZ_VK_JOBS:-2}" NDK_PROJECT_PATH="$out/sdl" \
        APP_BUILD_SCRIPT="$out/sdl/Android.mk" APP_ABI=arm64-v8a APP_PLATFORM=android-29 \
        APP_OPTIM=release APP_STL=c++_static 'APP_LDFLAGS=-Wl,-z,max-page-size=16384' APP_MODULES=SDL2
    cp -- "$out/sdl/libs/arm64-v8a/libSDL2.so" "$lib/libSDL2.so"
fi
includes=(-I"$sdl/include" -I"$deps/faudio/include" -I"$m/include" -I"$m/vulkan" -I"$deps/stb" -I"$deps/volk" -I"$deps/headers/include" -I"$deps/vma/include" -I"$root")
patch --batch --fuzz=0 -o "$out/MGG_Vulkan.cpp" "$m/vulkan/MGG_Vulkan.cpp" "$root/monogame-vulkan-android.patch"
flags=(-fPIC -O2 -DNDEBUG); defs=(-std=c++17 -DDLL_EXPORT -DMG_SDL2 -DMG_VULKAN -DMG_FAUDIO)
objs=()
for src in "$m"/common/*.cpp "$m"/sdl/MGP_sdl.cpp "$m"/faudio/MGA_faudio.cpp "$deps"/faudio/src/*.c "$out/MGG_Vulkan.cpp"; do
    target="$obj/$(basename "$src").o"
    if [[ $src == *.cpp ]]; then "$cpp" "${flags[@]}" "${defs[@]}" "${includes[@]}" -c "$src" -o "$target"
    else "$c" "${flags[@]}" -std=gnu11 -DFAUDIO_DISABLE_DEBUGCONFIGURATION "${includes[@]}" -c "$src" -o "$target"
    fi
    objs+=("$target")
done
"$cpp" -shared -static-libstdc++ -Wl,-soname,libmgruntime.so,-z,max-page-size=16384,--no-undefined "${objs[@]}" \
    -L"$lib" -lSDL2 -llog -landroid -ldl -o "$lib/libmgruntime.so"
"$cpp" -shared -static-libstdc++ -Wall -Wextra -Werror "${flags[@]}" -std=c++17 -I"$sdl/include" \
    "$root/managed-host.cpp" -Wl,-soname,libpvzvkmanagedhost.so,-z,max-page-size=16384,--no-undefined \
    -L"$lib" -lSDL2 -lmgruntime -llog -o "$lib/libpvzvkmanagedhost.so"
for binary in "$lib"/*.so; do
    "$bin/llvm-readelf" -h -d -l "$binary"
    "$bin/llvm-nm" -D --defined-only "$binary" > "$out/$(basename "$binary").exports"
done
grep -Eq ' T Java_net_pvznext_lawnvk_SdlGameActivity_publishSurface$' "$out/libmgruntime.so.exports"
for api in AndroidSurfaceBounds AndroidWindowSize AndroidBackBufferSize AndroidPollFrame; do
    grep -Eq " T MGG_${api}\$" "$out/libmgruntime.so.exports"
done
for api in Pvz_RegisterRunner Pvz_AndroidSurfaceBounds SDL_main; do
    grep -Eq " T ${api}\$" "$out/libpvzvkmanagedhost.so.exports"
done
if grep -Eq 'MGG_QA_|PVZVK_SetBenchmark|PVZVK_GetBenchmark|Java_net_pvznext_qa_' "$out/"*.exports; then
    echo "QA-only or benchmark symbol in Android production runtime" >&2; exit 1
fi
python3 "$root/verify-elf.py" "$lib"
sha256sum "$lib"/*.so
