#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-/tmp/zlink-engineering}"
mkdir -p "$out"
sources=(zsat_reader zsat_navigation zsat_service zui zaprs zui_draw zgps zchannel zapp zsettings zfb zsync ztyt_reference ztyt_stream zboard zpanel zrx zbk4829_bus zbk_status zruntime zfactory zscan engineering_probe)
objects=()
for src in "${sources[@]}"; do
    arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -std=c99 -Os -g0 -ffunction-sections -fdata-sections -Wall -Wextra -fstack-usage -Inative -c "native/$src.c" -o "$out/$src.o"
    objects+=("$out/$src.o")
done
# No vector table, reset handler, bootloader or target flash region.
arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -nostartfiles --specs=nano.specs --specs=nosys.specs \
    -Wl,-T,native/engineering_link.ld,-Map,"$out/link.map",--build-id=none \
    "${objects[@]}" -Wl,--start-group -lc -lm -lgcc -lnosys -Wl,--end-group -o "$out/NOT_FOR_FLASH.elf"
arm-none-eabi-readelf -h "$out/NOT_FOR_FLASH.elf"
arm-none-eabi-size "$out/NOT_FOR_FLASH.elf" | tee "$out/size.txt"
arm-none-eabi-size -A "$out/NOT_FOR_FLASH.elf"
arm-none-eabi-nm -S --size-sort "$out/NOT_FOR_FLASH.elf" | tail -25
test -z "$(arm-none-eabi-nm -u "$out/NOT_FOR_FLASH.elf")"
echo "ARM LINK PASS — no undefined symbols, synthetic memory map, not flashable"
echo "Static footprint excludes satellite buffers, verified stack/heap and physical drivers."
