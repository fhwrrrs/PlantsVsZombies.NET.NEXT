#!/usr/bin/env bash
# Export a clean Git tree and create a separate framework-dependent PCGL QA package.
set -euo pipefail
[[ $# = 3 ]] || { echo 'Usage: bash build.sh REPO NEW_OUTPUT_DIR linux-x64|win-x64' >&2; exit 64; }
repo=$(realpath -e -- "$1")
parent=$(realpath -e -- "$(dirname -- "$2")")
out="$parent/$(basename -- "$2")"
rid="$3"
case "$rid" in linux-x64|win-x64) ;; *) exit 64;; esac
case "$out/" in "$repo/"*) echo 'Build output must be outside the source checkout.' >&2; exit 64;; esac
command -v dotnet >/dev/null
[[ "$(dotnet --version)" = 10.* ]] || { echo '.NET 10 SDK is required.' >&2; exit 69; }
commit=$(git -C "$repo" rev-parse HEAD)
tree=$(git -C "$repo" rev-parse 'HEAD^{tree}')
mkdir -- "$out"
mkdir -- "$out/source"
git -C "$repo" archive --format=tar "$commit" | tar -xf - -C "$out/source"
kit="$out/source/tools/perf-route-a-benchmark"
test ! -e "$out/source/Lawn_PCGL/Content" || { echo 'Build from an asset-free source export.' >&2; exit 65; }
python3 "$kit/install-overlay.py" "$out/source"
proj="$out/source/Lawn_PCGL/Lawn_PCGL.csproj"
if [[ "$rid" = linux-x64 ]]; then
    dotnet restore "$proj" -r linux-x64 --source https://api.nuget.org/v3/index.json --locked-mode \
        --lock-file-path "$out/source/tools/linux-pcgl/packages.lock.json" --artifacts-path "$out/obj"
    dotnet publish "$proj" -c Release -r "$rid" --self-contained false --no-restore \
        --artifacts-path "$out/obj" -o "$out/package/game"
    install -m 755 -- "$kit/Run-Benchmark.sh" "$out/package/Run-Benchmark.sh"
else
    dotnet publish "$proj" -c Release -r "$rid" --self-contained false -p:EnableWindowsTargeting=true \
        --artifacts-path "$out/obj" -o "$out/package/game"
    install -m 644 -- "$kit/Run-Benchmark.cmd" "$out/package/Run-Benchmark.cmd"
fi
install -m 644 -- "$kit/README.zh-CN.md" "$out/package/README.zh-CN.md"
install -m 644 -- "$out/source/LICENSE" "$out/package/LICENSE"
[[ ! -e "$out/package/game/Content" ]] || { echo 'Do not bundle game resources' >&2; exit 65; }
printf 'commit=%s\nsourceTree=%s\nruntime=%s\nconfiguration=Release, dedicated benchmark overlay\n' "$commit" "$tree" "$rid" > "$out/package/game/BENCHMARK-BUILD.txt"
(cd "$out/package"; find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$out/PACKAGE-SHA256SUMS.txt"
printf 'QA package: %s/package\n' "$out"
