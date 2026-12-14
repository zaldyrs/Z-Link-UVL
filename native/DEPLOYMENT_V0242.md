# V0.2.42 — codeplug evidence checkpoint (NOT FOR FLASH)

## Verified software
- Read-only pair analyzer: tools/codeplug_pair_audit.py; CI run 48082720925 passed synthetic fixtures.
- Baseline native engineering build remains V0.2.41. No target-specific executable, radio write, calibration extraction, or physical recovery test.

## Operator-provided aggregate report
Four 100 KiB V2 programming payloads, each with 165 active channel records. Pairwise changed bytes:
| Pair | Changed |
|---|---:|
| Historical 1 / Historical 2 | 66 |
| Historical 1 / A | 113 |
| Historical 1 / B | 113 |
| Historical 2 / A | 49 |
| Historical 2 / B | 49 |
| A / B | 0 |

All active and unused channel records, validity and zone/scan membership regions matched across all six comparisons. Historical differences occur in VFO, status, settings and unclassified areas. The latest A/B pair matched every byte. Earlier A/B preflight reported 41120 differences; current hashes and acquisition history were not provided with the latest report, so the change cannot be explained yet. Preserve all original files; do not infer independent acquisition from matching bytes or distinct paths.

Codeplug payload consistency: reported PASS for latest pair.
Independent reads: operator attestation required for current pair.
Consolidated offline preflight: pending rerun on current files.
Recovery candidate: earlier four-file reference match, not independent authenticity or physical recovery.
Calibration/activation preservation: unverified.
Physical flash permission: FALSE.

No raw backups, device identifiers, personal paths or vendor firmware included here.

## V0.2.43 target evidence
Do not duplicate existing synthetic ARM build, UI, BK4829 abstraction or satellite services. Advance only on positive hardware evidence. See AT32_MCU_RESEARCH.md, HARDWARE_EVIDENCE_V0212.md and PHYSICAL_RECOVERY_V0229.md.

| Gate | Required evidence | Status |
|---|---|---|
| MCU | Full readable part marking or manufacturer confirmation for HW2.05.00 | Open |
| Memory | Exact MCU flash/RAM geometry, board storage, application and bootloader boundaries | Open |
| Board | Verified clocks, reset/startup and LCD/keypad/RF/audio/PA control pin mapping | Open |
| Image | Manufacturer-supported custom image packaging and acceptance | Open |
| Recovery | Documented supported rollback, calibration/activation retention and bench recovery verification | Open |
| RX interlock | Verified physical TX inhibit and bench setup | Open |

USB VID 2E3C is an Artery lead, not proof of main MCU part. Do not assume pin assignments, use a synthetic linker map on hardware, bypass container acceptance, or start an updater solely for information. Continue using factory V3.09.21. If vendor cannot supply a part number, qualified technician inspection of unpowered hardware with consent is the next evidence route.

### Manufacturer request
For UVL-15W hardware 2.05.00, firmware 3.09.21: please provide the exact main MCU part number/package and memory specifications, supported firmware development SDK and application image format, board pin map (display, keypad, RF, audio and PA control), and documented recovery procedure that preserves device-specific calibration and activation data. Is there a supported read-only hardware identification method or evaluation board for receive-only development?

### Operator checkpoint
Confirm the current A/B images are separately downloaded from the same radio, then rerun existing native_deploy_preflight.py with those images and the stock directory. Record current hashes locally. Do not weaken preflight to account for historical differences. Even an offline PASS is not flash approval.
