# V0.2.75 — pre-flash sanity audit (NO-GO)

Scope: TYT UVL-15W HW2.05.00, stock 3.09.21, sealed operator device. Native Z-Link RX Alpha, not companion PWA. Audited current 1dd0d3c source and prior exact evidence. All three v0.2.74 CI workflows passed (48480260725 native flash gate, 48480260662 native panel integration, 48480260680 ARM engineering link). These are host/mock and synthetic link evidence only. No device interaction.

## Findings and corrections
- Old native_deploy_preflight checked byte length/equality and operator confirmation but did not require the known V2 marker. Two equal zero-filled 100 KiB images could pass. Now reuse codeplug_layout_audit, require both unambiguous V2 markers, keep exact payload equality and same-file rejection; record structural diagnostics, private file/payload SHA256, UTC and operator claim separately. Layout marker is necessary not sufficient: no cryptographic device provenance, calibration, activation or restore proof. Structural counters are reported, not silently treated as proof; review anomalies manually.
- Missing/unreadable backup previously prevented checking stock folder. Both lanes now independently report failures, no private paths printed for those errors. Offline PASS still never authorizes flashing. Tests exercise blank equal pair, missing file, separate stock failure, valid fixture, duplicate and changed images.
- Original FLASH_READINESS is historical; use this audit and native_flash_gate.py as current status. December09 package contains exact stock candidate; no supported custom image or target MCU/BSP.
- ARM engineering link uses synthetic 0x10000000/0x30000000, not target addresses. No vectors, reset startup, interrupts, clock setup, memory reservations, stack/heap bound, or actual watchdog. No board port, no image acceptance. Existing diagnostics are logical 240x320 and mock hardware only.

## Mandatory first-flash gates (all apply to exact candidate/device)
| Gate | Required acceptance evidence | Status |
|---|---|---|
| G0 Baseline | Record stock model/revision, firmware and resource versions, normal USB identity, current receive/audio/LCD/keypad behavior, power/current baseline; retain serial/activation locally | Partial, historical |
| G1 Backup | Independent A/B CHIRP acquisitions, V2 audit, SHA256, compare 100 KiB payload, review anomalies; retain immutable originals and separate backup copy | Pending |
| G2 Target | Exact MCU/package, flash/RAM, clock/reset, verified board GPIO and power/PA inhibit, LCD/RF/audio wiring, startup defaults | Blocked |
| G3 Protected regions | Supported application/bootloader layout, resource bank mapping, calibration/identity/activation backup or documented preservation, all erase/write boundaries | Blocked |
| G4 Recovery | Exact 3.09.21 four-file candidate hashes, compatible CPS/driver, documented recoverable update/rollback and successful recovery on matching test unit; compare calibration and activation before/after | Reference hashes only |
| G5 Real build | Board-specific startup/vector/interrupts/linker, memory map and static + worst-case stack/heap budget, clock/watchdog/fault handling, verified safe pin defaults, no flash/storage writes in first diagnostic | Blocked |
| G6 Release | Supported container/acceptance; reproducible build/toolchain record, source commit, SHA256 of exact image; independent review of actual target image/sections and write bounds; synthetic ELF not allowed | Blocked |
| G7 Bench | Matching test hardware (not sole working radio), stable supply/battery, suitable cable, rated 50-ohm load and RF power measurement, current monitoring; verified physical TX inhibit effective from power-on/reset/fault | Pending |
| G8 Execution | Documented update steps, failure/recovery plan, known safe stop behavior; verify identity/hash immediately before procedure; specific operator approval; no auto retries | Blocked |
| G9 Post-flash | Observe startup/current/RF, then display and non-PTT keys, then independently gated muted RX, controlled receive test, audio and peripherals; regression and recovery verification | Future |

## Abort decision points
Before writing: any unresolved G0–G8, wrong hardware/image/hash, unknown write range, unavailable recovery or failed physical inhibit => no start. During approved future procedure: unexpected RF/power/current or loss of interlock => follow predetermined bench emergency safety plan; updater timeout/disconnect/error => no retry, no improvised power cycle, preserve logs, follow documented manufacturer recovery for the actual state. Do not promise a universal mid-flash abort or power-loss behavior. After programming: failure to boot, abnormal current, display/identity mismatch, lost calibration or activation => stop progression and use proven recovery; no TX testing. Successful boot is evidence only for exercised interfaces, not PA mapping or untested GPIO.

## Parallel work and user action
A: current local backup audit (no radio I/O). B: exact-board BSP, application format and recovery documentation from manufacturer/matching development reference. C: inventory bench/test hardware, existing baseline evidence, preserve original stock. D: only after B/G3/G4 positive evidence, implement real BSP/startup and independently review candidate. No additional speculative UI features, byte scans or firmware flashing. Keep sealed unit. No need to repeat already recorded USB mode enumeration solely for evidence. To run local audit: `py tools/native_deploy_preflight.py --first "ACTUAL_A_PATH" --second "ACTUAL_B_PATH" --stock "ACTUAL_EXTRACTED_STOCK_DIRECTORY" --confirm-independent-reads`. Use flag only if separately acquired from same radio; paths must be actual. Keep report/private hashes local. Output exit 0 means offline prerequisites only, not flash approval. `py tools/native_flash_gate.py` remains NO_GO.

No new native image or hardware evidence. No physical operation or modification. Next decisive input remains exact MCU/BSP and vendor-supported image/recovery information; no invented GPIO or application address.
