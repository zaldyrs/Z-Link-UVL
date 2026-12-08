# V0.2.45 — September CPS static analysis (NOT FOR FLASH)

Source: operator's TYT_NATIVE_REFERENCE.zip, extracted offline. CPS executable length 11040768 bytes, SHA256 c6002b351424a42bc7d838c9d24ca74b285d53b7b5109eec180425071397b620. Target 3.09.21 .Fir length 990848 and SHA256 c502f9f2220d876cd7cfbb5a0184dc3a5f437c1aa5487dba9cc77a249c5ff4df. All six supplied firmware hashes match previous reference inventory. No execution of CPS or radio access.

## Static observations
GNU objdump -h/-p/-d -w, x86-64 PE image base 0x140000000. .text virtual address 0x140001000, size 0x2723a8. These are Windows virtual addresses, not radio GPIO or flash addresses.
- File loading function extent from PE unwind table: 0x140040800–0x14004108c. QFile::open at 0x14004083a, QIODevice::readAll at 0x140040859, QByteArray uppercase conversion at 0x14004088c, QString left/right calls at 0x14004099a/0x1400409d5, QCryptographicHash::hash at 0x140040a6f (Qt enum 1, MD5). This is consistent with host-side file validation, not proven payload decryption.
- Larger updater function extent 0x14004e9b0–0x1400555c0. Second readAll at 0x14004f846, toHex and uppercase conversion at 0x14004f85c/0x14004f864, QString splitting at 0x14004f9b3/0x14004f9ff and MD5 call at 0x14004faf0. No decoded ARM image established in inspected portions. Full transmit data flow not yet traced, so cannot assert unchanged transfer or radio-side decoding.
- Qt handler registration strings referenced within same updater function: Waiting_Connect at 0x140050104; Read_Info at 0x14005152e, 0x140051e98 and others; Update_Firmware at 0x1400512de, 0x140051f1b and others. These cross-references are not verified safe command sequences or proof that read info is independently callable. Do not start the updater to acquire information.
- SYS_CONFIG.ini declares 1000 channels, 48 bytes each, two VFO records and two call records, programming range 32768–135167 inclusive, read blocks 2048, write blocks 512. Feature flags GPS, BT, WX and FM radio enabled; batch HW fields all zero, not physical MCU identity. These are software settings, not pin assignments or hardware flash capacity.
- ASCII string scan for explicit GPIO, AT32, BK4829, STM32 and Cortex tokens found no usable chip/pin references. Absence in this scan is not proof of absence of hardware information.

## Decision
No MCU GPIO promoted to verified. Existing V0.2.44 pin table remains valid. No speculation from Windows address constants or INI fields. The next evidence requirement is analyzable original application code, an exact-board manufacturer BSP or pin map, or documented non-writing identification. Keep operator radio sealed; no commands, bypass, writes or firmware generated. Original vendor binary, identifiers and local settings not committed.
