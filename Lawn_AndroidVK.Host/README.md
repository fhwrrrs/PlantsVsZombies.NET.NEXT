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
PVZ_VK_OUT="$out" bash Lawn_AndroidVK.Host/build-release-unsigned.sh /tmp/PvZ-NEXT-0.14.0-android-arm64-unsigned.apk
```

No game data, prebuilt application, publisher key, or signing credentials belong in the source tree. Distributors must use their own signing process and preserve the notices required by runtime dependencies. No other Android target changes when building this target.

## Start the game

Open **PvZ NEXT**. When resources are missing, choose **导入 GL 资源 ZIP** and select an archive you own. It must contain the compatible GL assets under exactly one root `Content/` (including `Content/resources.xml`), not Windows main.pak or the DX build’s resources. Once the import is verified, the full game opens automatically. Future launches go directly to the game. Imports use the system file picker, an app-private content store and no broad storage permission.

Alternatively place the real **Content directory** at `Android/data/net.pvznext.lawnvk/files/Content/` in shared storage; this makes it playable without an import. The app checks its verified internal import first, then this directory. Some newer Android file managers block manual access to Android/data: the ZIP picker still works, including for archives in Downloads. Normal gameplay saves remain private and separate from both methods. Do not uninstall the app merely to update resources.

Limits for ZIP import: 128 MiB compressed, 320 MiB expanded, 45 MiB per entry and 5,000 entries. The original archive is never modified. A failed import does not replace a previously working import. Requires ARM64, Android 10 / API 29+ and Vulkan 1.1.

### Signing the release APK yourself

The public APK is unsigned; standard Android does not install it as-is. Use Android SDK Build Tools `apksigner` to sign the aligned APK with your own keystore (you can create one via the JDK's `keytool`). Keep the key private and use the same key for upgrades. For example, in the directory with the APK:

```sh
# First time only: prompts for your private passwords
keytool -genkeypair -alias pvznext -keyalg RSA -keysize 3072 -validity 10000 -keystore pvznext-local.jks
apksigner sign --ks pvznext-local.jks --ks-key-alias pvznext --out PvZ-NEXT-signed.apk PvZ-NEXT-0.14.0-android-arm64-unsigned.apk
apksigner verify --verbose PvZ-NEXT-signed.apk
```

Install your signed copy through the system installer. Never share your keystore or its password; no root or signature bypass is required. `net.pvznext.lawnvk` and the old QA package have separate saves; this release does not automatically import a test profile.
