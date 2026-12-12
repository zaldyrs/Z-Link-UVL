# Z-Link UVL MOD 0.5 application source review

Target for integration review is TYT UVL-15W hardware 2.05.00 and stock application 3.09.21. This source kit has no firmware, updater, startup code, physical drivers or vendor binaries. Do not use it with CPS. The supplied linker script is only for a synthetic emulator.

## Run from the extracted directory

On Linux use Python 3, Bash, a C99 host compiler and GNU Arm Embedded with newlib nano. The emulation test requires Python packages unicorn 2.1.4 and pyelftools 0.32.

    sha256sum -c SHA256SUMS
    bash tests/check_ui_source.sh

The first test exercises the menu against synthetic immutable codeplug snapshots in both layouts. The next test builds the application archive twice and compares the files. The last compares 24 host and emulated ARM framebuffers. Tests never connect to a radio.

## Integration contract

Build the application sources with the vendor compiler and its documented ABI. Cortex-M4 with software floating point is an engineering assumption only. The API is in native/zstock.h. Allocate a separate session, open it with a bounded immutable snapshot callback and pass navigation events through zstock_key. FORWARD leaves an event to the owner, HANDLED consumes a UI event, RETURN closes the overlay and requests restoration of the original screen. Never suppress factory PTT, alerts or other priority events. Stock PF keys remain under TYT control. Render through the owner's zui_canvas callbacks and serialize drawing, data feeds and session teardown. Close the session before releasing snapshot storage.

The library has no device entry point. Binding the actual stock menu, display and input callbacks needs a matching TYT application build or supported extension. Deployment additionally requires supported packaging and proven physical recovery. See native/TYT_APPLICATION_REQUEST.md for the unsent inquiry.
