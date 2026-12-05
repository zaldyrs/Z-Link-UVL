# V0.2.19 — factory streaming storage interface

The read-only C module ztyt_stream.{h,c} exposes factory channel records, scan flags, group member slots, inverted membership masks, and names via a bounded callback. The callback receives offsets relative to a 102400-byte codeplug snapshot. It is not a physical SPI or MCU address. Caller provides a stable snapshot and complete-read semantics. No write or tuning function is exposed.

- Exact EDG1/01 or EDG1/02 marker required; missing or conflicting markers fail closed.
- Layout 1: 16 zones and 16 scan lists, little-endian member indexes and 16-bit masks.
- Layout 2: 32 zones and 32 scan lists, big-endian member indexes and 32-bit little-endian masks.
- 1000 zero-based factory channel indexes, 128 member slots per group.
- Largest individual read is 48 bytes. No internal full-codeplug allocation. Stack and underlying storage adapter costs are separate.
- Empty entries, invalid member indexes, invalid arguments and failed reads have distinct behavior as specified by the return values in the header. Group membership is reported, not repaired. Channel records and names are raw metadata; no RF programming or UTF-8 validation.
- Host tests use synthetic 100 KiB fixtures, exercise both layouts, high group bits, channel 999, slot 127, invalid members, read failures, missing/conflicting markers, and bound read sizes. Workflow: https://github.com/zaldyrs/Z-Link-UVL/actions/runs/47526564940 .

Existing application channel DB remains unchanged; UI integration and a physical SPI adapter remain pending. The previous reference reader still uses its one-based API. Do not reinterpret offsets or flash this module. Exact MCU, board pinout, application map, compatible recovery and calibration/activation preservation remain blockers. No radio I/O or actual backup validation with this new C module in this iteration. No physical firmware release.
