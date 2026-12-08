# V0.2.52 — Satellite first, APRS navigation next

Operator sequence: finish satellite companion validation, then proceed to APRS with a Garmin-inspired outdoor navigation look. Preserve stock TYT firmware as in COMPANION_DIRECTION_V0251.md.

## Satellite
New tools/companion_readiness.py accepts the private Python observer ZIP, reuses the existing validator and planner, labels pass eligibility, displays UTC and WIB, and performs a virtual-radio replay of the earliest eligible existing RX profile. No USB/BLE access, no radio writes, no firmware commands. The workflow tests planner, live-controller fixtures, session replay and new report. The next physical milestone is a supervised live receive-only pass using the established USB controller (SO-50 / ISS-FM only), with explicit operator opt-in and manual RX setup. RF reception and live timing must be recorded separately from simulation. No automatic TX, VFO switch or restore.

## APRS (after satellite milestone)
Garmin-inspired high-contrast field navigation layout, not a copy of Garmin branding. Use English labels, large distance/bearing and speed/altitude numerals, light/dark theme, Jost or similar locally available font, map-first mobile layout. Reuse Z-Link's existing APRS radar/map services where compatible; no new backend assumption.

Screens: Map (north-up/course-up when heading is valid, own position, tracks, station symbols, scale, recenter); Stations (callsign, last heard, distance and bearing); Compass (bearing, course, distance to selected station, waypoint); Track history (timestamped positions and age); Settings (data source, GPS source, track retention, offline map availability).
Use actual map coordinates, data age and source labels. Don't show terrain, altitude, course or station values when unavailable. Distinguish terrestrial APRS from satellite reports, and RF reception from Internet-sourced packets. Own position may initially come from companion GPS only; radio GPS/packet output needs a verified documented protocol. A received station is not proof of a direct RF path.
First implementation: read-only local sample/import or existing Z-Link receive feed, explicit demo data, validated positions, local tracks, no automatic beacon, packet send, digipeating, or APRS-IS injection. No implied USB/BLE TNC or KISS support. Subsequent transport validation only when documented and physically verified. Retain private location locally by default; avoid logging credentials or precise personal tracks to GitHub.
