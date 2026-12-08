"""V0.2.42: offline comparison of UVL-15W V2 programming backups.

Counts only: no channel names, frequencies, identifiers, raw bytes or radio I/O.
Uses the existing CHIRP footer parser and EDG1 layout audit. A matching
comparison never establishes calibration backup or physical recovery.
"""
import argparse
import json
import pathlib
import unittest
from itertools import combinations

from july_codeplug_audit import RAW, codeplug, FOOTER
from codeplug_layout_audit import audit

REGIONS = (
    (0xBB80, 0xBC40, "vfo_and_gap"),
    (0xBC40, 0xD000, "temporary_wx_and_gap"),
    (0xD000, 0xD080, "validity_bitmap_and_gap"),
    (0xD080, 0xD300, "scan_flags_and_gap"),
    (0xD300, 0xD400, "status_and_gap"),
    (0xD400, 0x10000, "settings_and_unclassified"),
    (0x10000, 0x12000, "zone_lists"),
    (0x12000, 0x14000, "scan_lists"),
    (0x14000, 0x15000, "zone_membership_and_gap"),
    (0x15000, 0x16000, "scan_membership_and_gap"),
    (0x16000, 0x16B00, "group_names_and_gaps"),
    (0x16B00, RAW, "layout_marker_and_unclassified"),
)


def changed(a, b):
    if len(a) != len(b):
        raise ValueError("Different comparison lengths")
    return sum(x != y for x, y in zip(a, b))


def used(b, slot):
    return bool(b[0xD000 + slot // 8] & (1 << (slot % 8)))


def read_image(path):
    with path.open("rb") as handle:
        raw = handle.read(RAW + 4097)
    return codeplug(raw)


def compare(a, b):
    if len(a) != RAW or len(b) != RAW:
        raise ValueError("Expected complete programming payloads")
    if any(audit(x)["layout"] != 2 for x in (a, b)):
        raise ValueError("Both payloads must have an unambiguous V2 marker")
    counts = {
        k: {"slots": 0, "changed_slots": 0, "changed_bytes": 0}
        for k in ("active_both", "unused_both", "validity_changed")
    }
    for slot in range(1000):
        ua, ub = used(a, slot), used(b, slot)
        key = ("validity_changed" if ua != ub else
               "active_both" if ua else "unused_both")
        row = counts[key]
        start = slot * 48
        d = changed(a[start:start+48], b[start:start+48])
        row["slots"] += 1
        row["changed_slots"] += bool(d)
        row["changed_bytes"] += d
    regions = {name: changed(a[lo:hi], b[lo:hi])
               for lo, hi, name in REGIONS}
    total = changed(a, b)
    accounted = sum(row["changed_bytes"] for row in counts.values()) + sum(regions.values())
    if accounted != total:
        raise ValueError("Comparison accounting mismatch")
    blocks = []
    for lo in range(0, RAW, 2048):
        x, y = a[lo:lo+2048], b[lo:lo+2048]
        n = changed(x, y)
        if n:
            blocks.append({"file_offset": lo, "changed_bytes": n,
                           "a_zero": x.count(0), "b_zero": y.count(0),
                           "a_ff": x.count(255), "b_ff": y.count(255)})
    return {
        "changed_bytes": total,
        "payloads_match": total == 0,
        "channel_records": counts,
        "other_regions": regions,
        "changed_2k_blocks": blocks,
        "accounting_matches": True,
        "radio_io": False,
        "calibration_backup_verified": False,
        "physical_recovery_verified": False,
        "flash_allowed": False,
    }


def report(paths):
    if not 2 <= len(paths) <= 8:
        raise ValueError("Supply 2 to 8 backup files")
    for a, b in combinations(paths, 2):
        if a.samefile(b):
            raise ValueError("Duplicate physical file supplied")
    images = [read_image(p) for p in paths]
    return {
        "schema": "zlink.codeplug.evidence.v1",
        "images": [{"label": f"image_{i+1}", "layout": audit(b)["layout"],
                    "valid_channels": sum(used(b, s) for s in range(1000))}
                   for i, b in enumerate(images)],
        "comparisons": [{"first": i+1, "second": j+1,
                         **compare(images[i], images[j])}
                        for i, j in combinations(range(len(images)), 2)],
        "independent_reads_verified": False,
        "radio_io": False,
        "flash_allowed": False,
    }


class Tests(unittest.TestCase):
    def fixture(self):
        b = bytearray(RAW)
        b[0x16B00:0x16B05] = b"EDG1\x02"
        b[0xD000] = 1
        return b

    def test_identical(self):
        a = self.fixture()
        r = compare(a, a)
        self.assertTrue(r["payloads_match"])
        self.assertFalse(r["flash_allowed"])
        self.assertEqual(r["channel_records"]["active_both"]["slots"], 1)

    def test_classification_and_accounting(self):
        a = self.fixture()
        b = bytearray(a)
        b[0] = 1
        b[48] = 1
        b[96] = 1
        b[0xD000] |= 4
        b[0xD400] = 1
        b[-1] = 1
        r = compare(a, b)
        self.assertEqual(r["changed_bytes"], 6)
        for key in ("active_both", "unused_both", "validity_changed"):
            self.assertEqual(r["channel_records"][key]["changed_bytes"], 1)
        self.assertEqual(r["other_regions"]["validity_bitmap_and_gap"], 1)
        self.assertEqual(r["other_regions"]["settings_and_unclassified"], 1)
        self.assertEqual(r["other_regions"]["layout_marker_and_unclassified"], 1)
        self.assertEqual(sum(x["changed_bytes"] for x in r["changed_2k_blocks"]), 6)

    def test_invalid_layout(self):
        a = self.fixture()
        b = bytearray(a)
        b[0x13B00:0x13B05] = b"EDG1\x01"
        with self.assertRaises(ValueError):
            compare(a, b)
        with self.assertRaises(ValueError):
            compare(a, a[:-1])

    def test_footer_and_duplicate(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            a = pathlib.Path(tmp) / "a.img"
            b = pathlib.Path(tmp) / "b.img"
            a.write_bytes(self.fixture() + FOOTER)
            b.write_bytes(self.fixture())
            r = report([a, b])
            self.assertTrue(r["comparisons"][0]["payloads_match"])
            self.assertFalse(r["independent_reads_verified"])
            with self.assertRaises(ValueError):
                report([a, a])
            b.write_bytes(bytes(RAW) + b"unrecognized")
            with self.assertRaises(ValueError):
                report([a, b])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("images", nargs="*", type=pathlib.Path)
    p.add_argument("--test", action="store_true")
    args = p.parse_args()
    if args.test:
        unittest.main(argv=["test"])
    else:
        try:
            print(json.dumps(report(args.images), indent=2))
        except (OSError, ValueError):
            print(json.dumps({"error": "Invalid, unreadable, duplicate or non-V2 image; supply 2 to 8 distinct backups",
                              "radio_io": False, "flash_allowed": False}))
            raise SystemExit(1)
