#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
: "${PVZ_VK_DEPS:?directory containing pinned source trees (see README.md)}"
: "${PVZ_VK_OUT:?output directory, not part of the source checkout}"
deps=$(realpath "$PVZ_VK_DEPS")
mkdir -p "$PVZ_VK_OUT"
out=$(realpath "$PVZ_VK_OUT")
framework=$(mktemp -d "$out/framework.XXXXXXXX")
mkdir -p "$framework/ThirdParty"
cp -a "$deps/upstream/MonoGame.Framework" "$framework/"
cp -a "$deps/upstream/MonoGame.props" "$framework/"
for pkg in StbImageSharp StbImageWriteSharp; do
    test -d "$deps/$pkg/src"
    ln -s "$deps/$pkg" "$framework/ThirdParty/$pkg"
done
(cd "$framework"; patch --batch --fuzz=0 -p1 < "$root/monogame-managed-android.patch")
dotnet build "$framework/MonoGame.Framework/MonoGame.Framework.Native.csproj" "$@" -c Release \
    -p:Version=3.8.6.1 -p:PackageVersion=3.8.6.1 -p:AssemblyVersion=3.8.6.1 -p:FileVersion=3.8.6.1
cp -- "$framework/Artifacts/MonoGame.Framework/Native/Release/MonoGame.Framework.dll" "$out/"
sha256sum "$out/MonoGame.Framework.dll"
