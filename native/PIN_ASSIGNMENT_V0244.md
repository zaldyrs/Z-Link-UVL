# V0.2.44 — HW2.05.00 native pin assignment evidence (NOT FOR FLASH)

Reference target: TYT UVL-15W HW2.05.00, stock 3.09.21, BKUV15L V2.5 certification reference. Operator unit must remain sealed. Reuse existing native interface contracts; do not transplant another radio's board mapping.

## Evidence table
A peripheral IC package pin is NOT a main-MCU GPIO. All MCU pin assignments are presently unknown. Datasheet pin references are conditional on BK4829 presence and package.

| Signal | Peripheral package pin | MCU GPIO | Native interface |
|---|---|---|---|
| RF SCK | BK4829 25 | Unknown | zbk4829_ops.clock |
| RF SCN | BK4829 26 | Unknown | zbk4829_ops.select (active-low) |
| RF SDATA | BK4829 27 | Unknown | zbk4829_ops.data_output/data_input/sample |
| LCD pixel transfer | Unknown | Unknown | zpanel_ops.strip |
| LCD initialization/shutdown | Unknown | Unknown | zboard_ops.display_init/display_stop |
| LCD backlight | Unknown | Unknown | No physical adapter |
| Keypad/PTT input | Unknown | Unknown | zpanel_ops.key |
| RX initialization/shutdown | Unknown | Unknown | zboard_ops.rx_init_muted/rx_stop |
| RX audio mute and level | Unknown | Unknown | zrx_ops.mute/volume |
| GPS serial | Unknown | Unknown | zgps parser only |
| Bluetooth transport | Unknown | Unknown | No verified physical adapter |
| PA inhibit and feedback | Unknown | Unknown | zboard_ops.inhibit/verify_inhibit |

## Source trail
- Native headers: zboard.h, zpanel.h, zrx.h, zbk4829_bus.h. These contain logical callbacks, not GPIO definitions.
- BK4829_BUS_V0223.md and HARDWARE_EVIDENCE_V0212.md cite Beken DS-BK4829-E01 V1.0 for three-wire interface; no verified register/pin mapping to the TYT main MCU.
- AT32_MCU_RESEARCH.md establishes Artery USB vendor clue only.
- Official TYT July development package previously reviewed as communication/storage documentation, not a verified board-support source tree. Existing .Fir container vector scans did not identify a plaintext application or processor.
- Public search 2026-12-09 for UVL-15W/BKUV15L V2.5 GPIO and custom firmware did not yield a corroborated exact-board pin table. Other TYT, Quansheng, and Radtel models are not interchangeable.

## Implementation boundary
Keep existing abstract contracts unchanged. Do not assign PA/TX pins, drive GPIO, initialize an RF bus, infer a linker address, or generate an executable board port from this table. To promote a row, require exact-board native firmware source or manufacturer schematic/pin map and a traceable source reference. Use documented read-only or offline evidence only; no disassembly of operator radio. Existing native engineering build remains NOT_FOR_FLASH. No actual pin assignment, firmware write or radio I/O in this checkpoint.
