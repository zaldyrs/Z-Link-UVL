# UVL-15W native firmware flash readiness — v0.1.3 (historical)

Current gate: [V0.2.75 pre-flash sanity audit](PREFLASH_SANITY_V0275.md). Later December recovery candidates are documented in DECEMBER09_FACTORY_V0272.md. This original note is preserved as historical evidence.

**NO-GO: no native executable or flashable image exists yet.** No physical radio operation performed.

## Evidence inspected
- July 15 TYT communications protocol V3.0: normal programming is limited to external SPI flash 0x8000 through 0x20FFF (102400 bytes). Device identity has a 12-byte CPU UID, which is not sufficient to identify the MCU. No full MCU or calibration backup protocol established.
- July 23 factory archive: 3.03.31 test and 3.07.23 .Fir, 905504 and 814048 bytes respectively. Both contain readable version strings at 0x18; opaque high-entropy content, no verified application base address or container acceptance mechanism. Neither is a verified rollback image for firmware 3.09.21.
- July 23 Operation instruction.docx: hold PTT and top orange button while powering on for factory MCU update mode; flashing indicator. Compatible graphic/language updates required at certain version transitions. Do not initiate update until recovery and calibration preservation are established.
- Static CPS inspection (x86-64 Qt Windows executable) found separate MCU_Program_OP_Read_Info_Protocol and MCU_Program_OP_Update_Firmware_Protocol strings; these are research leads, not verified wire commands.
- FCC internal photographs (report TZ0428260401PH03, exhibit 9378978), photos 10 and 12, show LCD PCB V2.5 and a processor beneath shield. Exact MCU marking unresolved at rendered resolution; sample board correspondence to individual radio unverified. https://device.report/m/356e95223e95c870351fce755d6c9bbf6cae787b25dcc9a66a4d76a846870f48.pdf
- December 3 official packages are listed at https://www.tyt888.com/download.html but archive contents were unavailable during this review.

## Required gates
1. Identify exact MCU and board revision, clock, pin mapping, LCD, RF, GPS, storage, power and PA control.
2. Determine verified MCU flash map, application start/size, bootloader acceptance rules.
3. Establish exact recovery image or documented compatible rollback and safe bootloader recovery.
4. Preserve device-specific RF calibration, serial/activation and settings with verified backup or documented no-overwrite boundaries. CHIRP is codeplug only.
5. Build target-specific minimal receive-only application; PA disabled by verified hardware mapping; host tests and bench verification. No assumption that native/zsat_reader.c is executable radio firmware.
6. Verify safe update and recovery on suitable test hardware; measure RF characteristics before enabling TX.

## Non-writing next hardware test
Independent second CHIRP read (compare 100 KiB payload only; investigate changed bytes). Enumerate Windows USB VID/PID in normal mode, factory update mode and restored normal mode. No serial commands or CPS Start/Update. Keep device identifiers, raw backup and calibration private. Bluetooth data transport remains separate from MCU firmware flashing.

The satellite pipeline and browser updater continue independently. ZSAT is not a factory .Fir or .DAT.
