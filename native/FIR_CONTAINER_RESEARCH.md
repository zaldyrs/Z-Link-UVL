# FIR container research v0.1.4 — NO-GO

Offline analysis of the two original July TYT firmware binaries, not radio firmware implementation.

| Field | 3.03.31 | 3.07.23 |
|---|---:|---:|
| file length | 905504 | 814048 |
| little-endian word at 0x14 | 903440 | 811984 |
| file length minus word | 2064 (0x810) | 2064 (0x810) |
| version tag at 0x18 | 3.03.31 | 3.07.23 |
| unidentified word at 0x30 | 0x730458e6 | 0x04387c89 |
| build date at 0x34 | 2026-03-31 13:31:32 | 2026-07-23 19:06:49 |
| first non-FF after 0x48 | 0x210 | 0x210 |
| repeated aligned 16-byte instances beyond 0x210 | 135 | 303 |

75 distinct 16-byte values are shared beyond offset 0x210 across both files; 96 aligned blocks are identical at corresponding offsets. Supports a deterministic block transformation hypothesis; not proof of encryption algorithm, key, or actual application region. The field at 0x30 matches none of the tested standard CRC32 suffixes starting at 0x40, 0x48, 0x100, 0x200, 0x210, 0x400, 0x800, 0x810, 0x1000. No repackaging or modification.

Original CPS includes symbols named MCU_Program_OP_Read_Info_Protocol_RX_9C, RX_0C, RX_1C and update handlers RX_2C, RX_3C, RX_E8, RX_4C. These are static symbol strings, not verified executable wire commands. No probing.

Manufacturer September 23 archive https://www.tyt888.com/uploads/file/20260922/20260922162437.zip is a candidate for installed version 3.09.21 recovery; version not verified. December 2 UID operation https://www.tyt888.com/uploads/file/20261202/20261202085413_1346.zip may inform calibration/device identity preservation. Both downloads unavailable in analysis environment. Inspect archives offline, never execute UID operations. FCC exhibit index lists schematic, block diagram and BOM as metadata only: https://fccid.io/2BLTR-UVL15W/Internal-Photos/09-UVL-15W-Internal-Photos-9378978 .

Still required: exact MCU, board pin map, recovery, calibration preservation, verified flash address/container and receive-only target build. USB snapshots pending. No native executable or flash authorization. Private backup and proprietary binaries excluded from repository.
