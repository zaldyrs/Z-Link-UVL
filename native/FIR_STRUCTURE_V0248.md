# V0.2.48 — original Fir shared regions (NOT FOR FLASH)

Source: operator-uploaded TYT_NATIVE_REFERENCE.zip. Python zipfile, hashlib, byte comparisons and collections.Counter, offline. Six firmware SHA256 values match the earlier reference inventory. No CPS execution, radio connection, native executable or GPIO writes.

## Container observations (half-open file-offset ranges)
- 0x14..0x18 little-endian length equals file size minus 2064; version at 0x18..0x20. Correction from the verified 3.09.21 upload on 2026-12-12 — 0x47 is a trailing timestamp space. The FF run is 0x48..0x210 (456 bytes). Other versions were not rechecked.
- 0x210..0x410: 512 version-dependent bytes. Target 3.09.21 entropy 7.58578 bits/byte.
- 0x410..0x810: identical 1024 bytes across all six. SHA256 fb7fed74157a46e554c11b5a9607370937806aa61009dd5ab00e067e550d2303. Entropy 7.81600 bits/byte.
- 0x810 onward: previous opaque-body analysis boundary, not proven executable boundary.
- 0x1a610..0x1a810: identical 512 bytes across all six. SHA256 1e0e1f58fb594568359929de72d6d328f48d2850d0f9861b1a69874bdbc99004. Entropy 7.58795 bits/byte. This is the only distinct full 512-byte block common to all six bodies when aligned from 0x810. It occurs repeatedly in several versions.
- The variable header block, common header block, and shared body block each contain zero ASCII printable runs of length >=8, zero aligned little-endian words in 0x20000000..0x200fffff divisible by 8, and zero aligned words in 0x40000000..0x4002ffff. These narrow heuristic results do not identify MCU architecture or prove absence of executable code.

## Shared body block occurrences
| Version | Count | First offset | Last offset |
|---|---:|---|---|
| 3.02.06 | 10 | 0x19410 | 0x1a610 |
| 3.03.31 | 2 | 0x1a610 | 0xac210 |
| 3.05.26 | 1 | 0x1a610 | 0x1a610 |
| 3.07.15 | 8 | 0x19810 | 0x1a610 |
| 3.07.23 | 8 | 0x19810 | 0x1a610 |
| 3.09.21 | 5 | 0x19e10 | 0x1a610 |

The repeated aligned block in target 3.09.21 occupies 0x19e10..0x1a810 (2560 bytes). Repeated high-entropy sectors suggest stable structured encoding or repeated content; they do not establish a cipher, erased-page pattern, actual flash addresses, bootloader region or chip-specific pin map. No original binary bytes reproduced.

## Reproduction
Read all .Fir entries with zipfile. Compare b[0x410:0x810] and b[0x1a610:0x1a810] across versions. Set-intersect 512-byte slices at offsets range(0x810,len(b)-511,512); count occurrences of the shared sector. Use SHA256 of slices to confirm identity. Do not treat file offsets as MCU addresses.

## Decision
No readable MCU instructions or verified GPIOs recovered. Native board support remains blocked until an analyzable original application or exact-board manufacturer documentation is available. Do not repeat whole-image entropy/vector scans without a new hypothesis. Retain existing pin table and flash gate; operator's radio remains sealed.

## 3.09.21 cross-boundary comparison

Using the fully verified stock input, tools/mod05_locations.py compares aligned 16-byte fragments from 0x210 through EOF. All 51 groups of repeated fragments occur at consistent offsets modulo 512 within each group. Of those groups, 32 span the length-derived 0x810 split. The 512 bytes at [0x610,0x810) match all five previously identified body copies at [0x19e10,0x1a810). Repetition spans both sides of the split, so it cannot uniquely locate the application. These are container offsets only. There is no evidence of writable spare space or a menu handler in these ranges.
