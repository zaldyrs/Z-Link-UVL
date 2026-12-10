# V0.2.66 — compressed and Mic-E position support
V0.2.65 APRS decoder CI 48325881814 and BLE diagnostic CI 48325881762 passed. No new physical BLE payload observed. Extend strict AX.25 UI receive decoder with compressed Base91 !/= positions and unambiguous Mic-E current/old type bytes 0x60/0x27. Coordinates only, no decoded telemetry, emergency/status, comment, course or altitude. Preserve raw Mic-E bytes, decode latitude from destination flags, longitude offset and degree/minute folds. Reject ambiguity, malformed bytes/ranges, unsupported extension/symbol. Source remains unknown; timestamp remains host receive time. No change to notification subscription or transmission safety. No raw payload persisted. No dependency added.
 
References: APRS compressed format https://www.aprs.org/doc/APRS101.PDF (chapter 9); https://n4llz.com/guides/aprs-position-formats (worked Base91 and Mic-E examples); https://aprs-python.readthedocs.io/en/latest/parse_formats.html (independent Mic-E example). Test vectors include 49.5/-72.75 compressed, 35.5868333333/139.701 Mic-E, longitude folds and southern/eastern synthetic fixture. All test frames offline only; never transmit. Timestamped reports, position ambiguity, objects/items, third-party and extended telemetry remain unsupported. Actual TYT payload transport not yet verified. PWA unchanged at v0.2.62.
 
Local tests:
    py tools/companion_ble_rx.py --test
    py tests/test_aprs_rx_decode.py
Use previous bounded receive command with unique report and positions paths. No writes to BLE application characteristics, no firmware changes. Next: receive-side dashboard integration with explicit import and clear provenance; live BLE feed only after hardware evidence.

CI correction: initial run 48326708789 rejected the rounded published longitude -72.75 at seven decimal places. The encoded integer is 20427156; decoded longitude is -72.75000393777269, within one Base91 step of the rounded published value. Assert exact integer-derived formula and one-step quantization tolerance. No decoder change. BLE CI 48326708856 passed.
