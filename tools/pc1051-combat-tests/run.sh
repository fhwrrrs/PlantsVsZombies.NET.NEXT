#!/usr/bin/env bash
# Pass a resource-free Linux PCGL publish directory and a licensed matching Content dir.
set -eu -o pipefail
[[ $# == 2 ]] || { echo "usage: $0 LINUX_RELEASE_PUBLISH GL_CONTENT" >&2; exit 64; }
test -x "$(command -v dotnet)"
pub=$(realpath "$1"); content=$(realpath "$2"); test -f "$pub/Lawn.dll"; test -f "$content/fonts/Arial.xnb"
here=$(cd "$(dirname "$0")" && pwd)
d=$(mktemp -d); echo "isolated regression directory: $d"
mkdir -p "$d"/{game,home,xdg,storage}; chmod 700 "$d/xdg"
# Isolate save paths AND the executable directory. Do not import mods, config, or profiles.
for i in "$pub"/*.dll "$pub"/*.so* "$pub"/Lawn.{deps,runtimeconfig}.json "$pub"/Icon.bmp; do
  [[ ! -f "$i" ]] || cp "$i" "$d/game/"
done
ln -s "$content" "$d/game/Content"
if ! dotnet build "$here/Combat.csproj" -c Release -p:GamePublish="$pub" --artifacts-path "$d/build" -o "$d/test" >"$d/build.log" 2>&1; then
  cat "$d/build.log" >&2; exit 1
fi
cp "$d/test/Combat.dll" "$d/game/"
export HOME="$d/home" XDG_DATA_HOME="$d/home/data" XDG_CONFIG_HOME="$d/home/config" XDG_RUNTIME_DIR="$d/xdg"
export SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1
export PVZ_COMBAT_EMPTY_DIR="$d/storage" LD_LIBRARY_PATH="$d/game:${LD_LIBRARY_PATH:-}"
cd "$d/game"
timeout 120 dotnet exec --depsfile Lawn.deps.json --runtimeconfig Lawn.runtimeconfig.json Combat.dll
