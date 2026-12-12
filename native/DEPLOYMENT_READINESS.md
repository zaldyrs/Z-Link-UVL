# MOD 0.5 · NO_GO

Target TYT UVL-15W HW 2.05.00 running stock 3.09.21. No installable package, verified patch ranges or proven recovery. Do not start the updater. No factory files are distributed.

## Offline checks

Run `python tools/mod05_readiness.py --docs "20260715091955_6795 (2).zip" --stock STOCK_FOLDER` against an isolated extracted 3.09.21 directory. The script reuses recovery_set_30921.py. It reports expected hashes, missing or mixed resources and the release decision. Exit 1 is intentional while blocked. The checked-in MOD05_PREFLIGHT.json was produced without --stock. Its SHA256 is a8ddf872df65f0906417fc75d4825c91fd2edcc409fb54abd7450b7dd008dc50.

The historical December archive 20261209113542_0107.zip contains several versions. See DECEMBER09_FACTORY_V0272.md. The 3.12.09 FIR and font, language and image files differ. Evaluate that set separately. No new evidence resolves the FIR container or CPS acceptance checks. Obtain a supported executable interface and packaging method before selecting any patch. Verify repeat builds, updater acceptance, allowlisted byte changes and unmodified hardware, protection and calibration paths.

## Recovery and future acceptance

Preserve original files, separate current CPS backups and device-specific records. A programming-area backup cannot establish recovery of calibration, activation or bootloader. Require a vendor-supported restore procedure and demonstrated rollback on matching hardware before deployment. If recovery is needed now, stop and use TYT support. No validated sequence is available here.

After a future authorized deployment verify boot, firmware and resource versions, identity, activation, calibration, channels, zones, scan lists, LCD, keypad, themes, GPS, APRS, Bluetooth, RX and audio against the baseline. Verify TX protections and absence of unintended beacons under approved bench conditions. Stop on any mismatch and follow the previously proven recovery procedure.

## Review ZIP input

The same command accepts `--stock stock-30921-review.zip` from tools/collect_stock_30921.py. Only the four expected files at ZIP root are accepted. The checker verifies sizes and hashes in a temporary directory. Duplicate copies in a directory disqualify a clean inventory. A clean reference inventory cannot authorize installation. Never select this ZIP in CPS.
