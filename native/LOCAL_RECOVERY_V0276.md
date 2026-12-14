# V0.2.76 — local recovery candidate verified; native target still blocked

Operator reported STEP 77 and STEP 78 from Windows on 2026-12-10, commit 38c741b. These are operator-provided aggregate tool results, not an independently witnessed physical procedure. No private hashes, identifiers, backup files, or proprietary firmware included.

- Local native deployment, recovery and flash-preflight unit tests previously passed (3+1+2).
- Both CHIRP backup files 102625 bytes, payload 102400 bytes, V2 markers valid, 165 active channels. File and payload hashes match within A/B; zero changed bytes. Separate acquisitions not attested. Do not infer provenance from names or matching bytes.
- Both layout audits report one out-of-range scan-list entry, one duplicate, one bitmap disagreement. Preserve originals; no write-back or speculative correction. Review actual CHIRP scan-list semantics and compare to stock display, read-only, before claiming restoration readiness.
- STEP 77 used incomplete recovery folder; STEP 78 used full September CPS/FW directory. All four expected 3.09.21 firmware/resource names verified, seven copies in total: FIR 1/1, Image 4/4, Language 1/1, Font 1/1. candidate_set_matches=true. This is local reference hash consistency, not authenticity, calibration protection or physical rollback.
- COM13 listed, one port. This alone is not current VID/PID or MCU identity. Previous exact USB evidence retained.
- Final consolidated preflight has not yet been rerun with independently acquired pair and complete directory. Do not mark offline_prerequisites_pass true on the user's behalf.

## Next decisive input
Public search on Dec 10 for UVL-15W MCU/AT32/BKUV15L pinout and native source returned the official https://www.tyt888.com/download.html listing including the July development download and Dec 9 firmware. No exact-board MCU/BSP or documented native image format established. Previously inspected July and December packages do not establish these details. Do not repeat blind binary scans, use arbitrary MCU addresses or enter updater solely to identify the chip. Keep sealed operator unit and working firmware 3.09.21.

Independent read attestation can close the acquisition sub-gate if true (otherwise acquire two genuine independent normal-mode CHIRP reads). The hard native blocker is exact-board manufacturer/BSP documentation: MCU part, schematic/pin mapping, memory and protected region layout, supported image packaging and recovery. Request manufacturer's technical response or verified matching development reference. No physical rollback test on sole working unit. No new flashable image or radio operation; flash_allowed remains false. Do not request another recovery inventory or USB enumeration just to repeat completed evidence.

Latest prior CI: 48481418964 native gate, 48481418959 deployment preflight, 48481418934 panel integration, 48481418900 ARM engineering link all completed successfully. Engineering ELF remains synthetic and NOT_FOR_FLASH.
