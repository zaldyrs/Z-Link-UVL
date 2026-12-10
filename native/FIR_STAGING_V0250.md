# V0.2.50 — firmware staging boundary (NOT FOR FLASH)

Reopened operator TYT_NATIVE_REFERENCE.zip: ZIP CRC PASS and all six SHA256 match previous inventory. Reviewed original September CPS GNU objdump disassembly; no vendor code execution or radio I/O.

## New static data-flow evidence
- CPS field +0x118 contains the uppercase hex representation of the file. At 0x14004f9b3 it extracts the first 32 characters; at 0x14004f9ff it takes the remainder, and at 0x14004fa1c–0x14004fa5f replaces the field with that remainder. At 0x14004fd06–0x14004fd0e the same field is copied to the staging string, which is split at 0x14004fde8–0x14004fe6a into 1024-character chunks and a final remainder.
- Thus the statically inferred staging start is file offset 16, not the previously inferred body offset 2064. For 3.09.21 this gives 990832 staged bytes: 1935 complete 512-byte chunks plus 112 bytes, versus the opaque body inventory of 1931 full blocks plus 112 bytes. This is staging size, not confirmed transmitted packet size or flash layout.
- Transfer call at 0x140052da5 receives its transform parameter from object field +0x188 (copy at 0x140052d69–0x140052d73), not directly from the static literal observed in file integrity validation. Origin/semantics of this runtime field are still unknown.
- Independently modeled the apparent forward arithmetic from the disassembly, using the MD5 of the uppercase hexadecimal remainder and the first 16 parsed bytes of the literal referenced at the validation call. Compared the computed 16-byte result to each original file prefix. Zero of six matched. This negative result does not validate the model, establish the header algorithm or imply a firmware decoder. No parameter values or decoder published.

## Decision
CPS staging path includes the opaque container metadata; nothing establishes that it decodes the native MCU application on the PC. Do not equate the 16-byte validation boundary or 2064-byte inferred body boundary with a target flash address. GPIO evidence unchanged. Exact MCU and board pin map remain unknown. Keep sealed radio, stock firmware and flash lock intact. Next evidence must come from an analyzable MCU application or exact-board BSP; do not keep repeating generic byte scans.
