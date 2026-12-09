# V0.2.67 — Navigator BLE capture import
V0.2.66 corrected decoder CI 48326939058 completed success. BLE transport CI 48326708856 passed. No new real received BLE packets. New optional positions output adds ble_observation metadata to existing zlink.aprs.positions.v1 file. PWA v0.2.67 validates counters, flags, source unknown, station count, timing and completion status. Single file avoids mismatched report selection; no signature or proof of physical origin. Existing normalized reports still accepted. Historical session summary shows duration, notifications, bytes, KISS frames, supported positions, unsupported/invalid frames and duplicate/dropped records. Existing station selection, map, history, compass and GPS provide straight-line distance and true bearing; GPS opt-in required, never infer own position. Metadata cleared when switching demo/clear/server import or successful live server snapshot, preserved on GPS update. Import replaces previous station snapshot under existing reset behavior; does not merge across captures. No live BLE web transport, no network upload, no raw packet storage, no TX. New asset cached only as static shell. Browser fixture exercises imported stats, station and mocked GPS distance offline; test fixture is not physical evidence.
 
Update from repository root:
    git pull --ff-only
    py tools/companion_ble_rx.py --test
    py tests/test_aprs_rx_decode.py
    $id = Get-Date -Format 'yyyyMMdd-HHmmss'
    py tools/companion_ble_rx.py --address CURRENT_MAC --seconds 120 --confirm-normal-rx --output "ble-rx-$id.json" --positions-output "aprs-rx-$id.json"
Only if normal KISS receive mode confirmed; auto TX disabled, no PTT. Close other clients. Then launch static server:
    py -m http.server 8765 --bind 127.0.0.1 --directory docs
Open http://127.0.0.1:8765/companion/aprs.html, Setup > Import station / BLE capture JSON, select aprs-rx file. Empty positions still display reception stats. Old capture files without metadata display stations only. If previous PWA installed, check app update and close/reopen tabs. Save/export GPS track before switching sources. No actual physical test or production deployment performed. Next gate physical BLE notifications and AX.25/APRS reception; live local bridge separately after proof.
