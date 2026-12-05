# V0.2.13 Factory resource recovery evidence

## Source
Original user-provided 20260725104726_6123.zip, nested UVL-15W CPS & Firmware [Win10 11] 20260723.rar; Operation instruction.docx; original storage instructions V1.0 in 20260715091955_6795.zip. Extracted four DAT files with libarchive and inspected locally. No radio I/O and no binary redistribution.

## Resource data
All records are 76 ASCII hexadecimal characters plus LF: 8 address characters, 4 length characters (0020), 64 payload characters. Unique consecutive addresses, 32 bytes per record. No per-line checksum observed. These are file address fields; physical chip/bank mapping is unknown.

| Name | File bytes | Records | Start | End exclusive | Decoded bytes | SHA256 |
|---|---:|---:|---|---|---:|---|
| Image 1.01.00.DAT | 7139209 | 92717 | 0x170000 | 0x4445A0 | 2966944 | 0164e952aca45c345f152936fd57b54744be5aff78f6ef0b9ec5f63c2abbb5d2 |
| Language 1.01.05.DAT | 237853 | 3089 | 0x740000 | 0x758220 | 98848 | bcf6c1f19233518d7bb7fde970a1062843f3868b5876d3ea6c3e6ed5e291e1e6 |
| Language 1.00.00 And Image 1.00.00.DAT | 16084992 | 208896 | 0x170000 | 0x7D0000 | 6684672 | bef6edaef08ac7d2a201186f00b3be2d660a2e33253e853eb3d45b99f133f889 |
| Language 1.01.05 And Image 1.01.00.DAT | 16084992 | 208896 | 0x170000 | 0x7D0000 | 6684672 | 56213735761983aefd5ea6e9e449c1cbb0d998ebe851857102a02275fdf80934 |

Every standalone image and language record matches the same address in the newer combined file byte-for-byte. Old vs new combined: 84149 changed records, 2150967 changed payload bytes. Image starts 01 01 00; language starts ASCII LNGP. Interpretation of internal resource headers not yet verified.

## Original instruction dependencies
Operation instruction.docx: flash data required for upgrade after V3.5.16; language 1.01.04 required after V3.7.11 and language 1.01.05 after V3.7.23. This is evidence of compatibility dependency, NOT a rollback procedure. Do not install July resources on the installed V3.09.21 without confirmation.

July 14 release notes expand Zone, ScanList and VFO Scan Edge from 16 to 32; each scan list supports 128 channels. Storage instructions V1.0 describe 16-zone/16-list layout. Do not extrapolate offsets for additional lists. Correct native feature target to 32 with version-aware parsing.

## Recovery gate
100 KiB CHIRP codeplug is distinct from MCU firmware and resource payloads. The original package includes both MCU .Fir and resource .DAT; secure a compatible complete recovery package and calibration/identity preservation. No exact 3.09.21 package available in current uploads. Do not erase or write any radio. MCU flash map, resource device map, board pinout, rollback and custom image acceptance unverified. NO-GO.
