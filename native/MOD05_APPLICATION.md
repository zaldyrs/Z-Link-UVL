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

## 2026-12-12 · Host integration

Use zapp_key and zapp_draw for application navigation. The standalone zui controller lacks application data. The caller owns the canvas, immutable pass buffers, RSSI sweep and optional staging session. Keep borrowed storage valid until replaced or cleared. Set battery_known and bt_known only with current service data. The host model blocks PTT. A future stock adapter must leave the original PTT path intact. No physical key binding or memory address is implied.

The 240 × 320 canvas uses the approved dark RGB565 palette and existing daylight variant. Left/right filters satellite passes and selects APRS stations or RSSI samples. Radar up/down changes range. Select switches radar and APRS views. Memory selection includes scan-skipped entries and only changes host state. Replacing a pass database exits tracking. The satellite display shows planning data only. GPS freshness is ten seconds.

## TYT storage V1.0 and protocol V3.0

The supplied July ZIP contains two HTML documents. CRCs passed. See MOD05_PREFLIGHT.json for its SHA256. The 100 KiB programming image starts at 0x8000. These are configuration addresses, unrelated to executable patch locations.

| Absolute address | Decoded field | Scope |
|---|---|---|
| 0x15407 and 0x15425 | Brightness 0–8 and theme 0 white / 1 black | Both layouts, corroborated by CHIRP f0b6c77a. Host daylight has opposite polarity. |
| 0x15410–15 and 0x15450–5B | Side 1, side 2 and top short/long pairs, digits and menu/back long | July layout only. Short and long indices differ. |
| 0x15401–03 | GPS enable, constellation mask minus one, time zone index | July, read only |
| 0x15440–45 | Bluetooth enable, local mic/speaker, mic/speaker gains, role | July, read only |
| 0x155C9, 0x155CB, 0x155EA | APRS beacon source, timer index, RF beacon flag | July, read only |
| 0x1BA00 | Menu visibility bits 0–165, low bit first, 1 visible | July only. Bit 165 controls theme visibility. |

July bits 0–9 cover root, channels, settings, FM broadcast, APRS, GPS, Bluetooth, signaling, channel info and radio info. These control visibility of existing stock entries. The Z-Link grid has different actions. On layout 2 the same file offset 0x13A00 is scan list 27 (0x12000 + 26 × 256). Never migrate this mask by assuming a shifted address.

Run `python tools/mod05_config.py backup.img --preview '{"theme":1,"brightness_index":5}'` on a copy. No image is exported. A single explicit EDG1 marker is required. Unknown fields stay untouched. July shortcut previews support none, APRS stations, GPS position/satellites, zone, scan list and spectrum. See tests/test_mod05_config.py for mask, footer and rejection checks. Synthetic data cannot establish device acceptance.

Protocol V3.0 sections 2–5 match read_normal_identity.py for frame direction, escaping, data-only LRC and the E0 example. Its E1 summary says 71 bytes, the fields span 81, and BOOTLOADER_PROTOCOL_RESEARCH.md records 84 bytes on hardware. Preserve the unknown-layout handling. E5 completion reboots the radio. CHIRP f0b6c77a uses inclusive 0x20FFF and warns about older 0x21000 behavior. No clone write was attempted. Keep this protocol separate from CI-T, ZSYN staging and the firmware updater. No BLE transport, executable API or updater packager follows from these documents.

## Session controls and motion reports

Use Up/Down in Settings to select theme, PF1, PF2, time zone or menu visibility. Left/Right changes a value or picks a tile. Select toggles the chosen tile. Radio and Settings remain accessible. PF shortcuts can open hidden tiles. APRS and Radar use Select to switch directly regardless of shortcut assignments. Settings start at UTC, PF1 Radar and PF2 APRS. These are session controls only. The existing ZCFG format and native programming area are unchanged.

The GPS view applies TYT's 37 fixed offsets without DST. Supply GGA and RMC from the same receiver. The view displays speed in knots and true course over ground when both reports are fresh within ten seconds and match in UTC second. A void RMC clears motion. Zero speed hides course. Radar remains north-up. The APRS view shows up to four selected-station reports from the last 16 accepted position frames, with host receipt time in UTC. Clock invalidation clears the history. No raw packet retention or beacon control.

## Stock intake complete · 2026-12-12

The supplied four-file review ZIP passed independent hash and size checks. The stock FIR reports 3.09.21 with length field 988784 and total 990848 bytes. Its application offset remains unknown. The audit reproduced the historical language change (44 decoded bytes, five records) and image change (2198 pixels, 400 records) separately. The font has four spans and three gaps. Preserve these exactly. No modified firmware was created.

