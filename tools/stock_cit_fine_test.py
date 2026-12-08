"""Fixed, bounded CI-T fine-step experiment; no PTT or firmware operations.
Use normal single VFO, automatic TX disabled, TX inhibit where available.
Stops on first unexpected response. No automatic retry or recovery tuning.
"""
import argparse
import json
import time
import unittest
from stock_cit_read import read_one
from stock_cit_tune_test import read_ack

START = 433525000
TARGETS = (433526000, 433526100, 433524000, START)

def frame(hz):
    if hz not in TARGETS:
        raise ValueError("Outside fixed test sequence")
    digits = f"{hz:010d}"
    bcd = bytes(int(digits[i:i+2], 16) for i in range(8, -1, -2))
    return bytes.fromhex("FE FE A4 E0 05") + bcd + b"\xfd"

def experiment(s, reader=read_one, acknowledge=read_ack, sleep=time.sleep,
               clock=time.monotonic):
    results = []
    expected = START
    try:
        for hz in TARGETS:
            before = reader(s, 3)["frequency_hz"]
            if before != expected:
                return {"complete": False, "steps": results,
                        "status": "unexpected_start_or_manual_change",
                        "observed_hz": before, "check_radio_display": True}
            row = {"before_hz": before, "target_hz": hz, "tune_attempted": False}
            results.append(row)
            s.reset_input_buffer()
            began = clock()
            row["tune_attempted"] = True
            wire = frame(hz)
            if s.write(wire) != len(wire):
                raise OSError("Incomplete write")
            s.flush()
            reply = acknowledge(s)
            row["ack"] = "OK" if reply is True else "NG" if reply is False else "none"
            if reply is not True:
                return {"complete": False, "steps": results, "status": "ack_not_ok",
                        "check_radio_display": True}
            row["ack_ms"] = round((clock()-began)*1000, 1)
            after = reader(s, 3)["frequency_hz"]
            row.update(after_hz=after, error_hz=after-hz,
                       round_trip_ms=round((clock()-began)*1000,1))
            if after != hz:
                return {"complete": False, "steps": results, "status": "readback_mismatch",
                        "check_radio_display": True}
            expected = hz
            if hz != START:
                sleep(1)
        return {"complete": True, "steps": results, "status": "all_exact",
                "baseline_restored_by_final_step": True}
    except (ValueError, OSError, TimeoutError) as e:
        return {"complete": False, "steps": results, "status": "communication_error",
                "error": str(e), "check_radio_display": True}

def run(port):
    import serial
    from serial.tools import list_ports
    matches = [p for p in list_ports.comports()
               if p.device.upper() == port.upper() and p.vid == 0x2e3c and p.pid == 0x9900]
    if len(matches) != 1:
        raise ValueError("Expected TYT USB VID/PID not found")
    s = serial.Serial(port=None, baudrate=115200, timeout=.1, write_timeout=1,
                      rtscts=False, dsrdtr=False)
    s.dtr = False
    s.rts = False
    s.port = port
    with s:
        return experiment(s)

class Fake:
    def __init__(self, hz=START, rounding=False):
        self.hz = hz
        self.rounding = rounding
        self.writes = []
    def reset_input_buffer(self): pass
    def flush(self): pass
    def write(self, wire):
        self.writes.append(wire)
        value = sum(int(f"{b:02x}")*100**i for i,b in enumerate(wire[5:-1]))
        self.hz = (value//1000)*1000 if self.rounding else value
        return len(wire)
    def read(self, command):
        if command != 3:
            raise AssertionError("Unexpected command")
        return {"frequency_hz": self.hz}

class Tests(unittest.TestCase):
    def run_fake(self,s,reply=True):
        return experiment(s,reader=lambda s,c:s.read(c),
                          acknowledge=lambda _:reply,sleep=lambda _:None)
    def test_frame(self):
        self.assertEqual(frame(433526100),bytes.fromhex("FE FE A4 E0 05 00 61 52 33 04 FD"))
        with self.assertRaises(ValueError): frame(145500000)
    def test_full_sequence(self):
        s=Fake()
        result=self.run_fake(s)
        self.assertTrue(result["complete"])
        self.assertEqual(s.hz,START)
        self.assertEqual(s.writes,[frame(hz) for hz in TARGETS])
    def test_rounding_stops(self):
        s=Fake(rounding=True)
        result=self.run_fake(s)
        self.assertEqual(result["status"],"readback_mismatch")
        self.assertEqual(len(s.writes),2)
        self.assertEqual(result["steps"][-1]["error_hz"],-100)
    def test_start_and_ack(self):
        s=Fake(145500000)
        self.assertFalse(self.run_fake(s)["complete"])
        self.assertEqual(s.writes,[])
        s=Fake()
        self.assertEqual(self.run_fake(s,False)["status"],"ack_not_ok")
        self.assertEqual(len(s.writes),1)

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--test",action="store_true")
    p.add_argument("--port")
    p.add_argument("--confirm-normal-cit-rx-only",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    elif a.port and a.confirm_normal_cit_rx_only:
        try:
            out=run(a.port)
        except (OSError,ValueError,TimeoutError) as e:
            out={"complete":False,"error":str(e),"check_radio_display":True}
        print(json.dumps(out,indent=2))
        raise SystemExit(0 if out["complete"] else 1)
    else:
        p.error("Confirm normal CI-T and RX-only preparation")
