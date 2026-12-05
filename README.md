# Z-Link UVL — satellite data engine v0.0.9

GitHub prepares public satellite data for the Z-Link UVL companion and future native firmware. This repository does not contain personal codeplugs, observer coordinates, vendor firmware, or credentials.

The scheduled workflow builds `sat/data/catalog.json`, `sat/data/satellites.tle`, `sat/data/manifest.json`. The catalog contains decoded orbital elements and candidate radio metadata, not a TYT factory codeplug. A verified native TYT TLE storage protocol is not available; no hardware upload is enabled. CI-T frequency control is a separate adapter, not raw TLE storage.

Run locally: `python scripts/build_satellite_data.py --test`, then `python scripts/build_satellite_data.py`. GitHub Actions refreshes every six hours and can be started manually. A failed refresh leaves the last committed snapshot unchanged; clients must check epoch and manifest age. Metadata is sourced from SatNOGS and is not proof that a transmitter is currently operational. No transmit frequencies are automatically programmed.

Sources: https://celestrak.org/NORAD/documentation/gp-data-formats.php and https://db.satnogs.org/api/ .
