# V0.2.21 — panel integration
Added zpanel.h/.c, a synchronous board-gated display/key/RX status interface.
- Twenty 16-row RGB565 strips, caller buffer 7680 bytes versus 153600 bytes for full frame. Render immutable app state; clear each strip; check board before and after each transfer. Adapter owns physical bus byte order and cannot retain buffer pointers.
- Debounced abstract key events only; actual keypad scan and mapping pending. PTT handled by existing receive-only application notice.
- Sample RSSI in integer dBm, squelch-open and audio-muted booleans. Accepted sample range -160..20 dBm is software sanity bounds, not measured hardware limits. No physical RF tuning, audio mute/volume writes or RF register operations implemented.
- Invalid samples, callback failures, bad arguments and observed interlock loss latch panel fault, invalidate RX sample, and request board shutdown. Board may return IDLE after successful shutdown; panel remains faulted. No claim of physical TX safety; actual hardware interlock, bounded adapters and reset behavior must be independently established.
- Host test checks 20 strips against full-frame pixels, PTT and menu events, RX sample/unavailable/invalid paths, partial-transfer failure, interlock loss, insufficient buffer and invalid keys. Also reruns board and factory stream fixtures.
- Synthetic ARM engineering link includes zpanel. Not a real startup image or deployable .Fir; no physical device test, MCU/pin map or rollback validation.
CI: https://github.com/zaldyrs/Z-Link-UVL/actions/runs/47564167685
ARM: https://github.com/zaldyrs/Z-Link-UVL/actions/runs/47564164120
Next: verified board adapter evidence, or isolated host-only adapter contracts. Do not guess BK4829 register addresses, flash locations or PA control. July reference unchanged.
