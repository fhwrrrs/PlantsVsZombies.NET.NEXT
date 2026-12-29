# Android Vulkan native bridge

This source-only port builds MonoGame's Vulkan backend for Android arm64. It
does not change PCGL/PCDX or bundle a game resource pack, saves, Android signing
materials, or a QA/performance harness. The port limits native changes to the
Android surface lifecycle, successful presentation, window/drawable extent,
Vulkan capabilities, and exposing the supported interop to the Android host.
Desktop targets do not use this runtime. No work is issued to Vulkan from Java's UI thread.

## Build inputs and provenance

Use the MonoGame and dependency Git revisions in [dependencies.tsv](dependencies.tsv);
they are the actual MonoGame 3.8.6.1 revisions used by this port (the source
directory's generic packaging default is not the version pin). Prepare the listed
Git trees as sibling directories named by the first column. The build scripts do
not fetch anything. Use SDL 2.32.10 from the official [source release](https://github.com/libsdl-org/SDL/releases/tag/release-2.32.10),
extracted as SDL2-2.32.10 in the same directory. The official SDL2-2.32.10.tar.gz
SHA256 is 5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165.
Build the SDL Android Java library from that release's
android-project/app/src/main/java/org/libsdl/app sources; do not reuse a JAR
containing a different launcher.

Build environment: Linux x86_64, Android NDK r30 (Clang, arm64 API 29),
.NET SDK 10, Python 3 for ELF verification and a patch utility. Use Android SDK API 36 / Build Tools 36.0.0 and
JDK 21 for the consuming Android host. Install SDK/NDK under their own licenses.
No platform is installed and no signing is performed by these build scripts.

    export PVZ_VK_DEPS=/path/to/prepared-source-trees
    export ANDROID_NDK_HOME=/path/to/android-ndk-r30
    export PVZ_VK_OUT=/path/to/build-output
    # Generate the six built-in Vulkan effect headers in upstream/native/monogame/vulkan/
    # using that pinned MonoGame checkout's BuildShadersVulkanTask (Vulkan mgfxc),
    # or supply the exact precompiled headers from the same MonoGame 3.8.6.1 release.
    # These are engine shaders, not game resources.
    bash build-native.sh
    bash build-framework.sh

The outputs are MonoGame.Framework.dll and lib/arm64-v8a/{libSDL2.so,
libmgruntime.so,libpvzvkmanagedhost.so}. The build supports a previously
independently built/verified local pinned SDL library via
PVZ_VK_VERIFIED_SDL_SO; leave it unset for a fresh SDL build.

The app entry class is net.pvznext.lawnvk.SdlGameActivity, whose Java
publishSurface signature is (boolean active, boolean ready, int generation,
int width, int height, int left, int top, int right, int bottom).
Managed code calls cdecl Pvz_RegisterRunner with one process-lifetime
function pointer (int return, no arguments), before SDL_main; the caller
must keep the delegate alive. Pvz_AndroidSurfaceBounds returns the Java
window/safe-insets snapshot. Set Pvz.AndroidVulkan.Wsi and the absolute
Pvz.AndroidVulkan.ContentRoot AppContext values before creating Game/TitleContainer.

The original MonoGame MS-PL and bundled notices remain in [licenses/](licenses/).
The rest of the repository's license does not relabel these upstream materials.
Retain these notices, as well as dependencies' notices embedded in source, in
source and applicable binary distributions. No upstream logo or game assets are
required by this bridge. SDL, FAudio, stb, volk, Vulkan Headers/VMA and the
managed StbSharp wrappers retain their own terms.

## Validation boundaries

The cross-build and host tests establish exported names, ARM64/16 KiB ELF
alignment, symbol linkage and WSI policy behavior. They do not replace a real
Android tap-to-title, touch/IME, resource import, audio, Save/Continue, or
background/resume test. The graphics backend still needs available Vulkan 1.1,
SDL Android surface support, a suitable graphics/present queue and reported
surface capabilities. A surface without IDENTITY transform or supported
OPAQUE/INHERIT compositor alpha is rejected intentionally; this port does not
guess a prerotation transform.
