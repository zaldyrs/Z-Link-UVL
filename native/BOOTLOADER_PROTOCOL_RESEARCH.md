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
