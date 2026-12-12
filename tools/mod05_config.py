"""Offline TYT configuration preview. No image export, device or serial access."""
import argparse
import hashlib
import json
from pathlib import Path

from codeplug_layout_audit import audit

# File offsets relative to 0x8000. Only display fields corroborated by
# CHIRP f0b6c77a are eligible for layout 2 previews.
DISPLAY = {"theme": (0xd425, 1), "brightness_index": (0xd407, 8)}
JULY = {
    "gps_enabled": (0xd401, 1), "constellation_index": (0xd402, 6),
    "timezone_index": (0xd403, 36), "bt_enabled": (0xd440, 1),
    "bt_local_mic": (0xd441, 1), "bt_local_speaker": (0xd442, 1),
    "bt_mic_gain": (0xd443, 7), "bt_speaker_gain": (0xd444, 7),
    "bt_mode": (0xd445, 1), "aprs_beacon_source": (0xd5c9, 1),
    "aprs_rf_beacon": (0xd5ea, 1),
}
KEYS = {}
for i, key in enumerate(("side1", "side2", "top")):
    KEYS[key + "_short"] = (0xd410 + 2*i, 26)
    KEYS[key + "_long"] = (0xd411 + 2*i, 27)
for i, key in enumerate([str(n) for n in range(10)] + ["menu", "back"]):
    KEYS[key + "_long"] = (0xd450+i, 27)

# Restrict shortcut previews to navigation and non-transmitting display actions.
SHORT = {0, 14, 18, 19, 21, 22, 23}
LONG = {0, 15, 19, 20, 22, 23, 24}
MASK = 0x13a00


def preview(raw, changes):
    """Return a modified copy in memory only, retaining any CHIRP footer."""
    layout = audit(raw)["layout"]
    if not layout:
        raise ValueError("Missing or conflicting layout markers")
    result = bytearray(raw)
    for name, value in changes.items():
        if type(value) is not int:
            raise ValueError(name)
        if name in DISPLAY:
            offset, maximum = DISPLAY[name]
        elif layout == 1 and name in KEYS:
            offset, maximum = KEYS[name]
            if value not in (SHORT if name.endswith("_short") else LONG):
                raise ValueError("Unsupported shortcut")
        elif layout == 1 and name.startswith("visible_"):
            bit = int(name[8:])
            if not 0 <= bit < 166 or name != f"visible_{bit}" or value not in (0, 1):
                raise ValueError(name)
            offset = MASK + bit//8
            mask = 1 << (bit%8)
            result[offset] = (result[offset] & ~mask) | (value << (bit%8))
            continue
        else:
            raise ValueError(f"Unsupported field for layout {layout}: {name}")
        if not 0 <= value <= maximum or raw[offset] > maximum:
            raise ValueError(f"Unknown encoding for {name}")
        result[offset] = value
    return bytes(result)


def report(raw, changes):
    candidate = preview(raw, changes)
    layout = audit(raw)["layout"]
    fields = dict(DISPLAY)
    if layout == 1:
        fields.update(JULY)
        fields.update(KEYS)
    data = {k: raw[o] if raw[o] <= limit else None for k, (o, limit) in fields.items()}
    if layout == 1:
        data["visible_bits"] = [i for i in range(166) if raw[MASK+i//8] & (1 << (i%8))]
        data["aprs_timer_index"] = raw[0xd5cb]
    return dict(layout=layout, original=data, flash_allowed=False,
                source_sha256=hashlib.sha256(raw).hexdigest(),
                preview_sha256=hashlib.sha256(candidate).hexdigest(),
                changed_offsets=[hex(i) for i, (x, y) in enumerate(zip(raw, candidate)) if x != y])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    parser.add_argument("--preview", type=json.loads, default={})
    args = parser.parse_args()
    if not isinstance(args.preview, dict):
        parser.error("Expected a JSON object")
    try:
        print(json.dumps(report(args.backup.read_bytes(), args.preview), indent=2))
    except ValueError as exc:
        parser.error(str(exc))
