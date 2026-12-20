#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
sdl=${1:?Usage: build-java.sh /path/to/SDL2-2.32.10 [/path/to/artifacts]}
out=${2:-"$here/../artifacts/android-vulkan"}
sdk=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
: "${sdk:?Set ANDROID_HOME (Android SDK with platforms;android-36)}"
tools=()
if [[ -n "${JAVA_HOME:-}" ]]; then tools=("$JAVA_HOME/bin/"); else tools=(""); fi
jar="${tools[0]}jar"
javac="${tools[0]}javac"
android="$sdk/platforms/android-36/android.jar"
sdljs="$sdl/android-project/app/src/main/java/org/libsdl/app"
for path in "$android" "$sdljs/SDLActivity.java" "$sdl/LICENSE.txt" "$sdl/include/SDL_version.h"; do
 [[ -f "$path" ]] || { echo "Missing build input: $path" >&2; exit 2; }
done
for version in 'MAJOR_VERSION 2' 'MINOR_VERSION 32' 'PATCHLEVEL 10'; do
 read -r field value <<< "$version"
 grep -Eq "^#define[[:space:]]+SDL_${field}[[:space:]]+${value}([[:space:]]|$)" "$sdl/include/SDL_version.h" ||
  { echo "Use the same SDL2-2.32.10 source for native and Java code." >&2; exit 2; }
done
mkdir -p "$out"
work=$(mktemp -d "$out/.java.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/classes/META-INF/licenses"
mapfile -d '' -t files < <(find "$sdljs" "$here/Java" -type f -name '*.java' -print0 | sort -z)
"$javac" --release 8 -classpath "$android" -d "$work/classes" "${files[@]}"
cp "$sdl/LICENSE.txt" "$work/classes/META-INF/licenses/SDL2.txt"
"$jar" --create --date=2020-01-01T00:00:00Z --file "$work/pvz-sdl-host.jar" -C "$work/classes" .
mv -- "$work/pvz-sdl-host.jar" "$out/pvz-sdl-host.jar"
echo "$out/pvz-sdl-host.jar"
