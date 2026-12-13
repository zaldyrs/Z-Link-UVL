import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from mod05_preflash import preflight, backups


class Preflight(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a, self.b = [Path(temp.name)/name for name in ("a.img", "b.img")]
        self.data = bytearray([255])*102400
        self.data[0x16b00:0x16b05] = b"EDG1\x02"
        self.data[0xd000:0xd07d] = bytes(125)
        self.data[0xd000] = 1
        self.data[8:16] = b"PRIVATE!"
        self.save()

    def save(self):
        self.a.write_bytes(self.data)
        self.b.write_bytes(self.data)

    def test_equal_never_authorizes(self):
        with patch("mod05_preflash.manifest", return_value=dict(stock_set_clean=True, blockers=[])):
            result = preflight(None, (self.a, self.b))
        self.assertEqual(result["backups"]["flags"], [])
        self.assertFalse(result["flash_allowed"])
        self.assertFalse(result["rollback_verified"])
        self.assertNotIn("PRIVATE", str(result))
        self.assertNotIn(str(self.a), str(result))

    def test_shared_anomaly(self):
        self.data[0x13a00:0x13a06] = bytes.fromhex("0000000003e8")
        self.save()
        result = backups((self.a, self.b))
        self.assertEqual(result["changed_bytes"], 0)
        self.assertEqual(result["flags"], ["group_inconsistencies"])
        for item in result["affected_groups"]:
            group, = item["scan_lists"]
            self.assertEqual(group["group_number"], 27)
            for field in ("duplicate_entries", "out_of_range_entries", "bitmap_disagreements"):
                self.assertEqual(group[field], 1)
        self.assertEqual(self.b.read_bytes(), self.data)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            backups((self.a, self.a))
        self.b.write_bytes(b"short")
        with self.assertRaises(ValueError):
            backups((self.a, self.b))
        self.data[0x13b00:0x13b05] = b"EDG1\x01"
        self.save()
        with self.assertRaises(ValueError):
            backups((self.a, self.b))

    def test_distinct_and_absent(self):
        self.assertEqual(backups(None)["status"], "not_checked")
        self.data[10] ^= 1
        self.b.write_bytes(self.data)
        self.assertEqual(backups((self.a,self.b))["flags"], ["payload_mismatch"])


if __name__ == "__main__":
    unittest.main()
