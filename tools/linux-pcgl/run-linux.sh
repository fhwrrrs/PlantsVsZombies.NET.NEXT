#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
if [[ ! -x $here/Lawn ]]; then echo 'Missing published Lawn game. Use build-linux.sh first.' >&2; exit 66; fi
for file in Content/fonts/Arial.xnb Content/resources.xml; do
  if [[ ! -r $here/$file ]]; then
    printf '%s\n' "Missing required PvZ.NET PCGL resource: $file" 'Put your matching, lawfully obtained Content/ directory next to Lawn (preserve case). The original PC main.pak is not a replacement.' >&2
    exit 66
  fi
done
exec "$here/Lawn" "$@"
