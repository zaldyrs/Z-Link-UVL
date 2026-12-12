from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from mod05_locations import compare, correlate, image, language, repeated_fragments


class Locations(unittest.TestCase):
    def test_no_implicit_approval(self):
        for data, reason in [(b"abcd", "unchanged_stock"), (b"abc", "size_mismatch"),
                             (b"aZZd", "unapproved_changes")]:
            result = compare(b"abcd", data)
            self.assertFalse(result["flash_allowed"])
            self.assertEqual(result["reason"], reason)
        result = compare(b"abcde", b"XXcdY")
        self.assertEqual((result["unapproved_bytes"], result["changed_runs"]), (3, 2))

    def test_repetition(self):
        raw = bytearray()
        for i in range(0xa10//16):
            raw.extend(i.to_bytes(16, "little"))
        self.assertEqual(repeated_fragments(raw)["repeated_16_byte_groups"], 0)
        raw[0x810:] = raw[0x610:0x810]
        info = repeated_fragments(raw)
        self.assertEqual(info["groups_spanning_length_boundary"], 32)
        self.assertEqual(info["groups_at_same_sector_phase"], 32)
        self.assertEqual(info["copies_of_0x610_sector_after_length_boundary"], ["0x810"])

    def test_known_positive(self):
        lang = bytearray(1200)
        struct.pack_into("<HHI", lang, 96, 9, 32, 128)
        for i in range(9):
            pos = 128+(18+i)*32
            lang[pos:pos+9] = f"EXAMPLE {i}".encode()
        entries = {196: (900, 1, 1, 916, 919, 932), 197: (932, 1, 1, 948, 951, 964)}
        with patch.object(language, "inspect"), patch.object(image, "inspect", return_value=entries):
            info = correlate(b"EXAMPLE 2"+bytes(23), lang, bytes(964))
        hits = info["exact_fir_match_counts"]
        self.assertEqual(hits["slot_2_padded"], 1)
        self.assertEqual(hits["slot_2_ascii"], 1)
        self.assertEqual(hits["slot_2_utf16le"], 0)
        self.assertEqual(hits["slot_1_ascii"], 0)


if __name__ == "__main__":
    unittest.main()
