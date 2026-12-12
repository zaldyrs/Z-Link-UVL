#!/usr/bin/env bash
# Relocatable engineering library only. No entry point, vectors, linker map or device code.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:?supply output directory}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -f "$tmp"/*.o "$tmp"/ui.a; rmdir "$tmp"' EXIT
flags=(-Os -g0 -std=c99 -Wall -Wextra -Werror -Inative -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -ffunction-sections -fdata-sections)
for unit in zstock zfactory ztyt_stream zapp zui zui_draw zsat_reader zsat_navigation zsat_service zgps zaprs zchannel zsync; do
 arm-none-eabi-gcc "${flags[@]}" -c native/"$unit".c -o "$tmp/$unit.o"
done
arm-none-eabi-ar rcsD "$tmp/ui.a" "$tmp"/*.o
arm-none-eabi-ld -r "$tmp"/*.o -o "$tmp/check.o"
arm-none-eabi-nm -u "$tmp/check.o" > "$out/imports.txt"
if grep -Eq ' (z[a-z]+_|main$|Reset_Handler|SystemInit)' "$out/imports.txt"; then
 echo "Unexpected application dependency" >&2
 exit 1
fi
cp "$tmp/ui.a" "$out/libzlink_ui_review.a"
