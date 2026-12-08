# V0.2.31 — physical stock CI-T frequency readback
Operator supplied PowerShell results on 2026-12-08 from stock TYT UVL-15W hardware 2.05.00 firmware 3.09.21, CI-T ON, normal USB enumeration COM13 with audio/HID present. stock_cit_read.py --test 3 tests OK. Using 115200 nominal USB CDC line coding, radio A4, controller E0, command 03:
- 142020000 Hz (with optional command 04 resulting unsupported_or_unconfirmed)
- 145500000 Hz after instructed manual frequency change
- 433500000 Hz after instructed manual frequency change
These are operator-reported physical results, not simulation. No independent RF measurement or display photo. Command 03 responds across VHF/UHF. No evidence that 115200 is required or actual bus bit rate. Command 04 error previously collapsed; expose mode_error (timeout/NG/unexpected payload length and at most eight bytes of matching mode payload), no new command or retry. No frequency write or PTT test. Stock CI-T integration does not identify MCU or prove native recovery. Previous V0230 CI workflows all completed success. Preserve current firmware and no flash permission.
Next: run updated diagnostic once with --mode in known FM state; report mode_error. A separate second independent CHIRP backup remains needed (disable CI-T when using normal CPS/CHIRP if required; no upload). Exact MCU, native flash map, calibration retention and recovery remain blocked.
