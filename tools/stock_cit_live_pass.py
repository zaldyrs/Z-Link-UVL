"""Opt-in stock CI-T UHF FM pass controller, based on validated observer ZIP.
No PTT, TX commands, firmware, reconnect, retry, or automatic restore.
Default is offline preview. Live operation requires manual RX setup and active pass.
"""
import argparse
import datetime as dt
import json
import math
import pathlib
import time
import unittest
import zipfile
from stock_cit_pass_plan import load_package, plan_pass, stamp, iso
from stock_cit_read import read_one
from stock_cit_tune_test import read_ack

SUPPORTED = {"SO-50": (27607, 436795000), "ISS-FM": (25544, 437800000)}

def select(data, mode, aos, now):
    if mode not in SUPPORTED:
        raise ValueError("First live controller supports SO-50 and ISS-FM only")
    candidates = [p for p in data["passes"] if p["mode_id"] == mode
                  and stamp(p["aos_utc"]) == stamp(aos)]
    if len(candidates) != 1:
        raise ValueError("Exact pass not found; use freshly generated pass list")
    p = candidates[0]
    if (p["norad"], p["rx_hz"]) != SUPPORTED[mode] or p["mode"] != "FM":
        raise ValueError("Unexpected satellite identity or downlink")
    rows = plan_pass(data, p, now)
    stop = min(stamp(p["los_utc"]), stamp(data["valid_until_utc"]))
    rows = [r for r in rows if r["utc"] < stop]
    if not rows:
        raise ValueError("No samples strictly before LOS or package expiry")
    base = p["rx_hz"]
    if any(abs(r["target_hz"]-base)>30000 or r["target_hz"]%100 for r in rows):
        raise ValueError("Unexpected frequency correction")
    if any(b["utc"]-a["utc"]!=1 for a,b in zip(rows,rows[1:])):
        raise ValueError("Noncontiguous tracking window")
    return p, rows

def frame(hz, base):
    if type(hz) is not int or base not in (436795000,437800000) or abs(hz-base)>30000 or hz%100:
        raise ValueError("Outside fixed supported RX profile")
    digits=f"{hz:010d}"
    return bytes.fromhex("FE FE A4 E0 05")+bytes(int(digits[i:i+2],16) for i in range(8,-1,-2))+b"\xfd"

def track(s, rows, base, expiry, los, reader=read_one, acknowledge=read_ack,
          wall=time.time, mono=time.monotonic, sleep=time.sleep, emit=None):
    expected=base
    samples=0
    tunes=0
    attempts=0
    w0,m0=wall(),mono()
    stop=min(expiry,los)
    status="complete"
    error=None
    def checked_time():
        now=wall()
        if abs((now-w0)-(mono()-m0))>.5:
            raise ValueError("Wall clock changed; tracking stopped")
        if now>=stop:
            raise ValueError("Pass or package expired")
        return now
    try:
        if not rows or rows[0]["utc"]-w0>2 or w0-rows[0]["utc"]>.5:
            raise ValueError("Start only during the selected pass")
        for row in rows:
            sec=row["utc"]
            now=checked_time()
            if now<sec:
                sleep(sec-now)
            now=checked_time()
            if not sec<=now<=sec+.5:
                raise ValueError("Missed tracking deadline")
            before=reader(s,3)["frequency_hz"]
            if before!=expected:
                raise ValueError("Unexpected radio frequency; manual change or wrong VFO")
            target=row["target_hz"]
            if before!=target:
                wire=frame(target,base)
                s.reset_input_buffer()
                if checked_time()>sec+.5:
                    raise ValueError("Late tuning request")
                attempts+=1
                if s.write(wire)!=len(wire):
                    raise OSError("Incomplete write")
                s.flush()
                if acknowledge(s) is not True:
                    raise ValueError("No positive tuning acknowledgment")
                if reader(s,3)["frequency_hz"]!=target:
                    raise ValueError("Frequency readback mismatch")
                tunes+=1
                expected=target
            samples+=1
            if emit:
                emit({"utc":iso(sec),"target_hz":target,"verified_hz":expected,
                      "changed":before!=target})
    except KeyboardInterrupt:
        status="operator_stop"
    except (ValueError,OSError,TimeoutError) as exc:
        status="stopped"
        error=str(exc)
    return {"status":status,"verified_samples":samples,"requested_samples":len(rows),
            "tune_attempts":attempts,"verified_tunes":tunes,"last_verified_hz":expected if samples else None,
            "error":error,"retry_sent":False,"restore_manually_hz":base,
            "check_radio_display":True}

