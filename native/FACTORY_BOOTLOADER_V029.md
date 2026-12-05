# V0.2.9 factory bootloader evidence — NO-GO
Source: re-opened local original July 23 CPS executable SHA256 6677766dee106cf143861b888a2c5322d5279af216a32817c8a699f356f59590, original two .Fir images, and July 15 communications V3.0 HTML. Static analysis only; no CPS execution, serial I/O or radio write.

## New parser evidence
PE .text disassembly and import address table confirm:
- 0x140a35ab0 imports QString::mid(qsizetype,qsizetype); 0x140a35770 imports QString::toIntegral_helper.
- 0x14003c9a3–0x14003ca13 extracts two characters at index 8 and converts using base 16. 0x14003cc70–0x14003cc87 dispatches values 0..6 via jump table 0x140267df0. These are positions in the CPS's internal QString representation, NOT established wire offsets.
- Branches use QString::mid(10,N) and label the results as below.

| Subtype | Branch VA | Characters N | Display label |
|---|---|---:|---|
| 0 | 0x14003ca25 | 24 | Device ID (private; do not log) |
| 1 | 0x14003cee8 | 14 | Bootloader version |
| 2 | 0x14003d070 | 40 | Bootloader last compile time |
| 3 | 0x14003d250 | 32 | Device model |
| 4 | 0x14003d3a8 | 16 | Device firmware version |
| 5 | 0x14003ccb0 | 40 | Firmware generation time |
| 6 | 0x14003ce60 | 512 | Embedded information (unknown/private; do not log) |

The parser is part of an interactive session, not an independent safe read command. The earlier C0/00 constructor call at 0x140042b4c is after the waiting-connection state; the prerequisite handshake remains unresolved. Do not send speculative C0/C1 requests or initiate updates. QTime::currentTime and QTime::toString imports at 0x140a355f0 and 0x140a35a48 corroborate runtime time-dependent fields. No assumption that embedded information reveals MCU.

## Plaintext scan of both original factory containers
tools/factory_vector_audit.py uses a narrow aligned Cortex-M vector heuristic: plausible aligned initial SP within 0x20000000..0x20100000, Thumb reset and handler pointers within conventional 0x08000000..0x08400000, at least 12 of 14 remaining entries zero or Thumb and at least 4 handlers. No candidate in either 905504-byte 3.03.31 or 814048-byte 3.07.23 .Fir. Neither contained fixed ASCII markers AT32F403/F435/F437, STM32, BK4819, SI4732 or RDA1846. This negative result does NOT prove encryption or rule out those chips, other address ranges, unaligned vectors, compressed or transformed firmware. It does not establish the MCU flash map.

## Distinguish storage from application flash
The original V3.0 protocol explicitly limits codeplug read/write to external SPI [0x8000,0x21000). Its E6 worked example contains inconsistent address/length and must not be repurposed for flash access. The 100 KiB backup is not an MCU image or calibration backup.

## Recovery
TYT official download index lists a 2026-12-03 UVL-15W CPS & FW package: https://www.tyt888.com/download.html . Its internal version and hardware compatibility not established here; older July images do not match installed 3.09.21. Acquire exact original package locally and verify before choosing rollback. Physical bootloader entry and normal-mode identity are established from previous user tests, not bootloader recovery after flashing.

No native startup addresses, calibration writes, firmware container production, or flash authorization. Stop expanding UI until hardware prerequisites are resolved.
