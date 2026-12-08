"""One controlled CI-T tuning experiment. Requires operator RX-only setup.
No PTT, flash, codeplug upload, automatic repeat or rollback.
"""
import argparse
import json
import time
import unittest
from stock_cit_read import read_one

START = 433500000
TARGET = 433525000

def tune_frame():
    return bytes.fromhex("FE FE A4 E0 05 00 50 52 33 04 FD")

def ack(frame):
    body = frame[2:-1].lstrip(b"\xfe")
    if frame.startswith(b"\xfe\xfe") and frame.endswith(b"\xfd"):
        if body == b"\xe0\xa4\xfb":
            return True
        if body == b"\xe0\xa4\xfa":
            return False
    return None

def read_ack(s):
    deadline = time.monotonic() + 3
    buf = bytearray()
    for _ in range(512):
        if time.monotonic() >= deadline:
            break
        b = s.read(1)
        if not b:
            continue
        buf.extend(b)
        if b == b"\xfd":
            result = ack(bytes(buf))
            if result is not None:
                return result
            buf.clear()
    return None

def experiment(s):
    before = read_one(s, 3)["frequency_hz"]
    if before != START:
        return {"before_hz": before, "tune_sent": False,
                "status": "start_frequency_mismatch"}
    s.reset_input_buffer()
    s.write(tune_frame())
    s.flush()
    reply = read_ack(s)
    result = {"before_hz": before, "target_hz": TARGET, "tune_sent": True,
              "ack": "OK" if reply is True else "NG" if reply is False else "none"}
    try:
        after = read_one(s, 3)["frequency_hz"]
        result["after_hz"] = after
        result["status"] = ("readback_matches" if after == TARGET
                            else "readback_mismatch")
    except (ValueError, TimeoutError, OSError) as e:
        result.update(status="readback_unconfirmed", error=str(e))
    return result

def run(port):
    import serial
    from serial.tools import list_ports
    p = [x for x in list_ports.comports() if x.device.upper() == port.upper()
         and x.vid == 0x2e3c and x.pid == 0x9900]
    if len(p) != 1:
        raise ValueError("TYT USB port not found")
    s = serial.Serial(port=None, baudrate=115200, timeout=.1, write_timeout=1,
                      rtscts=False, dsrdtr=False)
    s.dtr = False
    s.rts = False
    s.port = port
    with s:
        return experiment(s)

class Tests(unittest.TestCase):
    def test_frame(self):
        f = tune_frame()
        self.assertEqual(f[:5], bytes.fromhex("FE FE A4 E0 05"))
        self.assertEqual(f[-1], 0xfd)
        self.assertEqual(sum(((x >> 4)*10+(x & 15))*100**i
                             for i,x in enumerate(f[5:-1])), TARGET)
    def test_ack(self):
        self.assertTrue(ack(bytes.fromhex("FE FE E0 A4 FB FD")))
        self.assertFalse(ack(bytes.fromhex("FE FE E0 A4 FA FD")))
        self.assertIsNone(ack(tune_frame()))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true")
    p.add_argument("--port")
    p.add_argument("--confirm-normal-cit-rx-only", action="store_true")
    a = p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    elif a.port and a.confirm_normal_cit_rx_only:
        try:
            print(json.dumps(run(a.port), indent=2))
        except (OSError, ValueError, TimeoutError) as e:
            print(json.dumps({"error": str(e), "retry_sent": False,
                              "check_radio_display": True}))
            raise SystemExit(1)
    else:
        p.error("Confirm normal mode, CI-T and RX-only preparation first")