def live(port,data,mode,aos,*,emit=None,on_open=None):
    import serial
    from serial.tools import list_ports
    now=time.time()
    p,rows=select(data,mode,aos,now)
    if not stamp(p["aos_utc"])<=now<stamp(p["los_utc"]) or rows[0]["utc"]-now>2:
        raise ValueError("Selected pass is not in active tracking window; no radio access")
    if len([x for x in list_ports.comports() if x.device.upper()==port.upper()
            and x.vid==0x2e3c and x.pid==0x9900])!=1:
        raise ValueError("Expected TYT USB device not found")
    s=serial.Serial(port=None,baudrate=115200,timeout=.1,write_timeout=1,
                    rtscts=False,dsrdtr=False)
    s.dtr=False
    s.rts=False
    s.port=port
    with s:
        if on_open is not None:
            on_open()
        # Recompute remaining plan after opening the port; never replay missed samples.
        now=time.time()
        p,rows=select(data,mode,aos,now)
        return track(s,rows,p["rx_hz"],stamp(data["valid_until_utc"]),stamp(p["los_utc"]),
                     emit=emit if emit is not None else lambda row:print(json.dumps(row),flush=True))

class Fake:
    def __init__(self,hz=436795000):
        self.hz=hz
        self.t=1000.
        self.writes=[]
    def reset_input_buffer(self): pass
    def flush(self): pass
    def write(self,wire):
        self.writes.append(wire)
        self.hz=sum(int(f"{b:02x}")*100**i for i,b in enumerate(wire[5:-1]))
        return len(wire)
    def read(self,s,c):
        if c!=3: raise AssertionError("Unexpected read")
        return {"frequency_hz":self.hz}
    def clock(self): return self.t
    def sleep(self,sec): self.t+=sec

class Tests(unittest.TestCase):
    def simulate(self,s,ack=True,expiry=1010):
        rows=[{"utc":1000+i,"target_hz":hz} for i,hz in enumerate((436795100,436795100,436794900))]
        return track(s,rows,436795000,expiry,1010,reader=s.read,
                     acknowledge=lambda _:ack,wall=s.clock,mono=s.clock,sleep=s.sleep)
    def test_success(self):
        s=Fake()
        r=self.simulate(s)
        self.assertEqual(r["status"],"complete")
        self.assertEqual(r["verified_samples"],3)
        self.assertEqual(r["verified_tunes"],2)
        self.assertEqual(s.writes,[frame(436795100,436795000),frame(436794900,436795000)])
    def test_wrong_frequency(self):
        s=Fake(433525000)
        self.assertEqual(self.simulate(s)["status"],"stopped")
        self.assertFalse(s.writes)
    def test_ack_and_expiry(self):
        s=Fake()
        self.assertEqual(self.simulate(s,False)["status"],"stopped")
        self.assertEqual(len(s.writes),1)
        s=Fake()
        self.assertEqual(self.simulate(s,expiry=1001)["status"],"stopped")
        self.assertEqual(len(s.writes),1)
    def test_bounds(self):
        self.assertEqual(frame(436795100,436795000),bytes.fromhex("FE FE A4 E0 05 00 51 79 36 04 FD"))
        with self.assertRaises(ValueError):frame(436900000,436795000)
    def test_missed_start(self):
        s=Fake()
        s.t=1003.
        self.assertEqual(self.simulate(s)["status"],"stopped")
        self.assertFalse(s.writes)

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("package",nargs="?",type=pathlib.Path)
    a.add_argument("--mode-id",choices=sorted(SUPPORTED))
    a.add_argument("--aos-utc")
    a.add_argument("--port")
    a.add_argument("--confirm-normal-cit-rx-only",action="store_true")
    a.add_argument("--test",action="store_true")
    args=a.parse_args()
    if args.test:
        unittest.main(argv=["test"])
    elif args.package and args.mode_id and args.aos_utc:
        try:
            now=time.time()
            data=load_package(args.package,now)
            p,rows=select(data,args.mode_id,args.aos_utc,now)
            if args.port and args.confirm_normal_cit_rx_only:
                out=live(args.port,data,args.mode_id,args.aos_utc)
                print(json.dumps({"summary":out},indent=2))
                raise SystemExit(0 if out["status"]=="complete" else 1)
            if args.port or args.confirm_normal_cit_rx_only:
                raise ValueError("Live operation requires both port and manual RX-only confirmation")
            print(json.dumps({"radio_io":False,"mode_id":args.mode_id,
                              "aos_utc":p["aos_utc"],"los_utc":p["los_utc"],
                              "base_rx_hz":p["rx_hz"],"first_utc":iso(rows[0]["utc"]),
                              "last_utc":iso(rows[-1]["utc"]),"samples":len(rows),
                              "min_rx_hz":min(x["target_hz"] for x in rows),
                              "max_rx_hz":max(x["target_hz"] for x in rows)},indent=2))
        except (ValueError,OSError,TimeoutError,KeyError,TypeError,zipfile.BadZipFile) as exc:
            print(json.dumps({"error":str(exc),"check_radio_display":True,"retry_sent":False}))
            raise SystemExit(1)
    else:
        a.error("Provide package, exact mode ID and AOS UTC, or --test")
