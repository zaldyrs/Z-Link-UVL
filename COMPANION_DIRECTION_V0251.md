# V0.2.51 — stock TYT companion-first direction

Operator decision: preserve and reuse factory TYT functionality. Target UVL-15W HW2.05.00, stock 3.09.21. Unit remains sealed. Native application replacement is deferred research, NOT FOR FLASH.

## Ownership
Stock firmware owns boot, LCD, keypad, RX/TX, RF calibration, audio, GPS, Bluetooth, APRS, spectrum and safety. Z-Link owns external TLE/catalog updates, observer pass calculation, Doppler planning, radar and dashboard. ZSAT is not a TYT data or firmware format. No factory TLE upload is established.

## Reuse
- Existing satellite workflow and browser app; observer_sync.py, stock_cit_pass_plan.py, stock_cit_live_pass.py, stock_cit_session.py.
- PHYSICAL_CIT_V0238/V0239 document tested USB CI-T 03/05/FB and guarded controller simulation/replay. Live pass RF reception is still pending.
- Keep live tuning explicitly opt-in, restricted to existing curated profiles SO-50 and ISS-FM, verified ACK/readback, stop on fault; no TX, retries, reconnect or automatic restore.
- BLE enumeration only; no characteristic writes, guessed commands, automatic VFO switching or radio GPS read until independently verified.

## Next deliverables
1. Read-only companion capability and readiness report from existing validated observer package, with pass selection and local times; no serial I/O by default.
2. Supervised existing USB session replay and then operator-approved live RX pass. Verify display, manual RX-only setup, timing, stop behavior and reception separately.
3. Integrate companion dashboard around the validated session model. Bluetooth requires verified documented transport and separate testing before enabling writes.
4. Preserve exact factory recovery assets and private configuration; calibration/activation and actual rollback remain unresolved. No weakening of deployment preflight.

## Native research boundary
CPS_TRANSPORT_TRACE_V0247, FIR_STAGING_V0250 and FLASH_READINESS remain reference. Host validation/transport processing does not establish native application decoding. No inferred MCU, GPIO, bootloader address, or speculative flash image. Manufacturer-supported extension/BSP is preferred if future native integration is justified. No actual radio operation or firmware write in this checkpoint.
