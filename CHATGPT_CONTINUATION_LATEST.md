# Current handoff · 3.09.21 stock set verified · NO_GO

2026-12-13 · See native/MOD05_FLASH_STATUS.json and native/DEPLOYMENT_READINESS.md for the offline check. Private backup diagnostics tested with synthetic fixtures only. No patch or installable image verified.

The 2026-12-12 upload stock-30921-review.zip supersedes earlier requests for files. All four SHA256 values and sizes match. No further upload of the same stock data is needed. Keep vendor binaries private. See native/MOD05_PREFLIGHT.json and native/DEPLOYMENT_READINESS.md. The review archive is for analysis only.

Two audits matched byte for byte. Historical MOD 0.3 and MOD 0.4B builds reproduced in memory. All 16 host C programs and 58 Python cases passed. No device operations. The next dependency is a verified application interface and TYT-supported packaging route for 3.09.21. The 2064-byte size delta supplies no executable offset. Require reviewed patch ranges, updater acceptance and proven rollback before deployment. Do not repeat failed generic decoding attempts.

## Earlier milestones (historical)

### Z-Link UVL · 2026-12-12

Continue on dev/mod05-stock-native from the latest commit. Preserve the 3.09.21 stock implementation. The base before this milestone was 8c1e4e8. No radio I/O, device changes or release artifacts.

1. Host milestone completed. Nine routes, shared palette, satellite filters, GPS grid, station details, memory navigation, RSSI snapshot and staged sync views. See native/FEATURE_STATUS.md for outstanding work.
2. July documentation verified. Read native/MOD05_APPLICATION.md before interpreting settings. The July mask overlaps scan list 27 on layout 2. Keep layout 2 limited to display previews until version-specific evidence arrives.
3. Local regression passed for 16 C programs under UBSan and 53 Python unittest cases, including observer, CI-T simulation, codeplug, identity and recovery checks. The July documentation report reproduced byte for byte. Tests used synthetic fixtures and archived data.
4. Operator reports cover earlier language resources through MOD 0.3. MOD 0.4B remains offline. No MOD 0.5 hardware acceptance.
5. Next obtain the original December archive or matching extracted 3.09.21 set and rerun native/DEPLOYMENT_READINESS.md. Seek a documented executable, application ABI and packaging path. Avoid repeated failed decoding attempts. Stock hashes alone cannot clear the gate. NO_GO.

## Alternate factory source confirmed in historical records

RECOVERY_BASELINE_V0228.md identifies 20261203161545_3690.zip as another source for all four exact 3.09.21 files. The 32 MiB transfer limit prevented a fresh comparison of this upload. The 0096 Bluetooth package is separate. The 1346 ZIP passed CRC and contains activation and language instructions only.

From the folder containing the December 3 archive and the standalone script, run `py collect_stock_30921.py`. Upload stock-30921-review.zip for offline verification. The collector reads nested ZIPs, checks all four hashes and excludes other versions and programs. Synthetic nested ZIP tests passed on Linux. Actual package and Windows execution remain unverified. No flash authorization.

## Session preferences, GPS motion and APRS history

Host regression passed after adding configurable shortcuts, grid visibility, all 37 TYT time offsets, RMC motion and bounded position history. The preflight report remains unchanged. No native device writes. See native/MOD05_APPLICATION.md for controls. The 3690 upload still exceeds the executor's transfer limit and no individual stock files were visible. Historical hashes remain references. The original application interface, accepted repackaging and physical rollback remain unresolved. NO_GO.

## Pre-flash review · NO_GO

The MOD 0.5 preflight now accepts the small collector ZIP directly and flags duplicate stock copies. Repeated documentation-only runs produced identical manifests. No accessible stock set, verified patch, supported repackaging, updater candidate or proven physical recovery. Leave the radio in normal mode. No radio I/O performed.

## Latest patch search · NO_GO

MOD05_LOCATIONS.json records zero hits across 32 exact UI resource patterns. See MOD05_APPLICATION.md for scope. No verified application ranges or modified FIR. Baseline comparison matched. Four single-byte in-memory changes were rejected. The stock audit reproduced exactly. Local regression passed for 16 C programs and 60 Python tests. No on-device tests. Seek version-matched application symbols or a documented UI extension and supported packager before further patch work.

## Latest integrity milestone · 2026-12-12

Read native/FIR_ACCEPTANCE_RESEARCH.md and native/MOD05_INTEGRITY.json. An independent stock integrity check now passes. Four altered copies failed validation in memory. Repeating the earlier failed integrity experiments is unnecessary. The missing evidence remains an exact 3.09.21 application mapping and supported packaging plus physical recovery. The previously reviewed September CPS alone does not resolve those dependencies. No radio access, candidate or flash approval.

## Full updater catalog check

The 73Kit parser rejected the original FIR, font and language as unknown-package. Only the image was catalogued. See FIR_ACCEPTANCE_RESEARCH.md. The separate internal integrity result still stands. No application patch point or generated FIR. TYT_APPLICATION_REQUEST.md is an unsent vendor inquiry. Do not retest the same inputs without new evidence.

## Latest · ARM display correction and container comparison

The reduced C runtime defect was reproduced against 6a14114 and fixed. Twenty synthetic host and emulated ARM frames matched, 16 host C programs and 61 Python cases passed, and the original stock audit and integrity reports reproduced exactly. The repeated sector starting at file offset 0x610 also occurs five times beyond the length split. It supplies no approved patch space. See FIR_STRUCTURE_V0248.md and MOD05_APPLICATION.md. No further stock upload needed. Application mapping, supported package generation and physical rollback still block deployment.

## Latest · Stock interface and application-only link

The read-only zstock interface connects the nine-item menu to the 1000-slot factory stream. Radio returns control to the owner. Tests covered both layouts, group wraparound, failed reads and unchanged input. The synthetic ARM test now links libzlink_ui_review.a directly. Two GCC 14.2.1 builds matched. All 24 frame comparisons, 17 C programs and 61 Python cases passed locally. See MOD05_APPLICATION.md. No stock patch point has been established. Do not flash the archive, the ELF or the stock review ZIP.

## Standalone source review milestone

The isolated kit built without zboard.h or zrx.h. The archive and two ARM library builds reproduced locally. All 24 frame checks matched. The stock overlay now skips simulated PF editing. The kit is a source handoff, never input to CPS. No vendor ABI, executable patch location, supported FIR generator or rollback test was obtained. No new stock upload is needed.
