#!/usr/bin/env bash
# Build the SDK's *unsigned* packaging target. No private key or debug keystore is required.
set -eu -o pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
: "${JAVA_HOME:?Set JAVA_HOME to JDK 21}" "${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK}"
deps=${PVZ_VK_OUT:-"$here/../artifacts/android-vulkan"}
dest=${1:?Usage: build-release-unsigned.sh /path/to/unsigned.apk}
tools="$ANDROID_HOME/build-tools/36.0.0"
flags=(-p:JavaSdkDirectory="$JAVA_HOME" -p:AndroidSdkDirectory="$ANDROID_HOME" -p:AndroidSdkBuildToolsVersion=36.0.0 -p:PvzVulkanArtifacts="$deps" -p:DebugSymbols=false -p:DebugType=None)
dotnet restore "$here/Lawn_AndroidVK.Host.csproj" "${flags[@]}"
dotnet build "$here/../Lawn_AndroidVK/Lawn_AndroidVK.csproj" --no-restore -c Release "${flags[@]}"
# Standard Package target with the IDE's unsigned path; do not call SignAndroidPackage or Build's signing step.
dotnet msbuild "$here/Lawn_AndroidVK.Host.csproj" -t:Package -p:Configuration=Release \
    -p:BuildingInsideVisualStudio=true -p:ShouldUnsetParentConfigurationAndPlatform=false -p:BuildProjectReferences=true "${flags[@]}"
apk="$here/bin/Release/net10.0-android36.0/android-arm64/net.pvznext.lawnvk.apk"
mkdir -p "$(dirname -- "$dest")"
"$tools/zipalign" -P 16 -f 4 "$apk" "$dest"
python3 "$here/verify-release-apk.py" "$dest" "$tools"
