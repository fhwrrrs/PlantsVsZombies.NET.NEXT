#!/usr/bin/env bash
set -euo pipefail
content=$(realpath -- "${1:?Supply a legally obtained compatible PCGL Content directory}")
[[ -d "$content" && -f "$content/resources.xml" ]] || { echo 'PCGL Content/resources.xml was not found.' >&2; exit 2; }
here=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(cd -- "$here/../.." && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/pvz-last-stand-qa.XXXXXXXX")
echo "Isolated test output: $work"
dotnet publish "$repo/Lawn_PCGL/Lawn_PCGL.csproj" -c Release -r linux-x64 --self-contained false \
  --artifacts-path "$work/build" -p:NuGetAudit=false -o "$work/game" > "$work/build.log"
dotnet build "$here/LastStandTests.csproj" -c Release --artifacts-path "$work/test-build" \
  -p:GamePublish="$work/game" -p:NuGetAudit=false > "$work/test-build.log"
cp "$work/test-build/bin/LastStandTests/release/LastStandTests.dll" "$work/game/"
ln -s -- "$content" "$work/game/Content"
cd -- "$work/game"
export SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS="${LP_NUM_THREADS:-2}"
for case_name in fresh-day fresh-night fresh-fog fresh-roof locked legacy rules bad-header truncated boot-truncated normal resume; do
  profile="$case_name"
  if [[ "$case_name" == resume ]]; then profile=normal; fi
  mkdir -p -- "$work/profile-$profile" "$work/evidence-$profile"
  ln -s -- "$content" "$work/profile-$profile/Content" 2>/dev/null || test -L "$work/profile-$profile/Content"
  timeout 375s dotnet exec --runtimeconfig Lawn.runtimeconfig.json --depsfile Lawn.deps.json LastStandTests.dll \
      "$case_name" "$work/profile-$profile" "$work/evidence-$profile" | tee "$work/$case_name.log"
done
