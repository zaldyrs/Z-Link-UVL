# MOD 0.5 · NO_GO

Target TYT UVL-15W HW 2.05.00 running stock 3.09.21. No installable package, verified patch ranges or proven recovery. Do not start the updater. No factory files are distributed.

## Offline backup check for Windows

Keep the radio disconnected. The [stock-only report](MOD05_FLASH_STATUS.json) confirms all four stock files matched. The private backups were unavailable here. The earlier [local report](LOCAL_RECOVERY_V0276.md) recorded an out-of-range scan entry, a duplicate and a bitmap disagreement in both copies. Keep both originals unchanged.

[Download the branch ZIP](https://github.com/zaldyrs/Z-Link-UVL/archive/refs/heads/dev/mod05-stock-native.zip), extract it and open PowerShell in the folder containing tools. Replace the example paths with the actual local files.

```powershell
py .\tools\mod05_preflash.py "$HOME\Downloads\stock-30921-review.zip" --backups "$HOME\TYT-Backup\backup_A.img" "$HOME\TYT-Backup\backup_B.img"
```

This read-only check always reports NO_GO. Exit 1 means the check completed. Exit 2 means input failed. Matching payloads can share errors and cannot prove firmware recovery or calibration preservation.

## Offline checks

Run `python tools/mod05_readiness.py --docs "20260715091955_6795 (2).zip" --stock STOCK_FOLDER` against an isolated extracted 3.09.21 directory. The script reuses recovery_set_30921.py. It reports expected hashes, missing or mixed resources and the release decision. Exit 1 is intentional while blocked. The checked-in MOD05_PREFLIGHT.json includes the verified stock review ZIP and both historical resource checks. Reproduce with `python tools/mod05_audit.py --docs "20260715091955_6795 (2).zip" --stock stock-30921-review.zip`. Its SHA256 is d9295a6017661e87a441eb3d8e367ac2276b8bbc64c4350249dac5e4f0c17180. Exit 1 reflects NO_GO. The stock inventory passed. No candidate files are exported.

The historical December archive 20261209113542_0107.zip contains several versions. See DECEMBER09_FACTORY_V0272.md. The 3.12.09 FIR and font, language and image files differ. Evaluate that set separately. No new evidence resolves the FIR container or CPS acceptance checks. Obtain a supported executable interface and packaging method before selecting any patch. Verify repeat builds, updater acceptance, allowlisted byte changes and unmodified hardware, protection and calibration paths.

## Recovery and future acceptance

Preserve original files, separate current CPS backups and device-specific records. A programming-area backup cannot establish recovery of calibration, activation or bootloader. Require a vendor-supported restore procedure and demonstrated rollback on matching hardware before deployment. If recovery is needed now, stop and use TYT support. No validated sequence is available here.

After a future authorized deployment verify boot, firmware and resource versions, identity, activation, calibration, channels, zones, scan lists, LCD, keypad, themes, GPS, APRS, Bluetooth, RX and audio against the baseline. Verify TX protections and absence of unintended beacons under approved bench conditions. Stop on any mismatch and follow the previously proven recovery procedure.

## Review ZIP input

The same command accepts `--stock stock-30921-review.zip` from tools/collect_stock_30921.py. Only the four expected files at ZIP root are accepted. The checker verifies sizes and hashes in a temporary directory. Duplicate copies in a directory disqualify a clean inventory. A clean reference inventory cannot authorize installation. Never select this ZIP in CPS.

## FIR comparison

Run `python tools/mod05_locations.py stock-30921-review.zip` to reproduce MOD05_LOCATIONS.json. Optional `--candidate path.Fir` compares against the exact archived FIR. The tool reports changed bytes and contiguous runs for equal-sized inputs. The approved application range list is empty, so every difference is unapproved. Identical input is stock. Exit 1 means NO_GO, exit 2 means input error. There is no firmware export, signature verification, updater acceptance or hardware validation in this tool.

Stock package integrity passed a separate offline check recorded in MOD05_INTEGRITY.json. The external catalog excludes this firmware version. See FIR_ACCEPTANCE_RESEARCH.md. The deployment decision remains NO_GO.

Two local engineering links produced identical synthetic ELFs with 47592 text bytes, 80 data bytes and 27672 BSS bytes. These totals exclude physical drivers, stack, heap and satellite buffers. They do not establish free space in the stock application. The new emulated display check passed. No verified executable range, stock integration, supported repackage or rollback evidence was added.

The application-only library passed a host versus emulated ARM comparison of 24 synthetic frames, including channel 1000 and zone navigation. The test uses caller-owned mock data and synthetic addresses. Neither a vendor-linked executable nor a compatible updater file has been generated. No change to release authorization.
