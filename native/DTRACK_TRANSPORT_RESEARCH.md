# D-Track 3.9.7 static transport research — v0.1.5

Source: manufacturer July 23 UVL-15W package, nested dtrac3.9.7 satellite trace system.zip, dtrac 3.9.7.apk. Inspected DEX string and method tables and candidate const-string references offline; no APK executed.

- classes.dex includes IcomIc705 (freqFormat, sync), DTracRadio (sync), and CMD_DTrac_CTCSS, CMD_DTrac_Mode, CMD_DTrac_Monitor, CMD_DTrac_downFreq, CMD_DTrac_upFreq identifiers. These support investigating external frequency synchronization, not an established TYT TLE-write protocol.
- BluetoothManager class initializer references 00001101-0000-1000-8000-00805F9B34FB (Bluetooth Classic SPP); methods include getPairedDevices, connectToDevice, sendData, disconnectDevice. This is a Classic Bluetooth research lead; exact TYT profile needs physical verification.
- 0000ffe4-0000-1000-8000-00805f9a34fb, 0000ffe5-0000-1000-8000-00805f9a34fb, and 0000ffe9-0000-1000-8000-00805f9a34fb occur in WitBle class methods including calculate-attitude related functionality, onServicesDiscovered, setAngle0, setMagStart and setMagStop. These are attitude-sensor integration leads, NOT verified TYT radio UUIDs. Do not use them to write to the radio.
- Generic BleManager.enableNotification references CCCD 00002902-0000-1000-8000-00805f9b34fb; not a device-specific service.
- Tle class methods include loadAllTleFromAssetFile, loadAllTleFromNetwork, loadAllTleFromDownloadFile, saveAllTleToFile, saveCurrentTleToFile, updateTle. This suggests app-side TLE handling; no proven raw TLE persistence on TYT.

July V3.0 protocol states normal codeplug transport supports USB CDC or ET25SE Bluetooth transparent serial and restricts SPI flash addresses to [0x8000,0x21000). Distinguish codeplug protocol, CI-T tuning, Bluetooth module OTA, and main MCU firmware upgrade. None may substitute for the others.

No new flash or Bluetooth write permission. Next hardware evidence: Windows paired-device COM/VID/PID and approved service UUID/property report, normal/bootloader/restored USB snapshot. No device identifiers in public repo. Exact MCU, calibration boundaries, factory recovery and main flash format remain unresolved.