## Application patch search · 3.09.21

The hash-matched language group at decoded offset 96 gives nine 32-byte English slots beginning at 0x1182 and ending before 0x12A2. The two prior image resources have decoded pixel spans [0x252950, 0x2562BC) and [0x2562D0, 0x25ADD0). These coordinates only apply to the respective decoded DAT buffers. They do not identify handlers, MCU addresses or FIR patch locations.

MOD05_LOCATIONS.json records the result of comparing these actual resources against the full stock FIR. The 32 patterns cover the descriptor, padded slots, longer labels in ASCII and UTF-16LE, contiguous slots, bitmap headers, paired directory entries and little-endian sequences of relative offsets and DAT addresses. Zero literal matches. This does not exclude indexed or encoded references. No prior XOR or vector experiments were repeated. The CPS staging boundary (16) and file length delta (2064) remain unsuitable as application coordinates.

The next useful input is a TYT 3.09.21 application build with matching symbols or a documented UI extension interface, plus a supported packager and integrity requirements. Verify mapping against the stock build before authorizing any byte changes.

## Package versus application

The independent 3.09.21 integrity check validates the outer stock package. The updater consumes an existing file. Neither result identifies a UI routine, a link address, or a supported route from modified application to installable file. No approved executable ranges were added.

## Embedded display regression · 2026-12-12

The reduced newlib runtime in the engineering link omitted floating-point formatting. Running the new frame test against commit 6a14114 first failed at APRS pixel (15,110), with 753 mismatched pixels. The UI now formats scaled integers and uses bounded age text. Coordinates, altitude, motion, distances, bearings and radar ranges no longer require floating-point printf.

With arm-none-eabi GCC 14.2.1 and newlib nano, run `bash tests/mod05_frames.sh` after installing unicorn 2.1.4 and pyelftools 0.32. The test compares the host framebuffer against emulated Thumb code linked into synthetic memory. It exercises home, menu and eight feature pages in two themes, including the satellite no-data view. All 1,536,000 pixels matched. Synthetic inputs do not verify radio services, boot, actual ARM variant or hardware compatibility. No target addresses, startup or firmware image are generated.

## Read-only stock UI interface

The zstock API is a proposed C interface for integration in a compatible vendor build. No callable TYT entry point is known. A caller supplies a stable codeplug snapshot through ztyt_read_fn, a serialized event loop and zui_canvas callbacks. The callbacks use codeplug-relative offsets, abstract key events and logical RGB565 drawing. No memory-mapped peripheral access or physical key values are defined.

- Call zstock_open on a dedicated session. It requires one supported layout marker and a known theme value. A failed open clears the session. Preserve the backing snapshot until close.
- Use zstock_key only with translated navigation events. FORWARD leaves the event to the original application, including PTT, A/B, VFO/MR, PF and unknown keys. HANDLED means UI navigation consumed the event. RETURN asks the owner to restore the stock view after clearing borrowed state. Radio, Home and Back from the menu take that exit. Session PF preferences in the portable settings screen do not bind physical keys.
- Memory reads eight slots at a time from the immutable factory snapshot. Up/down pages, Select cycles all channels, zones and scan lists, and left/right chooses groups. Display numbering starts at one. Internal IDs start at zero. No channel selection changes the radio. Failed reads clear cached rows. Select retries from the first memory page.
- Use zstock_draw with a synchronous canvas. Drawing uses cached rows and performs no snapshot reads. Close the session on loss of the backing snapshot or UI ownership. The host must supply any optional GPS, APRS or synchronization inputs separately.

Run `bash native/build_ui_library.sh /tmp/zlink-ui-review` with the ARM bare-metal toolchain. This produces a deterministic relocatable archive and an undefined-symbol inventory. It excludes board startup, drivers, flash routines and the engineering entry point. The Cortex-M4 soft-float ABI is a test assumption. The vendor's ABI, memory budget, hooks, scheduler and packaging still require evidence. Never pass the archive to CPS.

## Standalone source review

Run `python3 tools/mod05_source_kit.py review.zip` to collect the source-only integration kit. The closed list excludes board and receiver drivers, factory files, device identifiers and compiled images. The factory reader now uses the standalone zrx_metadata.h types. The snapshot overlay marks both physical PF bindings as TYT-controlled and skips their editing rows. The standalone host simulator still has session PF preferences.

The ARM engineering workflow rebuilds twice, compares the ZIPs, validates SHA256SUMS, and runs the host and emulated tests from the extracted tree. The source artifact is named MOD05-SOURCE-ONLY-NOT-FIRMWARE. See UI_REVIEW.md. The vendor request remains unsent.
