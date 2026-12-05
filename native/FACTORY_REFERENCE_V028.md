# Factory-reference baseline V0.2.8
Reopened the user-provided July 15 storage V1.0 / communications V3.0 HTML archive and July 23 CPS/Firmware archive. No vendor binaries or user backup are committed.

## Factory artifact evidence
- UVL-15W(R) 3.03.31: 905504 bytes, SHA256 b5ac94f9f196551d9e6296c235dbc888dbec93308a0a7ddd900d0183391d89c3.
- UVL-15W(R) 3.07.23: 814048 bytes, SHA256 3b4bc8f8feff871e0ea082a31f99488f411eaefd879903f13bbb7c30d385f6b4.
- July CPS executable SHA256 6677766dee106cf143861b888a2c5322d5279af216a32817c8a699f356f59590.
- Both .Fir files have version text at 0x18 and total file size minus little-endian word at 0x14 equal to 2064. These are observed container properties only. Neither is the installed 3.09.21 or a verified compatible rollback. Native executable source, MCU pinout, application address and acceptance rules remain unavailable.
- CPS SYS_CONFIG.ini: 1000 memory channels, 48-byte records, 2 VFOs, 2 CALL records, configured frequency range 108–660 MHz, configured TX ranges 136–174 and 400–470 MHz. GPS/BT/WX/FM radio/VFO/scramble/noise cancellation features enabled in CPS config. Boot picture named TYT_Logo_240_320.png. These are software settings, not measured RF or physical display controller specifications.

## Factory behavior compatibility
Storage V1.0 sections 1, 2.2.1, 2.3.5, 2.5, 3.1–3.4 define the following:
- External SPI configuration [0x8000,0x21000), 102400 bytes; do not equate to MCU flash.
- CH1–1000 at 0x8000+(slot-1)*48, valid bitmap at 0x15000, scan flags at 0x15080 (0 normal,1 skip,2 priority,3 reserved).
- Channel RX/TX and offset are big-endian uint32 Hz, 24-byte UTF-8 name; mode field record byte 37 bits 2:0 = FM, FM-N, AM, AM-N. RX-only bit 5. Tone encoder/decoder types and raw indexes retained.
- VFO A/B at 0x13B80/0x13BB0; CALL and Temp records distinct.
- Radio settings 0x15400: byte 0x30 = single RX/TX, dual watch/single TX, dual RX/single TX, cross-band repeat. Do not infer simultaneous reception hardware from configuration alone. Initial native build receive-only; cross-band transmit disabled.
- Theme byte 0x25 and programmable side/top short/long indexes 0x10–0x15. Unknown newer firmware indexes preserved but never executed.
- Factory reference reader is immutable, returns metadata only and supports all original slot numbers without allocating 1000 expanded entries. It does not yet change the independent 200-slot ZCFG memory engine or implement zones, signal routing, pin drivers or flash writes.

## Actual local backup observations
Private CHIRP file: 102625 bytes including footer; 102400-byte codeplug. Valid bitmap has 165 channels (all in first 200 slots). 161 FM, 4 FM-N, all RX frequencies within VHF/UHF windows, 26 analog TX tone encodings, 165 normal scan flags. One shortcut index exceeds the July documentation's table, demonstrating version drift. Only aggregate observations recorded; no callsigns, actual channels, IDs or raw settings committed.

## Next
Use stock codeplug reference as an import-only compatibility source, keep ZCFG independent. Preserve 1000-slot numbering in a bounded paged storage design; add AM/AM-N metadata and zone/scan-list support before claiming full compatibility. Verify physical RF, clock, LCD, keypad, audio and storage HAL from actual hardware evidence; original .Fir containers do not establish these registers. No flash image.
