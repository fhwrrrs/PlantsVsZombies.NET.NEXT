#!/usr/bin/env bash
# Publish the checked-out PCGL source; never package original game resources.
set -euo pipefail
tool_dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
repo=$(cd -- "$tool_dir/../.." && pwd -P)
if (( $# != 1 )); then echo 'Usage: ./tools/linux-pcgl/build.sh NEW_OUTPUT_DIRECTORY' >&2; exit 64; fi
if [[ $(uname -s) != Linux || $(uname -m) != x86_64 ]]; then echo 'This helper targets Linux x86_64.' >&2; exit 69; fi
command -v dotnet >/dev/null || { echo 'Install .NET 10 SDK first.' >&2; exit 69; }
case $(dotnet --version) in 10.*) ;; *) echo 'Select a .NET 10 SDK (tested: 10.0.405).' >&2; exit 69;; esac
if [[ -e "$repo/Lawn_PCGL/Content" || -L "$repo/Lawn_PCGL/Content" ]]; then
  echo 'Build from a checkout without Lawn_PCGL/Content. Add your resources only to the finished publish/ directory.' >&2
  exit 65
fi
parent=$(cd -- "$(dirname -- "$1")" && pwd -P)
out="$parent/$(basename -- "$1")"
case "$out/" in "$repo/"*) echo 'Choose a new output directory outside this checkout.' >&2; exit 64;; esac
mkdir -- "$out" || { echo 'Choose a new directory; existing content will not be modified.' >&2; exit 73; }
proj="$repo/Lawn_PCGL/Lawn_PCGL.csproj"
dotnet restore "$proj" -r linux-x64 --source https://api.nuget.org/v3/index.json --locked-mode --lock-file-path "$tool_dir/packages.lock.json" --artifacts-path "$out/artifacts"
dotnet publish "$proj" -c Release -r linux-x64 --self-contained false --no-restore --artifacts-path "$out/artifacts" -o "$out/publish"
install -m 755 "$tool_dir/run-linux.sh" "$out/publish/run-linux.sh"
printf '%s\n' "Release built: $out/publish/" 'Supply your matching PCGL Content/ and run ./run-linux.sh there.'
