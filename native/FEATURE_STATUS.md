# MOD 0.5 feature status · 2026-12-12

All rows describe portable software. No MOD 0.5 feature has been physically validated.

| Function | Implemented on host | Pending integration or development |
|---|---|---|
| Radio | Dual A/B, VFO/MR, bandwidth, RX status, optional battery and BT | Stock control, TX indication, tones, power and native display |
| Memory | Browse 1000 factory slots, zones and scan lists through read-only snapshot UI. Host simulation retains 200 slots | Stock event binding, native editing and search |
| Satellite | All/FM/APRS list, pass times, elevation, sky marker, Doppler RX preview, TX and tone labels, expiry | Live observer changes, manual entry, native synchronization |
| APRS | AX.25 position decoding, station browsing, age, coordinates, distance, bearing and 16 recent position reports | Packet log, paths, native settings and beacon controls |
| Radar | North-up range, station selection and position history in detail | Map trails, native packet feed |
| GPS | GGA fix, coordinates, satellites, altitude, UTC, grid, local time and RMC speed/course | Satellite geometry and stock GPS feed |
| Spectrum | Snapshot of up to 112 RSSI samples, step, peak and cursor | Native sweep control, range editing and monitor selection |
| Bluetooth Sync | Connection input, transfer progress, staged status, pass expiry | Verified BLE and USB transport, database versions and activation |
| Settings | Session theme, time zone, PF shortcuts, tile visibility, host version, offline configuration preview | Native settings adapter, verified layout 2 mask and shortcuts |

The RGB565 renderer and abstract keypad exercise all nine routes. Stock fonts, LCD timings, firmware resource compatibility and physical key behavior remain unverified.

The 3.09.21 reference set is verified against the archived hashes. Resource reproduction passed offline. All native application bindings and physical rollback remain pending.
