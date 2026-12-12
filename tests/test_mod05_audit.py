import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from mod05_audit import header, regions


class StockAudit(unittest.TestCase):
    def test_sparse(self):
        raw = b"000000100002AABB\n000000120001CC\n00000020000100\n"
        self.assertEqual(regions(raw), dict(records=3, payload_bytes=4,
                         spans=[["0x10", "0x13"], ["0x20", "0x21"]]))

    def test_reject(self):
        for raw in (b"", b"FFFFFFFF00020000\n", b"000000000001FF\n"*2,
                    b"000000000002FF\n", b"000000000001FF", b"000000000001ZZ\n"):
            with self.assertRaises(ValueError):
                regions(raw)

    def test_header(self):
        raw = bytearray([255])*2065
        raw[20:24] = (1).to_bytes(4, "little")
        raw[24:32] = b"3.09.21 "
        raw[52:72] = b"2026-09-21 15:32:18 "
        self.assertIsNone(header(raw)["executable_offset"])
        for index in (20, 24, 71, 72, 527):
            bad = raw.copy()
            bad[index] ^= 1
            with self.assertRaises(ValueError):
                header(bad)


if __name__ == "__main__":
    unittest.main()
