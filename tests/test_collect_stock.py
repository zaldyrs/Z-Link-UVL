import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import collect_stock_30921 as collector
from recovery_set_30921 import EXPECTED


class TestCollector(unittest.TestCase):
    def test_nested(self):
        self.assertEqual(collector.EXPECTED, EXPECTED)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "outer.zip"
            out = Path(tmp) / "review.zip"
            inner = io.BytesIO()
            with ZipFile(inner, "w") as z:
                z.writestr("CPS/stock.Fir", b"abc")
                z.writestr("CPS/program.exe", b"ignored")
            with ZipFile(src, "w") as z:
                z.writestr("old/stock.Fir", b"bad")
                z.writestr("windows.zip", inner.getvalue())
            with self.assertRaises(ValueError):
                collector.collect(src, out)
            self.assertFalse(out.exists())
            ref = {"stock.Fir": (3, hashlib.sha256(b"abc").hexdigest())}
            collector.collect(src, out, ref)
            with ZipFile(out) as z:
                self.assertEqual(z.namelist(), ["stock.Fir"])
                self.assertEqual(z.read("stock.Fir"), b"abc")
            with self.assertRaises(FileExistsError):
                collector.collect(src, out, ref)
            repeat = Path(tmp) / "repeat.zip"
            collector.collect(src, repeat, ref)
            self.assertEqual(out.read_bytes(), repeat.read_bytes())


if __name__ == "__main__":
    unittest.main()
