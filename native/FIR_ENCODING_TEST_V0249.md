# V0.2.49 — shared-sector encoding hypotheses (NOT FOR FLASH)
Offline analysis of operator-supplied TYT_NATIVE_REFERENCE.zip, using Python zipfile, hashlib and NumPy. ZIP CRC integrity passed; all six Fir hashes and CPS SHA256 match the V0245/V0247 references. No CPS execution or radio access.

## Test 1: repeating-XOR hypotheses
For each of the six firmware bodies beginning at file offset 0x810, test the unmodified body and ten variants. The five candidate repeating byte sequences were the common 512-byte sector at 0x1a610, the common 1024-byte header at 0x410, each 512-byte half of that header, and the per-version 512-byte region at 0x210. For each, XOR the body with the sequence repeated from body offset zero, and test both the result and its bitwise complement (zero/FF padding hypotheses).

Scan aligned little-endian 32-bit words in windows of 16: require an eight-byte-aligned initial stack in 0x20000000..0x20100000 inclusive; odd reset vector in 0x08000001..0x083fffff; at least 14 of the subsequent 15 words zero or odd pointers within that flash range, with at least four nonzero pointers. Result: zero candidates across all 66 scans (6 raw, 60 transformed). This rejects only the tested simple hypotheses under this heuristic; it is not proof of encryption, cipher type, MCU family, or absence of an application with a different vector layout.

## Test 2: literal CPS template matching
Search the original September CPS executable (11040768 bytes, SHA256 c6002b351424a42bc7d838c9d24ca74b285d53b7b5109eec180425071397b620) for the full common header, common body sector, and target variable header in raw bytes, lower/upper ASCII hex and lower/upper UTF-16LE hex. Also search for each aligned 16-byte fragment of each region in raw form.
Result: no matches, including 0/64, 0/32 and 0/32 raw fragments respectively. Does not rule out derived/compressed templates or runtime construction.

## Test 3: target sector inventory
Target 3.09.21 body: 988784 bytes, 1931 full 512-byte sectors and 112 trailing bytes. There are 1927 distinct full sectors and only one repeated sector group (five identical copies, four repeats beyond first occurrence). File offsets 0x19e10, 0x1a010, 0x1a210, 0x1a410, 0x1a610. Repetition is not proof of an erased flash region or actual MCU address.

## Decision
No new verified GPIO or MCU part. Simple repeated-mask and literal-host-template paths have now been tested; do not recycle them without new evidence. Exact-board supported BSP, pin table, or analyzable native application is the critical dependency. Existing application and host simulation remain independent of the physical port. Keep user unit sealed, stock firmware in service, flash gate false. No vendor binary, key, radio command, or firmware image committed.
