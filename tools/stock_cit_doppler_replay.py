"""Fixed accelerated Doppler replay on a stock UVL-15W, not a real pass.
Default is offline preview. Live mode is opt-in, normal VFO only.
No PTT, arbitrary targets, reconnect, retry, or firmware operations.
"""
import argparse
import json
import statistics
import time
import unittest
from stock_cit_read import read_one
from stock_cit_tune_test import read_ack

BASE = 433525000
C = 299792458
STEP = 100
RATES = tuple(range(-6000, 6001, 600))  # m/s; positive means receding

def plan():
    return [
        {"range_rate_m_s": v,
         "target_hz": BASE + STEP * round(-BASE * v / C / STEP)}
        for v in RATES
    ] + [{"range_rate_m_s": None, "target_hz": BASE}]

def frame(hz):
    if hz not in {row["target_hz"] for row in plan()}:
        raise ValueError("Outside fixed replay")
    digits = f"{hz:010d}"
    data = bytes(int(digits[i:i+2], 16) for i in range(8, -1, -2))
    return bytes.fromhex("FE FE A4 E0 05") + data + b"\xfd"

def replay(s, reader=read_one, acknowledge=read_ack,
           sleep=time.sleep, clock=time.monotonic, emit=None):
    expected = BASE
    rows = []
    status = "all_exact"
    error = None
    for item in plan():
        started = clock()
        row = dict(item, tune_attempted=False)
        try:
            row["before_hz"] = reader(s, 3)["frequency_hz"]
            if row["before_hz"] != expected:
                status = "unexpected_frequency_stop"
                rows.append(row)
                if emit: emit(row)
                break
            target = item["target_hz"]
            s.reset_input_buffer()
            row["tune_attempted"] = True
            wire = frame(target)
            sent_at = clock()
            if s.write(wire) != len(wire):
                raise OSError("Incomplete write")
            s.flush()
            ack = acknowledge(s)
            row["ack"] = "OK" if ack is True else "NG" if ack is False else "none"
            if ack is not True:
                status = "ack_not_ok"
                rows.append(row)
                if emit: emit(row)
                break
            row["ack_ms"] = round((clock()-sent_at)*1000,1)
            row["after_hz"] = reader(s, 3)["frequency_hz"]
            row["round_trip_ms"] = round((clock()-sent_at)*1000,1)
            row["error_hz"] = row["after_hz"] - target
            rows.append(row)
            if emit: emit(row)
            if row["error_hz"] != 0:
                status = "readback_mismatch"
                break
            expected = target
            if item["range_rate_m_s"] is not None:
                sleep(max(0, 1-(clock()-started)))
        except (ValueError, OSError, TimeoutError) as exc:
            status = "communication_error"
            error = str(exc)
            if not rows or rows[-1] is not row:
                rows.append(row)
                if emit: emit(row)
            break
    timings = [r["round_trip_ms"] for r in rows if "round_trip_ms" in r]
    complete = status == "all_exact" and len(rows) == len(plan())
    return {"complete": complete, "status": status, "requested": len(plan()),
            "exact_readbacks": sum(r.get("error_hz")==0 and r.get("ack")=="OK" for r in rows),
            "median_round_trip_ms": round(statistics.median(timings),1) if timings else None,
            "max_round_trip_ms": max(timings) if timings else None,
            "baseline_restored": complete and expected==BASE,
            "error": error, "retry_sent": False, "check_radio_display": True}

def run(port):
    import serial
    from serial.tools import list_ports
    matches = [p for p in list_ports.comports() if p.device.upper()==port.upper()
               and p.vid==0x2e3c and p.pid==0x9900]
    if len(matches)!=1:
        raise ValueError("Expected TYT USB VID/PID not found")
    s=serial.Serial(port=None,baudrate=115200,timeout=.1,write_timeout=1,
                    rtscts=False,dsrdtr=False)
    s.dtr=False
    s.rts=False
    s.port=port
    with s:
        return replay(s,emit=lambda row:print(json.dumps(row),flush=True))

class Fake:
    def __init__(self,hz=BASE,offset=0):
        self.hz=hz
        self.offset=offset
        self.writes=[]
    def reset_input_buffer(self): pass
    def flush(self): pass
    def write(self,wire):
        self.writes.append(wire)
        self.hz=sum(int(f"{b:02x}")*100**i for i,b in enumerate(wire[5:-1]))+self.offset
        return len(wire)
    def read_freq(self,c):
        if c!=3: raise AssertionError("Unexpected request")
        return {"frequency_hz":self.hz}

class Tests(unittest.TestCase):
    def simulate(self,s,reply=True):
        return replay(s,reader=lambda s,c:s.read_freq(c),
                      acknowledge=lambda _:reply,sleep=lambda _:None)
    def test_plan(self):
        rows=plan()
        self.assertEqual(len(rows),22)
        self.assertEqual(rows[0]["target_hz"],433533700)
        self.assertEqual(rows[10]["target_hz"],BASE)
        self.assertEqual(rows[20]["target_hz"],433516300)
        self.assertEqual(rows[-1]["target_hz"],BASE)
        self.assertTrue(all(r["target_hz"]%100==0 for r in rows))
        self.assertEqual(frame(BASE),bytes.fromhex("FE FE A4 E0 05 00 50 52 33 04 FD"))
        with self.assertRaises(ValueError): frame(145500000)
    def test_complete(self):
        s=Fake()
        r=self.simulate(s)
        self.assertTrue(r["complete"])
        self.assertTrue(r["baseline_restored"])
        self.assertEqual(r["exact_readbacks"],22)
        self.assertEqual(len(s.writes),22)
    def test_stop(self):
        s=Fake(145500000)
        self.assertEqual(self.simulate(s)["status"],"unexpected_frequency_stop")
        self.assertFalse(s.writes)
        s=Fake(offset=100)
        self.assertEqual(self.simulate(s)["status"],"readback_mismatch")
        self.assertEqual(len(s.writes),1)
        s=Fake()
        self.assertEqual(self.simulate(s,False)["status"],"ack_not_ok")
        self.assertEqual(len(s.writes),1)
    def test_missing_ack(self):
        s=Fake()
        self.assertFalse(self.simulate(s,None)["complete"])
        self.assertEqual(len(s.writes),1)

if __name__=="__main__":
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
        except (ValueError,OSError,TimeoutError) as exc:
            out={"complete":False,"error":str(exc),"check_radio_display":True}
        print(json.dumps({"summary":out},indent=2))
        raise SystemExit(0 if out["complete"] else 1)
    elif not a.port and not a.confirm_normal_cit_rx_only:
        print(json.dumps({"simulation":True,"radio_io":False,"base_hz":BASE,
                          "step_hz":STEP,"sequence":plan()},indent=2))
    else:
        p.error("Live replay requires explicit port and RX-only confirmation")
