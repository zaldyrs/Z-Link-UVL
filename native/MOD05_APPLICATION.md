# MOD 0.5 — TYT stock-native application
Operator confirms stock-based modification, no new pin mapping or independent BSP work. Preserve startup, GPIO, clock, RF, audio, LCD and keypad drivers, calibration, activation and bootloader. Installed FW 3.09.21 / HW 2.05.00; MOD 0.3 physically validated, MOD 0.4B offline only.
December archive contains newer 3.12.09; resource layouts differ (DECEMBER09_FACTORY_V0272.md). Keep 3.09.21 as first patch target to isolate changes. Never mix version-specific resources. Evaluate newer base independently.
## TYT UI scope
Use native/UI_BASELINE.md as feature authority, not the six-item RT-950 layout. Shared Z-Link palette only. Target 240x320 portrait, dark/daylight, dual A/B frequency home, status indicators, bottom softkeys. Nine menu entries:
1. Radio: native VFO/MR, signal, dual-band display.
2. Memory: native channels, zones, scan.
3. Satellite: pass list, FM/APRS filters, RX/TX planning frequencies, CTCSS, az/el, Doppler, validity; no automatic TX.
4. APRS: packet monitor, callsign/path, settings.
5. Radar: stations, range, bearing, tracking.
6. GPS: status, position, sky plot.
7. Spectrum: RSSI sweep, not assumed FFT.
8. Bluetooth Sync: USB/BLE companion, verified transport only.
9. Settings: radio settings, themes, system info.
Reuse portable native/zui*, zsat*, zaprs* and tested companion modules only where verified compatible with native application interfaces. Do not claim host simulation is device implementation.
## Fastest release sequence
A: one bounded application-level visual/menu patch; preserve all existing actions. B: integrate nine-menu navigation and native actions. C: satellite/APRS/radar and sync through verified interfaces. Preserve stock operation; no speculative RF or PTT control. Independent modules may be prepared in parallel offline.
## Blocking evidence
FIR_STRUCTURE_V0248, FIR_ENCODING_TEST_V0249, FIR_STAGING_V0250 and FIR_ACCEPTANCE_RESEARCH record opaque payload, unsuccessful simple decoding hypotheses and nontrivial CPS integrity validation. No analyzable executable, verified application patch point or supported repackaging path. Do not repeat failed scans or guess offsets. Obtain vendor-supported application image/SDK or documented packager for exact target. Validate ABI, changed ranges, integrity, recovery and device behavior before release. Flash gate NO_GO; no modified MCU binary generated. Resource-only work is not an MCU patch.
