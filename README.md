# Z-Link UVL — satellite data engine v0.1.2

GitHub processes public satellite orbital data for Z-Link companion software and future native firmware. No personal codeplug, device identifiers, vendor firmware or credentials are published.

## Automated output

The scheduled Actions workflow refreshes every six hours, validates TLE checksums and age, merges SatNOGS candidate downlinks, computes SGP4 predictions, and validates the compact package with a native C99 reader before publishing all files in one commit.

- sat/data/catalog.json: public orbital and radio candidate catalog
- sat/data/satellites.tle: validated TLEs
- sat/data/passes-bogor.json: 30-hour pass predictions, 5-degree minimum elevation, 15-second sampled geometry and reference RX Doppler
- sat/data/passes-bogor.zsat: compact binary intended for the future native Z-Link firmware
- sat/data/manifest.json: hashes, lengths, profile, pass count, validity

The observer profile is a generic Bogor city reference (-6.60, 106.80, estimated altitude 250 m), not a live radio or personal position. The package has an explicit expiration determined by the prediction window and TLE age. A new geographic profile requires recalculation. Predictions are not proof of transmitter availability. Only candidate downlinks within 136–174 or 400–470 MHz are selected for the prediction package; all candidates remain in the catalog. The lowest fixed candidate downlink is used as a reference for Doppler only, never selected automatically on the radio. No TX commands.

## Download to PC

Run `python tools/download_satellite_package.py` to fetch and verify the package into sat-cache. No additional Python libraries are needed for this client. The server-side build uses Skyfield. On a hash mismatch (including a concurrent refresh), retry the download; never bypass validation. SHA-256 verifies consistency, not an independent signature.

## Radio adapter status

Factory UVL-15W TLE storage is not documented in the available evidence. ZSAT is **not a TYT-compatible factory DAT, FIR or codeplug**. No actual radio upload, CI-T command, Bluetooth characteristic write or firmware flash is enabled. The C reader is a host-tested native-format validator, not firmware for the unknown MCU. Future transport adapters must establish a verified radio protocol, capacity, recovery, and readback validation before any write.

## Local build and test

```
python -m pip install "skyfield>=1.49,<2"
python scripts/build_satellite_data.py --test
python scripts/build_passes.py --test
python scripts/build_satellite_data.py
python scripts/build_passes.py
cc -std=c99 -Wall -Wextra -Werror -DZSAT_CLI native/zsat_reader.c -o zsat_check
./zsat_check sat/data/passes-bogor.zsat
```

Sources: https://celestrak.org/NORAD/documentation/gp-data-formats.php ; https://db.satnogs.org/api/ ; https://rhodesmill.org/skyfield/earth-satellites.html .

## Observer-specific FM/APRS sync (v0.1.1)

GitHub publishes `sat/data/fm-aprs.json` using curated AMSAT FM and 1200-baud APRS frequency pairs, a fresh TLE, unique mode-specific AMSAT catalog match and at least one Heard report in the previous seven days. Newer Not Heard or Telemetry Only reports exclude the mode. No reporter callsigns or grids are stored. This is a conservative initial whitelist, not an exhaustive satellite list; recent reports do not guarantee future repeater operation.

Satellite status data: AMSAT, https://status.amsat.org (CC BY 4.0).
Frequency sources: https://www.amsat.org/live-fm-satellites/ and https://www.amsat.org/live-digipeater-satellites/ .

On Windows, clone or download the repository, open PowerShell in its root, and run:

```powershell
py -m pip install "skyfield>=1.49,<2" bleak
py tools/observer_sync.py --test
py tools/observer_sync.py --grid OI33 --alt 250 --hours 24 --min-el 10
# Alternatively use your own exact coordinates (example city centre):
py tools/observer_sync.py --lat -6.60 --lon 106.80 --alt 250
py tools/observer_sync.py --ble-scan
# Optional: enumerate services on the chosen device only:
py tools/observer_sync.py --ble-inspect DEVICE_ADDRESS
```

The grid or coordinates never leave the PC in this workflow. Replace the example with your own observer position. The grid centre is used; more grid characters improve precision. Altitude defaults to 0 m if omitted.

The script validates the GitHub manifest, catalog age (12 hours maximum at download), each TLE checksum and epoch (72 hours maximum), and mode-specific recent activity. It filters for local passes above the selected elevation and computes both RX and TX Doppler. Predictions are clipped by data validity and may cover less than the requested period. No eligible passes means no new package. A timestamped ZIP in observer-cache contains observer.json (including both frequencies, activity, TLE and pass samples), tracking.zsat (geometry and reference RX only), selected.tle, and a SHA-256 manifest. Keep this ZIP private because it contains the observer location. Do not put it in the public repository.

BLE scan and service enumeration only; there is no BLE characteristic write or factory TLE upload. ZSAT is our application format, not a factory TYT storage image. TX values are displayed as planning information only; no transmission or radio tuning is triggered.

## Browser updater (v0.1.2)

After the Build satellite browser workflow succeeds, download the repository ZIP or its zlink-satellite-browser Actions artifact. For the repository, run from its root:
```powershell
py -m http.server 8765 --bind 127.0.0.1 --directory docs
```
Open http://127.0.0.1:8765/sat/ in Chrome or Edge. For the standalone artifact, extract it, serve its directory with the same command without --directory docs, and open http://127.0.0.1:8765/.

The app downloads the latest manifest and FM/APRS catalog, checks SHA-256 and freshness, then computes observer passes with locally vendored satellite.js 6.0.1. Grid, GPS coordinates and exports remain local. The browser exports observer.json (zlink.browser.observer.v1, not a factory codeplug) and selected.tle, not the Python ZIP or ZSAT binary. Pass threshold crossings are sampled and refined; very short grazing passes can be missed. Use the Python CLI for the original ZSAT package.

For HTTPS on mobile, enable GitHub Pages under Settings > Pages, Deploy from a branch, main /docs. The expected URL after publication is https://zaldyrs.github.io/Z-Link-UVL/sat/ . Bluefy compatibility requires physical testing; Safari does not supply the standard Web Bluetooth interface. A browser can only enumerate services explicitly allowed by UUID, so use the Windows BLE scanner first. The app saves a UUID/property report without reading or writing characteristic values. No factory TLE upload, radio tuning or RF transmission is implemented.

TYT's official downloads page lists new CPS/firmware and Bluetooth module packages dated 2026-12-03 and Android CPS dated 2026-11-13. Inspect those archives offline before establishing a programming protocol; do not flash them as part of discovery.
