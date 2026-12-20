# Android Vulkan host (optional)

This Android ARM64 application is separate from the existing Android OpenGL project. Its application ID is `net.pvznext.lawnvk`, and Android isolates its app data, imported resources, and saves from other application IDs. The Android launcher asks for neither broad storage access nor any privileged permission.

## Build

Prerequisites: .NET 10 SDK plus the Android workload, JDK 21, Android SDK platform 36 / build-tools 36.0.0, and the NDK provisioned by the native build instructions. First build the matching MonoGame framework and Android native Vulkan libraries following the [Android Vulkan native instructions](../tools/android-vulkan-native/README.md). Put the build outputs in an otherwise empty artifact directory:

```text
MonoGame.Framework.dll
lib/arm64-v8a/libSDL2.so
lib/arm64-v8a/libmgruntime.so
lib/arm64-v8a/libpvzvkmanagedhost.so
```

Compile the host Java source and the official SDL Java classes from the same SDL2 2.32.10 sources used for `libSDL2.so`. The source archive is published by [SDL](https://github.com/libsdl-org/SDL/releases/tag/release-2.32.10). The Java build creates only `pvz-sdl-host.jar` in that artifact directory.

```sh
export ANDROID_HOME=/path/to/android-sdk JAVA_HOME=/path/to/jdk-21
out="$(pwd)/artifacts/android-vulkan"
bash Lawn_AndroidVK.Host/build-java.sh /path/to/SDL2-2.32.10 "$out"
dotnet build Lawn_AndroidVK.Host/Lawn_AndroidVK.Host.csproj -c Release \
  -p:PvzVulkanArtifacts="$out" -p:AndroidSdkBuildToolsVersion=36.0.0
```

No game data, prebuilt application, publisher key, or signing credentials belong in the source tree. Distributors must use their own signing process and preserve the notices required by runtime dependencies. No other Android target changes when building this target.

## Start the game

Launch **PvZ .NET Vulkan**, choose **导入 GL 资源 ZIP** (Import GL resource ZIP) through Android's file picker, then **开始游戏** (Play). Use a compatible archive you are authorized to use. The archive must have `Content/` at its root, not `Content/Content/`. Use the GL, not DirectX, resource format. Import limits: 128 MiB compressed, 320 MiB expanded, 45 MiB per entry and 5,000 entries. ZIP entries are validated before publishing an import; an unsuccessful replacement leaves earlier resources and saves in place. The original archive is never modified; unsupported or damaged game data should be replaced with a valid copy.

Vulkan 1.1, Android API 29+, and an ARM64 device are required. The game keeps its aspect ratio in landscape, with cutout and keyboard insets handled by the Android surface and renderer. This source does not migrate profiles from another installed application.
