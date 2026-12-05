# USB hardware validation — v0.1.8

User confirmed the first Windows PnP enumeration was in normal operating mode. Physical UVL-15W USB composite device VID 2E3C / PID 9900 matches original CPS selection logic. MI_00 audio, MI_03 HID input and consumer control, MI_04 serial COM13 all reported OK.

Second enumeration following requested update-mode entry showed VID 2E3C / PID 9900, USB Serial Device COM16, status OK. No TYT audio, HID or composite parent appeared in this listing. Other CH340 VID 1A86 / PID 7523 COM14 is unrelated and must not be used. These observations strongly support a separate serial update-mode USB configuration with the same VID/PID; visible LED/LCD behavior and restored normal mode remain to be confirmed. COM assignments are specific to the user's Windows host and not a stable device identity. No unique device identifiers retained.

Do not select a firmware port solely by VID/PID because normal and update modes share identifiers. For diagnosis, compare newly enumerated USB serial port and absence of application audio/HID; manually confirm factory update mode. Read-only enumeration is not a validated bootloader command protocol. Baud rate, handshake, flash addresses and integrity checks remain unknown. Do not send speculative serial frames, set RTS/DTR, erase or flash.

Next: verify update mode LED/LCD state, power off and return to normal mode, confirm COM13 plus audio/HID. Continue static analysis of factory CPS; obtain matching recovery firmware and calibration preservation evidence. Flash status remains NO-GO.

## Physical test completed
User confirmed flashing LED in update mode. After power cycling normally, Windows again enumerated COM13, USB Input Device, UVL-15W Audio, USB Composite Device and HID-compliant consumer control, all status OK. Entry, USB mode change, and return to application USB mode are verified. This is not a recovery test following a firmware write, and does not establish application functionality beyond USB enumeration. No serial traffic or flashing performed. Next: offline CPS handshake analysis and verified non-writing identification only.
