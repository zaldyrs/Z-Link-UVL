# Passive bootloader capture — V0.2.10 diagnostic checkpoint
No custom commands, erase, unlock, write, upgrade or batch update. The current
factory archive required for exact rollback (installed 3.09.21) has not been
obtained; July reference packages are older. The December 3 official download
listing exists but its inner version is not verified.

## Operator procedure
1. With radio in normal mode, close other serial clients. Use Wireshark with
   USBPcap on Windows. Select the USB root hub containing the TYT device.
2. Start capture before plugging in the USB cable. Identify the device by
   enumeration VID 2E3C PID 9900. Use only original CPS's documented
   information-only operation if available. In bootloader mode (previously
   verified PTT + top orange key at power-on), inspect CPS UI. If there is no
   separate read-information operation, stop; never press Start/Upgrade or
   choose a firmware image just to elicit a handshake.
3. Stop capture, disconnect, and return radio to normal operating mode.
4. Save capture locally, not in this public repo. Identify the bus number,
   device address and bulk endpoints for this particular bootloader session.
   USB address can change after a reconnect. Do not mix sessions or devices.
5. Export selected bulk traffic using installed tshark. Example placeholders
   below must be replaced by observed bus/address. Filter must exclude all other
   USB devices, HID/audio traffic, and control transfers.
   PowerShell example (adjust path to tshark):
   & "C:\Program Files\Wireshark\tshark.exe" -r .\local.pcapng -Y "usb.bus_id == BUS && usb.device_address == ADDRESS && usb.transfer_type == 0x03 && usb.capdata" -T fields -E occurrence=f -e usb.endpoint_address -e usb.capdata | Set-Content -Encoding ascii .\local.tsv
6. Run python tools/audit_usb_trace.py local.tsv. Report only output JSON, not
   PCAP/TSV. Tool matches known normal-mode envelope as a hypothesis; no match
   is not evidence of missing handshake. It checks checksum and endpoint/header
   direction, joins split transfers, lists only fixed public candidate opcode
   values and lengths. It does not prove protocol semantics or distinguish all
   USBPcap duplicate URBs. It never opens serial ports.
7. If capture export is empty or malformed, inspect endpoint and payload
   field availability locally in Wireshark; do not substitute unrelated data.

## Next evidence
Obtain original CPS's displayed bootloader version/model/installed firmware
version if available; conceal UID, serial and embedded unknown information.
Compare two independent captures before implementing any live probe. Exact
MCU, flash map, calibration boundaries and compatible recovery remain
unverified; no flash authorization.