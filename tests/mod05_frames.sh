#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
trap 'rm -f "$out/host" "$out/frames" "$out/NOT_FOR_FLASH.elf" "$out/imports.txt" "$out/libzlink_ui_review.a"; rmdir "$out"' EXIT
sources=(native/{zstock,zfactory,ztyt_stream,zapp,zui,zui_draw,zfb,zsat_reader,zsat_navigation,zsat_service,zgps,zaprs,zchannel}.c tests/mod05_frames.c)
flags=(-Os -std=c99 -Wall -Wextra -Werror -Inative)
cc "${flags[@]}" -DHOST_FRAMES "${sources[@]}" -lm -o "$out/host"
"$out/host" > "$out/frames"
bash native/build_ui_library.sh "$out"
arm-none-eabi-gcc "${flags[@]}" -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -nostartfiles \
  --specs=nano.specs --specs=nosys.specs -Wl,-T,native/engineering_link.ld,-e,review_frame,--build-id=none \
  tests/mod05_frames.c native/zfb.c "$out/libzlink_ui_review.a" -Wl,--start-group -lc -lm -lgcc -lnosys -Wl,--end-group -o "$out/NOT_FOR_FLASH.elf"
python3 tests/arm/frames.py "$out/NOT_FOR_FLASH.elf" "$out/frames"
