# Z-Link UVL UI baseline V1.0 (development checkpoint V0.2.2)

Independent Z-Link OS, not a modification of the factory firmware. Proposed portrait 240 x 320 canvas; physical LCD dimensions, controller, pins and fonts not yet validated. Dark and daylight themes. Cyan active selection, green receive/GPS, amber APRS, blue Bluetooth, red reserved for verified transmit state (initial release RX only).

## Screen layout
- Home: status bar, large A/B VFO frequency, channel mode, signal indicator, APRS/GPS status and bottom softkey legend.
- Nine-menu grid: Radio, Memory, Satellite, APRS, Radar, GPS, Spectrum, Bluetooth sync, Settings.
- Satellite list: FM/APRS modes and next passes; tracking page uses ZSAT navigation plus ZSRV service metadata for nominal RX/TX, CTCSS, azimuth, elevation, Doppler and UTC pass windows. No automatic RF tuning or TX. Absent/expired package must not show live tracking.
- APRS monitor/settings and station radar/detail: received packets, callsign/path, distance/bearing, selectable range, save/delete and track. Planned hardware/data integration.
- Memory: channel/zone save/edit/delete, scan. Planned.
- GPS sky plot and status; RSSI sweep spectrum (not assumed FFT); USB/Bluetooth sync and settings. Planned.
- Initial logical keys: menu/back/up/down/left/right/select/home, A/B, VFO/MR, PF1 radar, PF2 APRS monitor. Physical assignment not yet known. PTT generates a receive-only notice; there is no TX control API.

## Implemented
native/zui.c and zui.h provide portable state and navigation, theme state, satellite service view lookup and no-data handling. Other screens are explicit unavailable placeholders until respective modules exist. Native UI state is not a pixel renderer or real radio executable. The observer tool already includes services.zsrv in its local ZIP; validate end-to-end separately.

## Flash gates
Exact MCU, board and calibration map, recovery image and compatible bootloader protocol remain unresolved. No .Fir generated, no flash or serial write in this change.
