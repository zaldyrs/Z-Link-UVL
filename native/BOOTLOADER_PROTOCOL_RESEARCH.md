# Bootloader protocol research — v0.1.9 (NO-GO)
Source: original July 23 CPS executable SHA-256 6677766dee106cf143861b888a2c5322d5279af216a32817c8a699f356f59590; disassembly via GNU objdump. VAs are specific to this build, not radio flash addresses. Physical USB tests confirm normal COM13 and bootloader COM16 with flashing LED, then restored normal COM13.

## Reconstructed CPS host state
- At VA 0x140042a6c the waiting-connection slot is referenced; 0x140042a95 selects the read-info slot and 0x140042aa4 sets state 4.
- 0x140042b20 loads literal 00; 0x140042b34 loads C0; 0x140042b4c invokes frame constructor 0x14003c2b0. Constructor at 0x14003c33d calls LRC helper, at 0x14003c437 calls escaping helper, at 0x14003c4c3 uses prefix FE FE EE EF, at 0x14003c53d uses FD suffix, at 0x14003c598 invokes serial send helper. C0 is a static information-path candidate, not hardware-verified.
- 0x14003c7c1 references connection-success label, then 0x14003c870 loads 00, appends a runtime-generated string and 0x14003c899 loads C1; 0x14003c8bf calls the same constructor. Exact session semantics unknown; do not synthesize a C1 request.
- Info processing references device ID, bootloader version/build time, device model, installed firmware/build time and embedded information labels. Static evidence only.
- Update state is distinct (MCU_Program_OP_Update_Firmware_Protocol). No erase/write commands enabled.

## Framing evidence
Original July communication protocol V3.0 explicitly specifies application-mode request and response prefixes, payload/LRC transform +0x80 modulo 256, escape FF followed by low nibble when transformed byte > F9, and two's-complement 8-bit sum of unescaped data only. CPS helpers at 0x14011d260 (sum and negate) and 0x14011bc70 (transform and escape) corroborate reuse in its bootloader construction path. Full bootloader handshake, baud, response semantics and flash mapping remain unverified.

## Next physical read
tools/read_normal_identity.py implements only the documented E0 application-mode model inquiry. It checks VID/PID and requires explicit normal-mode confirmation; never send it to COM16 in bootloader mode. Prints firmware, resource version, model and hardware version; omits UID and serial. V3.0 says 71-byte response but lists fields through byte 81; validate both plausible lengths and report the observed one. Exact MCU may still not be disclosed. No claim that this query backs up calibration. No flash authorization.

## Physical application identity result — 2026-12-05
User's COM13 identity request returned an E1 frame of 91 wire bytes and 84 decoded payload bytes (excluding LRC), valid checksum, UVL-15W prefix, expected firmware string 3.09.21 within first 32 bytes, and expected prefix separators. ASCII 2.5.0 did not match the previously assumed hardware slice. Actual hardware field layout is unresolved. No raw response, UID or serial stored. New marker-only decoder tests possible ASCII and binary 2.5.0 representations at nearby offsets and fixed known MCU names; results remain candidates only. Application-mode transport is physically validated; bootloader C0/C1 commands have not been sent. Flash remains NO-GO.

## Repeat physical identity result
The second 84-byte response again passed LRC, 91 wire bytes. Public firmware marker 3.09.21 at zero-based offset 12, secondary UVL-15W marker at offset 39. Neither ASCII nor binary 2.5.0 appeared in tested hardware window [48,65). None of the five fixed AT32 model strings appeared. The 3-byte secondary marker displacement is a layout clue, not proof that all subsequent fields shift by 3. Exact MCU and hardware revision still unverified. Do not repeat E0 unchanged or send speculative bootloader commands. Next obtain official CPS version/device information and matching factory recovery archive; investigate exact CPS parsing offline. No raw identifiers retained.
