# V0.2.43 — sealed-unit hardware target (NOT FOR FLASH)

Operator constraint: no opening or disassembly of the user's UVL-15W. Supersedes any earlier suggestion to inspect the operator's internal PCB. Keep stock 3.09.21 in service and use existing hardware information and external evidence only.

## Target and evidence
- Operator-reported hardware 2.05.00; previously observed USB 2E3C:9900 and EDG1 V2 programming layout.
- FCC ID 2BLTR-UVL15W, test report TZ0428260401FRF02 issued 2026-05-22, page 4, independently inspected 2026-12-09: certification sample UVL-15W hardware BKUV15L V2.5, software 2.8.8, nominal battery 11.1 V, BLE 1/2 Mbps. This corroborates the revision family but does not identify the exact MCU or prove component equivalence to the operator's unit.
- Report: https://device.report/m/bd44bccbd2d1cef1e8cd3b1a535ba1678034b25c769cf51b996c756cb0f043ca.pdf
- USB vendor and BK4829 external laboratory evidence remain leads only, as documented in AT32_MCU_RESEARCH.md and HARDWARE_EVIDENCE_V0212.md.
- Exact MCU, memory capacity, application address, pin map, physical TX interlock, calibration and rollback remain unknown. No guessed target linker or flashable binary.

## Non-invasive work
1. Reuse existing normal-mode identity, stock CI-T evidence, USB enumeration, original CPS static analysis and historical upgrade logs. Do not enter a new update session to obtain information. No probing of undocumented flash addresses or debug commands.
2. Consult certification exhibits and manufacturer for exact part number, board pin mapping, supported SDK and recovery boundaries. If unavailable, leave the native physical port blocked.
3. Existing synthetic ARM build and native host tests remain the development path; improve host-independent features or companion stock radio integration only within already verified interfaces and explicit operator approval for any live control.
4. Retain V0.2.42 codeplug comparison and original preflight. Latest operator report shows matching A/B payloads; independent read provenance and final consolidated preflight remain pending. No full firmware/calibration backup implied.

No physical radio operation or native firmware authorization. No raw device data included.
