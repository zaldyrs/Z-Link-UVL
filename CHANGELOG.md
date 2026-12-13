# Changelog

## MOD 0.5 development · 2026-12-13

Added offline stock and backup checks with scan-list diagnostics. Flashing remains blocked.

## MOD 0.5 development · 2026-12-12

- Extended nine-function host navigation, unified the dark palette and added GPS, APRS, radar, satellite, memory, spectrum and synchronization views.
- Added layout-aware, in-memory TYT configuration previews and protected layout 2 scan-list data from July menu changes.
- Added offline documentation and recovery inventory checks, regression coverage and deployment status. No firmware release.
- Added session PF assignments, tile visibility, fixed local time, GPS speed and true course, and recent APRS position history. Preserved the existing settings file format.
- Fixed duplicate stock inventory handling and added direct offline verification of the four-file review ZIP.
- Verified the four-file 3.09.21 stock ZIP, corrected the timestamp padding boundary and added deterministic in-memory historical resource checks. Deployment remains blocked.
- Mapped decoded menu and image resource locations, checked 32 resource patterns against 3.09.21 and added a read-only FIR comparator. No executable patch location established.
- Verified the original 3.09.21 package with an independent pinned verifier and four negative controls. The application patch location remains unresolved.
- Fixed missing decimal text under newlib nano, added ARM framebuffer comparison to CI and checked cross-boundary repetition in the stock container.
- Added the read-only stock UI adapter, 1000-slot memory and group browsing, and a reproducible ARM application library exercised in emulation.
- Separated channel metadata from hardware headers, fixed PF ownership in stock settings and added a self-contained application source review build.
