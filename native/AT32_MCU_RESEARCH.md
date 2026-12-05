# AT32 MCU family lead — v0.1.7 (NO-GO)
Source: original July 23 UVL-15W CPS from user-supplied factory archive. Executable SHA-256: 6677766dee106cf143861b888a2c5322d5279af216a32817c8a699f356f59590. Static x86-64 PE analysis with GNU objdump; executable not run.

## Reproducible USB evidence
Image base 0x140000000. QSerialPortInfo::productIdentifier import slot at 0x140a36080, vendorIdentifier at 0x140a36078, serialNumber at 0x140a36070.
- 0x14011da78: call productIdentifier; 0x14011da7e: compare AX with 0x9900.
- 0x14011da8b: call vendorIdentifier; 0x14011da91: compare AX with 0x2E3C.
- Both match -> branch to normal port processing at 0x14011da9b. Alternate path at 0x14011d9d8 compares serial-number string with TYT_UVL-15W (literal at VA 0x14028191d).
- USB VID 0x2E3C belongs to Artery Technology. This is strong family-level evidence, not proof of the specific MCU or whether USB is handled by the main MCU.
- Original SYS_CONFIG.ini contains HW_0=2, HW_1=5, HW_2=0 and configuration range 32768..135167 inclusive; board target defaults are consistent with the earlier V2.5 lead, not proof of actual hardware revision.
- CPS calls setReadBufferSize(1024), toggles RTS, and takes serial settings from caller. Do not automatically reproduce RTS behavior in read-only diagnostics.
- QCryptographicHash is imported, but usage alone does not establish firmware encryption. Standard AES S-box byte sequences were not present; that absence does not exclude AES.

## Candidate families (non-exhaustive)
AT32F403/F403A/F407 and AT32F435/F437 have variants with substantial flash and USB. Do not select linker layout or pins from container size alone. Artery product data: https://www.arterychip.com/en/product/index.jsp ; https://www.arterychip.com/en/product/AT32F435.jsp ; https://www.arterychip.com/en/product/AT32F437.jsp .
Artery documentation shows its USB DFU identity as 2E3C:DF11. This is a reference only: TYT's factory update mode may instead use a custom CDC interface. Do not use Artery ISP erase/download/unprotect/option-byte commands.

## Next evidence
Run tools/usb_family_probe.ps1 on Windows with the radio in normal USB mode. Only VID/PID and COM number are printed, without USB serial/instance IDs. Optionally repeat in documented factory update mode, then restored normal mode, with no CPS operations. USB enumeration does not prove a specific MCU, bootloader address, flash capacity or calibration boundaries.

No new native executable or flash approval. September recovery download still unavailable; exact MCU, flash layout, bootloader compatibility and calibration/recovery remain mandatory.
