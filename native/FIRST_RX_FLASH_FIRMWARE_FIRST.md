# First native RX flash — firmware-first evidence review (2026-12-11)

Engineering baseline v0.2.78 / 00b5c98 remains unchanged; documentation checkpoint only. Operator requests independent development without contacting TYT, and the working radio remains sealed. No radio I/O performed.

## Source evidence
Operator-uploaded FCC internal photographs, report TZ0428260401PH03, page 6 photo 12 (original extracted image 1049 x 787). Re-inspected the full photo and enlarged MCU marking. ARTERY logo and BKUV15L LCD V2.5 silkscreen readable. The complete MCU order code is not reliably readable. A leaded quad-flat package is visible; do not establish exact pin count or memory geometry from this image. CLK, SIO, GND and 3.3 pad labels are visible; these are not proof of electrical continuity, debug availability, or a safe attachment procedure. Photo 11 LCD ribbon TD7666 does not identify controller. Public Artery AT32F403A (https://www.arterychip.com/en/product/AT32F403A.jsp), AT32F435 (https://www.arterychip.com/en/product/AT32F435.jsp) and AT32F437 (https://www.arterychip.com/en/product/AT32F437.jsp) families include overlapping package options and differing flash/SRAM configurations. Do not select a target from package/logo alone. Public photo source https://fccid.io/2BLTR-UVL15W/Internal-Photos/09-UVL-15W-Internal-Photos-9378978. No proprietary file or photo committed.

## Firmware-first decision
A separate schematic is not mandatory if an analyzable, correctly attributed stock MCU executable yields verified startup/register writes and peripheral configurations. Existing CPS disassembly is Windows host code, not target firmware. FIR_ACCEPTANCE_RESEARCH and FIR_STAGING_V0250 establish host integrity and staging evidence but not a decoded target application, accepted custom image or write boundaries. No PIN prompt does not establish absence of firmware validation. Do not patch acceptance, attempt unknown bootloader operations, change option bytes or disable protections.

Next useful input is a legitimately available plaintext target ELF/BIN/HEX or matching exact-board SDK; alternatively a matching spare development board with documented, permitted read-only debug access and proven recovery. Keep working radio closed. Do not infer GPIO or addresses from another model. If neither source exists, no evidence-based native build is possible under current constraints.

## Minimal first release acceptance
1. Exact target and independently corroborated application/erase boundaries, startup/vector, clock, watchdog and GPIO reset states; protect bootloader, factory calibration and activation.
2. Native image implementing verified TX inhibit before peripheral initialization; only required LCD/keypad/diagnostics and RX, no autonomous transmit paths. Confirm hardware PA remains inhibited through startup, reset and fault states on matched test unit.
3. Build reproducibility and inspect executable section/segment sizes, vectors and actual packaged image against permitted write ranges; verify accepted packaging and authentication via supported mechanism.
4. Preserve stock package and private backups. Independent acquisition is operator-confirmed only when explicitly attested; scan group 23 inconsistency remains unresolved. A/B codeplug is not calibration backup. Prove rollback on matching test unit.
5. Bench: rated 50-ohm load, RF meter, current monitoring and stable supply; record same-device stock receive/audio and resource baseline before first write. Approve exact binary hash, target and documented procedure. Abort on unexpected current/RF, updater failure, mismatch or boot fault; follow verified recovery procedure rather than improvising.
6. Verify first boot, no unintended RF, receive/audio/keypad/display, protected data and controlled recovery; freeze baseline before incremental updates.

## Status
STEP 81 local 3 tests pass; CI 48559388127, 48559388160, 48559388214, 48559387977 all success. Complete stock candidate hashes match; no physical rollback proof. No flashable image. NO_GO. No further generic simulated checks or version bumps requested to substitute for missing evidence.
