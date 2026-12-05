# V0.2.20 — receive-only board lifecycle contract
zboard.h/.c supplies an abstract board initialization and shutdown state machine. No MCU register addresses, pin assignments, RF register programming, TX enable, serial writes, flash writes or hardware adapter. The application core is not yet connected to a real board.

Start requires every adapter callback, requests and verifies TX inhibition, identifies the board, initializes the display, initializes RX muted, and checks inhibition after each stage. Failure latches FAULT, attempts inhibition and cleanup of partially initialized peripherals; cleanup failures are retained. Poll checks interlock while READY. Stop retries cleanup, never clears a latched fault. Fresh initialization is permitted only when no hardware operations are active. Single-threaded, synchronous contract; no interrupt handling or timeout implementation.

Host regression uses simulated callbacks, including 8 startup failure positions, 4 injected interlock losses, runtime interlock loss, cleanup failure/retry and missing adapters. This is not a physical interlock test: a real board must have independently verified hardware inhibition from reset onward and bounded callback execution. Software polling alone cannot guarantee zero RF emissions. No proof of actual PA safety.

Engineering linker now includes ztyt_reference, ztyt_stream and zboard in the synthetic Cortex-M4 build. The target remains NOT_FOR_FLASH.elf, no vector table, real memory map, device-specific startup or verified recovery. July factory baseline remains unchanged. Do not flash.

CI: https://github.com/zaldyrs/Z-Link-UVL/actions/runs/47561153190
Integrated engineering link: https://github.com/zaldyrs/Z-Link-UVL/actions/runs/47561149208
