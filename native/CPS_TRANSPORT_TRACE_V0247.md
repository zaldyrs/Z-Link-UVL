# V0.2.47 — CPS transport call-path evidence (NOT FOR FLASH)

Reopened operator-supplied TYT_NATIVE_REFERENCE.zip in the analysis environment. ZIP integrity test passed; all eight extracted file SHA256 hashes recorded locally. All six .Fir hashes match the earlier inventory. September CPS SHA256 c6002b351424a42bc7d838c9d24ca74b285d53b7b5109eec180425071397b620. Static GNU objdump -d -w and -p; no execution of CPS or hardware access.

## Direct call path
- 0x1400480c9–0x140048109 indexes the staged chunk list and copies a string reference.
- 0x14004811c invokes forward transformation wrapper 0x14009e960. Its output is appended during packet construction (QString::append import at 0x140a529a0; call 0x1400482ec).
- 0x14004844e calls 0x1400456c0, which invokes further processing at 0x14004574d and 0x140045847, then calls serial routine 0x140129220 at 0x1400459a8.
- The latter serial routine was identified in V0246 as using QByteArray::fromHex and QIODevice::write. This is a static call path; successful execution, exact on-wire content and complete data dependence are not established.
- A separate chunk-selection path at 0x140052d78–0x140052d91 also calls the forward wrapper at 0x140052da5. Linear disassembly identifies four direct calls to forward wrapper: 0x140040ba7, 0x14004811c, 0x14004fc22, 0x140052da5. Reverse wrapper at 0x14009dee0 calls reverse core, but no direct calls to that wrapper were found in the linear scan. Indirect calls cannot be excluded.
- All listed addresses are Windows PE virtual addresses, not MCU addresses. The forward wrapper is used in both integrity and transfer preparation; no evidence yet that it decodes the .Fir application body.

## Negative-control observation
The six opaque bodies from offset 2064 onward contain respectively 1, 0, 0, 1, 2, 1 aligned LE32 values in the narrow illustrative register-address range 0x40020000–0x40023fff. Random 32-bit data of these sizes would yield about one such hit per file. This is not an exact-board register range, and the isolated hits do not establish executable code or GPIO access.

## Decision
No plaintext MCU image, exact MCU identification, or physical GPIO assignment recovered. No claim that further host transport analysis alone will establish board pins. Require an analyzable original MCU application or exact-board BSP/schematic from a supported source. Keep radio sealed and stock 3.09.21 in service; flash gate remains false. No vendor binaries, transformation parameters, radio commands or guessed board definitions committed.
