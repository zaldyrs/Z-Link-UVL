import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_local_map_pack import build, validate_png


def png():
    def chunk(typ, data):
        return struct.pack(">I", len(data)) + typ + data + struct.pack(">I", zlib.crc32(typ + data) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 256, 256, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\x00" * (256 * 769))) + chunk(b"IEND", b"")


class PackTest(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "1" / "1" / "0.png"
            p.parent.mkdir(parents=True)
            p.write_bytes(png())
            result = json.loads(build(root, "Fixture", "Test attribution", "Test only", [0, 0]))
            self.assertEqual(result["schema"], "zlink.raster.xyz.v1")
            self.assertEqual(len(result["tiles"]), 1)
            self.assertEqual(result["tiles"][0]["x"], 1)
            with self.assertRaises(ValueError):
                build(root, "Fixture", "", "Test only", [0, 0])
            (p.parent / "2.png").write_bytes(png())
            with self.assertRaises(ValueError):
                build(root, "Fixture", "Test", "Test only", [0, 0])

    def test_crc(self):
        data = bytearray(png())
        data[-1] ^= 1
        with self.assertRaises(ValueError):
            validate_png(bytes(data))
        with self.assertRaises(ValueError):
            validate_png(png()[:-12])


if __name__ == "__main__":
    unittest.main()
