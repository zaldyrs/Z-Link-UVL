# V0.2.72 — December 9 factory archive inspected (NOT FOR FLASH)

User-provided 20261209113542_0107.zip, SHA256 ac463b4878edfd0654302b3b481eaae5eebc02f2b51d3f039a4384711956feab. Outer and both nested ZIP CRC checks passed. CPS 3.12.09 Win10/11 contains 64 files, XP/7 60. All firmware/resource paths and SHA256 hashes identical between variants. Nine included versions 3.02.06, 3.03.31, 3.05.26, 3.07.15, 3.07.23, 3.09.21, 3.09.27, 3.10.13, 3.12.09. Earlier 3.09.21 four-file reference matches all hashes in tools/recovery_set_30921.py. No installer execution, device access, or proprietary bytes committed.

## New 3.12.09 reference inventory
| Name | Bytes | SHA256 |
|---|---:|---|
| UVL-15W_3.12.09.Fir | 878112 | 86e8a3a83826abc9830c31d6138c1bb822453cc07403dd38b7b74ce31e4d25bf |
| Font 1.00.07.DAT | 4814223 | 4d29bd656777f501ff6b28e8e6a8e2b2fa27df4639352d42bce880ee931c417a |
| Image 1.01.08.DAT | 2485945 | 63157a6bf780ef5c72249b7e914fe4271d51a947f785b1fb984f59a10fe51c31 |
| Language 1.01.43.DAT | 909986 | 22e871eaf53ddf9b6398e31a1c9e8469dbfd65b52f92dd7f2e794e0d4e5b375a |
| Win10 CPS EXE | 11791872 | 98b2d5f246873c0673e0594decd7af106d1ab641e27464c2d7965d16cfc14c0a |
| XP/7 CPS EXE | 11818496 | 7b86ba8b62ae1ae31603cda341538f8e1af2a4978e5cb3cc26b257f4f6062979 |

FIR embedded version 3.12.09 and length delta 2064 persist. Entropy after offset 2064 = 7.999833743 bits/byte (analysis boundary only; not a verified payload offset). No native source/BSP in archive. Win10 PE machine 0x8664 and XP/7 0x14c indicate host executables only. Both contain existing MCU_Program_OP_Read_Info_Protocol and MCU_Program_OP_Update_Firmware_Protocol strings; no new documented read-only operation. Searches for AT32F403/F407/F435/F437, BK4829 and Calibration literal (ASCII/UTF16) produced no matches. This does not exclude those components or functionality. No repeat of opaque byte scan or guess of cryptographic algorithm.

## New resource layout evidence
Parsed every DAT line as 8 hex address, 4 hex length, exact payload hex; positive length, ordered nonoverlapping records. Addresses below are encoded file addresses, not physical memory proof; end exclusive.
| Version | Resource | Records | Payload bytes | Encoded ranges |
|---|---|---:|---:|---|
| 3.09.21 | Image | 92717 | 2966944 | 0x170000–0x4445a0 |
| 3.09.21 | Font | 83931 | 2685746 | 0x454000–0x454020; 0x455000–0x514e16; 0x520000–0x5fd7b6; 0x620000–0x712546 |
| 3.09.21 | Language | 5870 | 187840 | 0x740000–0x76ddc0 |
| 3.12.09 | Image | 32285 | 1033120 | 0x170000–0x26c3a0 |
| 3.12.09 | Font | 62523 | 2000712 | 0x454000–0x454020; 0x455000–0x63d728 |
| 3.12.09 | Language | 11818 | 378176 | 0x740000–0x79c540 |

New font layout fills previous holes and changes extent; new language extends further; new image shorter. No inferred erase behavior, protected-region or bank mapping. Keep version-matched resources. SYS_CONFIG.ini normal programming range stays 32768–135167 inclusive (100 KiB), 1000 channels x48 bytes, read frame 2048 and write frame 512 as CPS defaults. HW_0/1/2 all zero and VERSION_CHECK=false are configuration defaults, not hardware evidence or authorization to disable checks.

## Instructions
December 9 notes describe simplex repeat audio/noise improvement, monitor/spectrum fixes, GPX/KML/KMZ export, programming data protection, COM remembrance, paired BT fixes, CI-V temporary power adjustment/readback and tone compatibility. These are vendor claims, not tested. Earlier December 2 notes include USB CDC/BLE/NMEA data interface, APRS and GPS trace. No exact MCU, calibration address, retention/rollback guarantee, development SDK, board pinout or native supported image packaging provided. Do not send power commands, update firmware, or use Start to query identity.

## Status
V0.2.71 native gate, panel integration, engineering link, and corrected satellite session workflow all passed (48427730837, 48427730721, 48427730635, 48427730655). Native flash NO-GO unchanged. Matching stock reference strengthened, not actual rollback. Remaining hard blockers exact MCU and board mapping, supported flash layout/image format, protected data preservation and recovery, physical TX inhibit, real target-specific executable. Preserve original 3.09.21. Bluetooth 1013 archive not uploaded in this turn; separate subsystem, not prerequisite to determining main MCU. Next evidence route manufacturer exact-board BSP/development documentation; no disassembly of operator radio. No device-private data or proprietary binaries in repository.
