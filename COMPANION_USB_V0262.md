# V0.2.62 — supervised local USB manager
All ten v0.2.61 workflows passed, including browser smoke 48317004540. Reuse command 03 reader from stock_cit_read.py with the same 115200 nominal USB CDC settings, DTR/RTS false, VID/PID 2E3C:9900. New desktop console uses Python Tkinter, no network listener or browser serial. Port enumeration does not open a port. Operator selects a matching interface and confirms normal CI-T, single VFO, CPS/CHIRP closed, auto TX disabled, no PTT; use TX inhibit where supported. VID/PID does not establish normal mode or actual firmware identity. No automatic start, reconnect, retries or tuning. 1–120 samples, 0.5–5 s; stop closes after current read completes or times out, no next read; desktop close waits for worker. Export via explicit new JSON file (no overwrite); PWA can import it as historical readback. Demo does not open radio. No actual hardware or graphical desktop test performed in this release. Unit tests use fake serial context.
 
Windows from updated repository root:
    py -m pip install pyserial
    py tools/companion_radio_desktop.py --list-ports
    py tools/companion_radio_desktop.py
Use Demo first. Before Start USB confirm current actual port (not assumed COM13), normal CI-T and radio conditions. GUI requires Python with Tk support. Existing CLI capture remains available. Do not run concurrent CPS, CHIRP, tracking or radio capture.
 
## BLE evidence gate
Existing observer_sync.py --ble-scan enumerates advertising devices using Bleak, and --ble-inspect ADDRESS connects to an operator-selected device to enumerate GATT services/characteristic properties. No application characteristic reads or writes initiated by that script. BLE discovery/connection may itself exchange Bluetooth packets; do not describe it as RF silent. Keep addresses private. Advertised UUIDs/properties do not prove CI-T or KISS framing; no assumed service or characteristic, no probing writes, no enablement of Bluetooth radio control. Use existing discovery tool only after confirming exact device. Need vendor evidence and actual selected-radio GATT report before implementing BLE transport.
 
No radio operation, APRS packet extraction, live satellite RF tracking, firmware or production deployment in this checkpoint. Next real gate: supervised local USB capture with actual radio, then complete existing live RX satellite pass and BLE metadata review. No speculative native firmware.
