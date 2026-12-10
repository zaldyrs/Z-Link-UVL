# Stock-based modification strategy (operator decision)

Supersedes the proposed spare-board/SWD acquisition path: operator has no spare board or debugger and requests modifying the existing native TYT firmware rather than replacing the complete BSP. Keep v0.2.78 independent engineering work intact, but freeze new BSP work for this stock-derived path.

## Direct factory archive findings
Inspected the Windows 10/11 nested package from operator archive 20261209113542_0107.zip. The installed-version .Fir (990848 bytes) SHA256 c502f9f2220d876cd7cfbb5a0184dc3a5f437c1aa5487dba9cc77a249c5ff4df matches the existing 3.09.21 recovery reference. No identifiable plain ASCII or UTF-16LE TYT/UVL-15W text in this .Fir. No usable target executable extracted. Prior container-integrity research remains applicable; lack of a PIN prompt does not establish a supported modified-image format.

The archive includes Boot Picture/TYT_Logo_240_320.png, an ordinary 240x320 RGB PNG (3768 bytes). Its Operation instruction.docx March 31 2026 release note explicitly describes power-on picture upload via Tools > Boot Picture Set, supporting PNG/JPG/BMP/ICO/JPEG/GIF, and CPS menu enable/disable settings. September 21 2026 notes mention a fix for downloaded power-on image rendering. The CPS executable contains Boot_Picture_Set_Dialog and ./Boot Picture/ strings. These establish an intended resource customization path, not a custom MCU firmware loader. UI controls and connection procedure must be verified on the operator's installed CPS before any write.

## Proposed stock-derived stages
S1: keep stock 3.09.21 MCU image byte-identical. Prepare Z-Link 240x320 PNG using operator's established brand artwork; preview in official Boot Picture Set. Inspect actual controls, confirm power-on picture-only write, not whole firmware, defaults or flash-data update. Preserve current picture if export is supported. Only then approve bounded resource update. No hardware mapping needed for this supported operation.
S2: inspect documented CPS menu customization; preserve radio configuration and avoid writes unrelated to chosen menu settings. This is configuration, not native code modification.
S3: functional native patch only after a verified executable and supported packaging path are established. Preserve existing startup, vectors, clock, GPIO, RF, calibration, activation and bootloader; locate a known application-level modification point with verified bounds and ABI. Do not append arbitrary binary bytes, rename an ELF to .Fir, disable checks, or claim metadata compatibility proves acceptance. A complete pin table is not an upfront requirement for stock-based application patches that leave hardware logic unchanged.
S4: validate exact modified artifact, changed ranges, integrity/authorization, matching rollback and physical RF safety before any MCU flash.

No radio I/O, resource write, binary patch or flashable candidate produced. Original engineering flash gate remains NO_GO. First resource-only customization is not equivalent to a native firmware flash. Do not repeat spare-board requests unless operator changes constraints.
