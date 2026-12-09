# V0.2.61 — radio readback console
All seven v0.2.60 application workflows and local package builder completed successfully; offline browser run 48315397821 and builder run 48315620395. Reuses existing stock_cit_read.py command 03 and stock_cit_monitor.py run with optional report collector. Prior operator physical evidence: PHYSICAL_CIT_V0231–35 documents VHF/UHF readbacks, 30/30 samples with median host round-trip 3.9 ms, command 04 negative ACK in tested state, fixed command 05 frequency writes with exact 100 Hz digital readback. These are not RF measurements or proof of all firmware variants. No new commands or radio control in browser. Console imports historical JSON and distinguishes simulation vs operator-supplied capture; no cryptographic attestation or live connection. No mode read, tuning, PTT, battery, RSSI, GPS, BLE or firmware access.

## Local preview
From repository root:
    py tools/companion_radio_capture.py --demo --count 3 --output radio-demo.json
    py -m http.server 8765 --bind 127.0.0.1 --directory docs
Open http://127.0.0.1:8765/companion/radio.html and import radio-demo.json.
Physical capture ONLY after operator has verified normal stock CI-T, single VFO, observed current matching TYT USB serial port, closed CPS/CHIRP and disabled all auto TX (VOX/APRS beacon/relay); do not press PTT, use TX inhibit if supported. Existing tool verifies VID/PID and uses previously tested 115200 nominal line coding. VID/PID alone is insufficient. Example command (replace COM13 with actual observed port):
    py tools/companion_radio_capture.py --port COM13 --confirm-normal-cit --confirm-auto-tx-disabled --count 10 --output radio-readback.json
No retries/reconnect. Incomplete session retained if monitor reports error. Capture utility rejects existing output path before radio access. All radio operation requires local operator; no physical session executed in this release. Simulation suppresses latency display. No radio identity obtained from capture.
 
PWA navigation adds Radio page; shell version 0.2.61, static files only. Switching away from APRS ends session; save/export first. Next gate is physical readback capture through existing tool, then supervised live satellite RX and documented BLE capability evaluation. No production deployment or flash. CI tests simulated report and injected timeout, browser imports report while offline.
