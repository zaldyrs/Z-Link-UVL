import datetime as dt
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from aprs_rx_decode import decode, Collector, Unsupported
from companion_ble_rx import Kiss

NOW="2026-12-09T14:00:00+00:00"
# Synthetic frames; never transmitted.
def addr(name,ssid=0,last=False):
    return bytes(ord(c)<<1 for c in name.ljust(6))+bytes([0x60|ssid<<1|int(last)])
def ui(info,via=False):
    return addr("APRS")+addr("TEST1",2,not via)+(addr("WIDE1",1,True) if via else b"")+b"\x03\xf0"+info
def kiss(raw):
    return b"\xc0\x00"+raw.replace(b"\xdb",b"\xdb\xdd").replace(b"\xc0",b"\xdb\xdc")+b"\xc0"
class Tests(unittest.TestCase):
    def test_position(self):
        d=decode(ui(b"!0636.00S/10648.00E>demo",True),NOW)
        self.assertEqual(d["callsign"],"TEST1-2")
        self.assertAlmostEqual(d["lat"],-6.6)
        self.assertAlmostEqual(d["lon"],106.8)
        self.assertEqual(d["source"],"unknown")
    def test_boundaries(self):
        d=decode(ui(b"=9000.00N/18000.00W>"),NOW)
        self.assertEqual((d["lat"],d["lon"]),(90,-180))
        for info in (b"!9060.00N/18000.00E>",b"!9000.01N/18000.00E>",b"!0000.00N/18000.01E>"):
            with self.assertRaises(ValueError):decode(ui(info),NOW)
    def test_unsupported(self):
        for info in (b":MESSAGE",b"/092100z0636.00S/10648.00E>",b"!063 .  S/10648.00E>",b"!/compressedstuff12345"):
            with self.assertRaises(Unsupported):decode(ui(info),NOW)
    def test_invalid(self):
        for raw in (b"",ui(b"!0636.00S/10648.00E>")[:14],b"\xff"+ui(b"!0636.00S/10648.00E>")[1:]):
            with self.assertRaises(ValueError):decode(raw,NOW)
    def test_fragmented_export(self):
        c=Collector(clock=lambda:dt.datetime.fromisoformat(NOW));p=Kiss(c)
        raw=kiss(ui(b"!0636.00S/10648.00E>demo"))
        for chunk in (raw[:3],raw[3:12],raw[12:],raw,kiss(ui(b":MESSAGE"))):
            p.feed(chunk)
        self.assertEqual(len(c.positions),1)
        self.assertEqual(c.duplicates,1)
        self.assertEqual(c.unsupported,1)
        self.assertFalse(c.export()["demo"])
        self.assertIsNone(c.export()["own"])

if __name__=="__main__":
    unittest.main()
