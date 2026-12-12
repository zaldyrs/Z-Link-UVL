import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from july_codeplug_audit import RAW, FOOTER
from mod05_readiness import manifest
from mod05_config import KEYS, MASK, preview, report


def fixture(layout):
    raw = bytearray(RAW) + FOOTER + b"unchanged"
    start = 0x13b00 if layout == 1 else 0x16b00
    raw[start:start+5] = b"EDG1" + bytes([layout])
    return raw


class Config(unittest.TestCase):
    def test_readiness(self):
        self.assertFalse(manifest()["flash_allowed"])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mixed = root / "UVL-15W_3.12.09.Fir"
            mixed.write_bytes(b"invalid")
            result = manifest(root, mixed)
            self.assertEqual(result["documents"], "mismatch")
            self.assertEqual(result["unexpected_resources"], [mixed.name])
            self.assertFalse(result["stock_set_clean"])
            self.assertEqual(result, manifest(root, mixed))
            self.assertEqual(result["decision"], "NO_GO")

    def test_mask(self):
        raw = fixture(1)
        raw[MASK+20] = 0xc0
        for bit in range(166):
            key = f"visible_{bit}"
            result = preview(raw, {key: 1})
            expected = raw.copy()
            expected[MASK+bit//8] |= 1 << (bit%8)
            self.assertEqual(result, expected)
            self.assertEqual(preview(result, {key: 0}), raw)
        for key in ("visible_166", "visible_-1", "gps_enabled", "aprs_rf_beacon"):
            with self.assertRaises(ValueError):
                preview(raw, {key: 1})

    def test_keys(self):
        raw = fixture(1)
        self.assertEqual(len(KEYS), 18)
        for key, (address, _) in KEYS.items():
            index = 14 if key.endswith("_short") else 15
            self.assertEqual(preview(raw, {key: index})[address], index)
            with self.assertRaises(ValueError):
                preview(raw, {key: 2})
        raw[0xd440] = 255
        self.assertIsNone(report(raw, {})["original"]["bt_enabled"])

    def test_layout_two(self):
        raw = fixture(2)
        raw[MASK:MASK+256] = bytes(range(256))
        expected = raw.copy()
        expected[0xd407] = 8
        expected[0xd425] = 1
        self.assertEqual(preview(raw, {"brightness_index": 8, "theme": 1}), expected)
        self.assertFalse(report(raw, {})["flash_allowed"])
        for changes in ({"visible_165": 1}, {"top_long": 15}, {"theme": 2},
                        {"theme": True}, {"brightness_index": -1}):
            with self.assertRaises(ValueError):
                preview(raw, changes)
        raw[0xd425] = 255
        with self.assertRaises(ValueError):
            preview(raw, {"theme": 0})
        raw[0x13b00:0x13b05] = b"EDG1\x01"
        for bad in (raw, bytes(RAW), raw[:40]):
            with self.assertRaises(ValueError):
                preview(bad, {})


if __name__ == "__main__":
    unittest.main()
