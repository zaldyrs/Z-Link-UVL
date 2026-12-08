# V0.2.55 — geographic map and existing server compatibility
Reuses Leaflet 1.9.4 JS/CSS from ZLINK-V11 deployment/site-tabs/zlinkradar/vendor/leaflet (original blobs a3bf693d0fcaff885cc5f21b3a699aaa567b3533 / 9ade8dc49bc5ff4d2c8772f00d8d7933b520f710) and upstream BSD license. APRS Navigator retains relative plot by default. Explicit Enable online map loads standard OSM raster tiles with attribution, ordinary browser caching and no prefetch/offline download. Local station markers and selected station trail overlay; geographic map is north-up, relative plot supports course-up. Online tiles disclose viewed region/IP to provider; new import or GPS fix disables tiles until opt-in again. OSM policy: https://operations.osmfoundation.org/policies/tiles/. No topographic elevation model or offline map claim. Browser GPS requests one fix on click, optional, no tracking in background or radio GPS read. Position in memory only; requires supported secure context and permission.

## Verified server contract (repository source, not production validation)
ZLINK-V11 main:
- deployment/site-tabs/zlinkradar/app.js: API prefix /zlink-api, GET /api/aprs/stations?limit=100, GET /api/aprs/tracks?hours=6.
- zlink_server/repositories.py: stations envelope fields full_callsign, latitude, longitude, last_heard, altitude_m, speed_kph, course_deg, source_type; tracks keyed by callsign with latitude, longitude, timestamp_received (no provenance).
- zlink_server/aprs_is_runtime.py: APRSIS source literal. Map to internet; other types conservatively unknown. Never infer RF from gateway name or history from latest source.
- zlink_server/api.py and radar_snapshot(): separately token-protected /api/apps/zlinkradar/v1/snapshot returns system summary, managed devices and Pi-Star telemetry, not APRS station/history payload. Do not reuse that token as presumed APRS access.

## Local use
Serve docs on loopback: py -m http.server 8765 --bind 127.0.0.1 --directory docs
Open http://127.0.0.1:8765/companion/aprs.html. Import normalized JSON or authorized saved GET station/track responses via Import ZLINK-V11 server responses. Track file optional. Adapter omits stations without coordinates, converts SQLite UTC timestamps, preserves available telemetry, rejects conflicts and history newer than station snapshot. Server responses captured separately may race; refresh both if rejected. Only existing station list histories imported; size bounds apply. Use companion GPS or supplied own position, then Enable online map if desired. For demo, fictional station data only; clear before real GPS.
 
## Gates
Node syntax and source-derived fixture regression workflow, not proof of deployed service or browser geolocation/tile availability. No direct server fetch, authentication change, deployment, credentials, radio I/O or firmware update. Next: verified authorized same-origin live GET integration (or purpose-scoped server API), browser smoke test and foreground GPS watch with bounded local track storage. Physical satellite session, TYT APRS output, BLE and TX remain unverified.
