"""Bounded stock CI-T frequency monitor. Only validated command 03.
Stop on first error; no tune, PTT, reconnect, retry or firmware write.
"""
import argparse
import json
import statistics
import time
import unittest
from stock_cit_read import read_one, request

def monitor(s, count=30, interval=1.0, emit=None, reader=read_one,
            clock=time.monotonic, sleep=time.sleep):
    if not 1 <= count <= 120 or not 0.5 <= interval <= 5:
        raise ValueError("count must be 1..120, interval 0.5..5 seconds")
    samples = []
    error = None
    for i in range(count):
        started = clock()
        try:
            hz = reader(s, 3)["frequency_hz"]
        except (OSError, ValueError, TimeoutError) as e:
            error = str(e)
            break
        latency = max(0, (clock() - started)*1000)
        sample = {"sample": i+1, "frequency_hz": hz, "response_ms": round(latency, 1)}
        samples.append(sample)
        if emit:
            emit(sample)
        if i+1 < count:
            sleep(max(0, interval - (clock()-started)))
    timings = [x["response_ms"] for x in samples]
    return {"requested": count, "received": len(samples),
            "complete": len(samples)==count and error is None,
            "frequency_changes": sum(a["frequency_hz"] != b["frequency_hz"]
                                     for a,b in zip(samples,samples[1:])),
            "median_response_ms": round(statistics.median(timings), 1) if timings else None,
            "max_response_ms": max(timings) if timings else None,
            "error": error, "retry_sent": False}

def run(port, count, interval, emit=None):
    import serial
    from serial.tools import list_ports
    if len([x for x in list_ports.comports() if x.device.upper()==port.upper()
            and x.vid==0x2e3c and x.pid==0x9900]) != 1:
        raise ValueError("Expected TYT USB VID/PID not found")
    s = serial.Serial(port=None, baudrate=115200, timeout=.1, write_timeout=1,
                      rtscts=False, dsrdtr=False)
    s.dtr = False
    s.rts = False
    s.port = port
    with s:
        return monitor(s, count, interval,
                       emit=emit if emit is not None else lambda row: print(json.dumps(row), flush=True))

class Tests(unittest.TestCase):
    def test_sequence(self):
        seq = iter([433525000, 433525000, 145500000])
        def read(s,c):
            self.assertEqual(c,3)
            self.assertEqual(request(c), bytes.fromhex("FE FE A4 E0 03 FD"))
            return {"frequency_hz": next(seq)}
        out=monitor(None,3,reader=read,sleep=lambda _:None)
        self.assertTrue(out["complete"])
        self.assertEqual(out["received"],3)
        self.assertEqual(out["frequency_changes"],1)
    def test_stop(self):
        calls=[]
        def read(s,c):
            calls.append(c)
            raise TimeoutError("no response")
        out=monitor(None,30,reader=read,sleep=lambda _:None)
        self.assertEqual(calls,[3])
        self.assertFalse(out["complete"])
        self.assertEqual(out["received"],0)
        self.assertFalse(out["retry_sent"])
        self.assertIsNone(out["median_response_ms"])
    def test_bounds(self):
        for count,interval in [(0,1),(121,1),(1,.1),(1,6)]:
            with self.assertRaises(ValueError):
                monitor(None,count,interval)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--test",action="store_true")
    p.add_argument("--port")
    p.add_argument("--count",type=int,default=30,choices=range(1,121),metavar="1..120")
    p.add_argument("--interval",type=float,default=1.0)
    p.add_argument("--confirm-normal-cit",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    elif a.port and a.confirm_normal_cit and .5 <= a.interval <= 5:
        try:
            result=run(a.port,a.count,a.interval)
            print(json.dumps({"summary":result},indent=2))
            raise SystemExit(0 if result["complete"] else 1)
        except (ValueError,OSError,TimeoutError) as e:
            print(json.dumps({"error":str(e),"retry_sent":False}))
            raise SystemExit(1)
    else:
        p.error("Confirm normal mode and CI-T; interval 0.5..5 seconds")
