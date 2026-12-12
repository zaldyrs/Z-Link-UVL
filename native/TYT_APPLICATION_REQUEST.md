# TYT UVL-15W application development inquiry

Subject — Supported UI customization for UVL-15W HW 2.05.00, FW 3.09.21

Hello TYT Engineering,

We are developing a custom menu and display for the UVL-15W while preserving the original radio controls, transmit protections, factory calibration, activation and bootloader. We have the published storage V1.0 and communications V3.0 documents. Our reference build is 3.09.21 dated 2026-09-21 15:32:18. The original 990848-byte FIR has SHA256 c502f9f2220d876cd7cfbb5a0184dc3a5f437c1aa5487dba9cc77a249c5ff4df.

1. Does this build support a documented application UI extension or menu callback API? If available, please provide its SDK, example and version compatibility rules.
2. If a vendor build is required, can you provide a matching application build with menu dispatch, keypad and display symbols or accept a UI-only change for integration by TYT?
3. What supported packaging or vendor build service produces a compatible FIR? Is there an offline validation tool that checks compatibility before a radio is connected?
4. What recovery procedure is approved for this hardware revision after an interrupted application update? Which calibration, activation and user data need separate backup?

A vendor-built test image and matching validation instructions would also be useful. We do not require signing keys, device identifiers or a change to the bootloader.

Thank you.
