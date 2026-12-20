# V0.2.71 — Native firmware development resumed; NO-GO for flash
User changed objective to a native flashable Z-Link image. Keep prior sealed-unit constraint, stock 3.09.21 and independent native firmware architecture. Freeze feature expansion of companion application; it is a useful diagnostic, not a native firmware port. V0.2.70 nine of ten workflows passed, including browser 48427246220. Satellite report workflow 48427246012 failed because the archived synthetic fixture uses historical/future fixed reference t but run() default finished timestamp uses current wall clock. Inject fixture clock only in CI; do not relax validator or change real timestamps. No new physical evidence.

## Latest manufacturer reference
Official listing https://www.tyt888.com/download.html checked Dec 10 2026 contains Dec 9 firmware and Bluetooth update 1013:
- https://www.tyt888.com/uploads/file/20261209/20261209113542_0107.zip
- https://www.tyt888.com/uploads/file/20261209/20261209113454_1044.zip
Archive retrieval unavailable in current web session; exact internal versions, hashes and contents NOT inspected. No claim these provide native source or recovery. Keep September 3.09.21 four-file reference separately. Do not install either update as an information-gathering step.

## Critical path (not a percentage)
1. Exact target evidence: full MCU part/package, flash/RAM geometry, board clocks, reset/startup, display/keypad/RF/audio/PA mapping for hardware 2.05.00. USB Artery VID and FCC V2.5 sample do not establish exact target. See HARDWARE_TARGET_V0243.md, PIN_ASSIGNMENT_V0244.md.
2. Verified application/bootloader/protected calibration and activation ranges, vendor-supported image packaging and acceptance, recovery method for exact board. See FIR_STAGING_V0250.md and PHYSICAL_RECOVERY_V0229.md. No guessed addresses or acceptance bypass.
3. Independent normal-mode A/B codeplug reads plus exact stock reference verification using existing tools/native_deploy_preflight.py. Previous A/B matched but independence not established. Codeplug is not calibration or MCU backup. Offline prerequisites never authorize flashing.
4. Verified board-specific BSP and toolchain, real startup/linker, RX-only image with PA hardware inhibit, test hardware and recovery; do not adapt synthetic engineering_link.ld by guessing addresses.
5. Bench validation and documented rollback without risking sole working radio: dummy load rated above rated RF power, RF power meter, current monitoring and verified physical TX inhibit. Confirm calibration and activation preservation. No TX enable in first RX candidate.
6. Review exact candidate hash, board target and rollback evidence, explicit approval for specific image/device. No flash action now.

## Immediate evidence intake
Download the two Dec 9 packages separately via official site without running CPS or updating radio. Provide archives privately for offline inspection. Existing factory_inventory.py can inspect archive membership and .Fir headers; this is not proof of supported image format. Request manufacturer confirmation of exact MCU and board BSP, supported development/build/packaging method, read-only identity, calibration/activation layout and supported rollback procedure. Manufacturer lists overseas@tyt888.com. No disassembly of user's radio. If manufacturer cannot provide exact data or a separate known-board development reference, native port remains blocked. Do not repeat generic scans on previous opaque .Fir or USB enumeration. No native executable, no flashing permission, no radio I/O.

## Local preflight
Run existing native_deploy_preflight.py with actual paths to separately acquired A/B and extracted stock 3.09.21 reference. Do not invent local filenames, don't pass independent confirmation unless independently acquired. Keep all device backups off public Git. The new gate inventory below is status-only and deliberately cannot authorize flashing.
