# Factory .Fir acceptance investigation — V0.2.11 checkpoint

## Verified source
Re-extracted original July 23 archive using libarchive, no CPS execution.
CPS SHA256 6677766dee106cf143861b888a2c5322d5279af216a32817c8a699f356f59590.
3.03.31 test .Fir 905504 bytes, SHA256 b5ac94f9f196551d9e6296c235dbc888dbec93308a0a7ddd900d0183391d89c3.
3.07.23 .Fir 814048 bytes, SHA256 3b4bc8f8feff871e0ea082a31f99488f411eaefd879903f13bbb7c30d385f6b4.
Both match previous reference hashes. Neither is the installed 3.09.21.

## Additional static CPS evidence
Windows x86-64 virtual addresses (not radio MCU addresses):
- 0x14004203c invokes QByteArray::toHex; 0x140042046 invokes QByteArray::toUpper_helper.
- 0x1400421ae invokes QString::left(32); 0x1400421f6 invokes QString::right(length-32). The 32 hex characters correspond to 16 original bytes.
- 0x14004229e invokes QString::toLatin1_helper; 0x1400422e0 invokes QCryptographicHash::hash with enum argument 1 (Qt MD5).
- 0x14004236f invokes QByteArray::toHex again; 0x1400423c3 appends to QString; 0x140042429 invokes internal transformation routine with length argument 32 and a constant string. Its exact algorithm is unverified; constant not published.
- 0x1400424ac invokes internal comparison; at 0x1400424be an unsuccessful comparison branches away.
This establishes a nontrivial factory container integrity/acceptance check in CPS; no claim that it is cryptographically authenticated, that the payload is encrypted, or that bootloader performs the same check.
Offline checks found no matching simple MD5 prefix over raw, uppercase hexadecimal or lowercase hexadecimal suffix starting at 16,20,24,48,72,512,528,2048,2064. No matching plain SHA1 suffix or CRC32 field in tested boundaries. No acceptance bypass or container generator implemented.

## Practical implications
A linked Z-Link ARM ELF or raw binary is not a valid factory .Fir. The flash map and exact MCU still require hardware evidence. The official TYT download index lists December 3 2026 UVL-15W CPS & FW; the ZIP is not among accessible uploads and direct retrieval from this execution environment failed DNS resolution. Its actual embedded version remains unknown.
July SYS_CONFIG.ini batch update has WRITE_SN=true and VERSION_CHECK=false: do not use batch update for diagnostics.

## Required before first write
1. Obtain manufacturer recovery package for installed 3.09.21 or explicitly confirmed compatible board revision.
2. Verify exact MCU and board, application/bootloader boundaries, and calibration/identity preservation.
3. Establish factory acceptance and supported recovery route; do not patch the updater to bypass checks.
4. Build board-specific startup, verified pin HAL and receive-only test image; prove no transmit enable.
5. Only then generate a supported image and review preflight results.
The previously verified COM13 normal mode and COM16 bootloader enumeration are not proof of rollback or application flash access. No firmware written. NO-GO.

## 2026-12-12 · Independent check of the 3.09.21 stock package

The historical failed arithmetic model in FIR_STAGING_V0250.md remains a negative result for that model. An independent [73Kit verifier](https://github.com/erkanercan/73kit/blob/b11d04fbdd1cd4612b6d02c147bf490a8688de58/modules/update-package/package-integrity.ts) now provides a successful check of the exact stock container. See MOD05_INTEGRITY.json for pinned file hashes. The unchanged 990848-byte file passed. One-bit changes to four separate in-memory copies failed. No changed files were exported.

The [release catalog](https://github.com/erkanercan/73kit/blob/b11d04fbdd1cd4612b6d02c147bf490a8688de58/data/update-catalog/uvl15w.json) has one firmware entry, 3.7.23. Its Image 1.01.00 resource matches our baseline, but its firmware does not. The [transfer evidence](https://github.com/erkanercan/73kit/blob/b11d04fbdd1cd4612b6d02c147bf490a8688de58/docs/research/firmware-flash-language-update-research.md) concerns updating with an existing package. It provides no mapping of 3.09.21 executable functions. A passing package check establishes neither authorship nor bootloader acceptance. No extension to the catalog or update software was made.

To reproduce locally use Node 24 and a separate checkout of erkanercan/73kit at the revision above. Supply the unmodified stock FIR from the review archive. No third-party setup scripts are required.

    node tools/mod05_integrity.mjs PATH_TO_73KIT "PATH_TO_STOCK_FILE.Fir"

The script checks both third-party file digests before loading the isolated verifier. Node may warn that type stripping is experimental. Exit 1 accompanies the completed NO_GO report. Exit 2 means the check failed. This tool has no radio transport or firmware output.

## Full catalog validation · 2026-12-12

Ran the unmodified 73Kit validateUpdatePackage function from modules/update-package/index.ts at b11d04fbdd1cd4612b6d02c147bf490a8688de58 with default options in Node 24 against the four 3.09.21 reference files. No updater connection was created.

| File | Result |
|---|---|
| Original 3.09.21 FIR | unknown-package |
| Font 1.00.03 | unknown-package |
| Language 1.01.20 | unknown-package |
| Image 1.01.00 | image-1.01.00, beta |

The earlier integrity check and this catalog check answer different questions. Unknown-package reflects absence of an approved file hash in that project. It is no indication that TYT CPS rejects the stock file. The image match is no basis to update this unit. Source review of modules/uvl15w-updater/index.ts confirms the transfer path consumes an existing container after its 16-byte prefix and prepares transport blocks. It supplies no application symbol map or build-to-FIR packaging step. Do not reinterpret that boundary as the menu entry point. See TYT_APPLICATION_REQUEST.md for the outstanding vendor questions.
