# December factory references — V0.2.16
Inspected user-supplied archives offline; no vendor executables run, no radio access.
## December 3 Bluetooth package (20261203160441_0096.zip)
- ET25_9600_V1011[TxLevel=10].ufw, 729024 bytes, SHA256 b0b1f229263bf6c5d45d5daf076ac758d30899d084122ef4a7eec03956405eb4.
- JL-OTA-TOOL.apk, 15310546 bytes, SHA256 f00d26fef3e3e8ec992c07158fbd1dba7919133010f600ad0728efc6fba30bec.
- Note.docx, 13742 bytes, SHA256 73c470d1601e4f7d424514a91d3ab7464888cb9ba673bea67b1d0c53d396c39b.
All three byte-identical to the July 23 archive based on SHA256. Note directs iPhone users to JieliOTA. Additional Bluetooth updating operation instruction.mp4, 60870746 bytes. No main MCU Fir or CPS installer. Keep Bluetooth OTA separate from the Z-Link data synchronization protocol; no Bluetooth flash required to establish this baseline. Video not yet reviewed frame-by-frame.

## December 2 device identity/activation package (20261202085413_1346.zip)
Note.doc and five-page UVL-15W Language Change Operation Instructions 20261104.pdf plus UID file.mp4 and ACT activation.mp4. Read PDF text and rendered pages 1–5. The manufacturer states firmware V3.09.21 and higher support Russian language; procedure involves normal-mode CPS Tools > Activate Radio > Read UID, sending UID file to after-sales service, then applying manufacturer-issued ACT file. UID file can contain up to 100 radio readings. Activation status via Radio Set > Display > Language. This is not a bootloader recovery procedure, MCU identification, or firmware image. Preserve UID/serial and activation state; no attempt to generate ACT or bypass device activation. Activation storage address and preservation on downgrade unknown. Do not publish screenshots containing identifiers, UID or ACT files.
## Migration kit
Reviewed README and TYT rows of inventory/cutover CSVs. Keep existing public Z-Link-UVL repo (main) for source/companion/data. Keep original archives, radio backups, lab captures and device identifiers outside Git in encrypted local storage. No migration or file moves performed. Inventory describes candidate Windows folders and explicitly does not verify clean working trees.
## Decision
July 3.07.23 remains reference; December Bluetooth V1011 is identical. New documents strengthen identity/activation preservation requirements. No new 3.09.21 main firmware or Windows CPS installer in the three uploaded ZIPs. Exact MCU, physical flash boundaries, recovery compatibility, calibration and activation preservation, and custom image acceptance remain unverified. No flash authorization. No proprietary files or private device information committed.
