# V0.2.53 — satellite companion navigator
New docs/companion/index.html and satellite.js render local readiness JSON with WIB pass list, FM/APRS filter, simulated sky plot, replay slider, RX Doppler and light/dark themes. Reuses existing Python validator, planner and virtual radio. No network, radio or firmware access from the page. The report is a prediction/replay, not measured reception or a live USB session. The old v0.2.52 report omitted snapshots; regenerate with updated companion_readiness.py.
 
## Windows operator
From the updated repository root:
- Generate a fresh private observer ZIP using existing observer_sync.py with your grid or coordinates. Keep the ZIP private.
- Run: py tools/companion_readiness.py "<private observer ZIP>" | Out-File -Encoding utf8 satellite-readiness.json
- For Windows PowerShell 5.1, use UTF-8 without BOM if necessary (Python stdout redirected via cmd or PowerShell 7); browser File.text strips a leading UTF-8 BOM.
- Serve locally: py -m http.server 8765 --bind 127.0.0.1 --directory docs
- Open http://127.0.0.1:8765/companion/ and import the report. Close server with Ctrl+C.
- A report that has expired is explicitly historical replay. No automatic tuning controls are exposed.
 
## Validation
CI workflow companion-dashboard.yml checks Python unit tests, JavaScript syntax, and a Python-generated fixture against the JS report validator, polar projection and rejection cases. This is not a browser UI test or physical tracking validation. Live RX pass still requires operator-supervised existing session and RF reception evidence.
 
## Next
Continue APRS offline navigator prototype (map, stations, compass, track history) after the satellite software checkpoint. Reuse the design language and existing Z-Link APRS services where documented. Radio APRS/GPS export and Bluetooth control remain unverified. Stock firmware remains responsible for hardware; no modified firmware or TX.
