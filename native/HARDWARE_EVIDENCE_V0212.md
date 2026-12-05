# V0.2.12 hardware evidence
2026-12-05. No firmware flash or live hardware test in this checkpoint.

## New public sources
- Viva-Telecom report 243, 17 March 2026, TYT UVL-15W V3.03.12, original PDF https://manuals.plus/m/e5a7e9b6e82811ea79b87d9f31ac55c064b869720e272087eba35c4271c7e1c2.pdf : identifies Beken BK4829 RF path. Not confirmation for the user's individual hardware revision, and does not establish RF chip count.
- Beken DS-BK4829-E01 V1.0, 2023-05-26, https://manuals.plus/m/b03fb6dba016158ab9f4b5b3d1aeb1d9ea178efc44cc11c2c08398621553cdc9.pdf : sections 1 and 2.9 establish half-duplex chip architecture, 18–580 and 760–1160 MHz chip ranges, 3-wire MCU interface (chip pins 25 SCK, 26 SCN, 27 bidirectional SDATA), max 8 MHz clock. These are IC pins, not TYT MCU pins. Chip-level range is not radio-level coverage. Do not transplant BK4819 register tables without verification.
- FCC ID 2BLTR-UVL15W confidentiality request dated June 5 2026: https://device.report/m/4544d91b2abd00d422b40f85d4292f5fd243a1ec07847f9d5a7efdc6f5981551 . Manufacturer requested confidentiality for schematics, block diagram, operating description and parts lists. Public certification index does not supply those documents.
- December 3 package still listed by third-party firmware index https://updatemystuff.com/tyt/uvl-15w/firmware/20261203 ; index does not host firmware or specify internal version. Actual ZIP still absent from available local files.

## Stock receiver benchmarks (external lab, not Z-Link tests)
12 dB SINAD: 145 MHz FM -124 dBm, 434 MHz FM -122 dBm, 120 MHz AM -120 dBm, 300.2 MHz FM -122 dBm. These are reference observations, not guaranteed acceptance limits. Record stock measurements on same unit, setup and mode before comparing custom firmware. No TX testing in first image.

## Next physical gate
Ask manufacturer for exact MCU/board revision, application start and length, protected calibration ranges, supported custom image packaging and recovery for installed 3.09.21. With no-disassembly constraint, inspect stock Radio INFO and official CPS read-information view first, redact UID/serial. If no evidence, qualified bench inspection and documented read-only recovery path required. Do not guess pin assignments, flash address, register initialization, dual-receiver count, or PA-disable state. No hardware write authorization. Existing synthetic ARM link is not a bootable radio image.
