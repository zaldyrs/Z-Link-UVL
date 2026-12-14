"""Supervised standby and offline real-orbit replay for Z-Link SAT.
Default replay uses virtual radio and virtual clock only. No serial access.
Standby is an explicit, foreground, bounded opt-in to the existing live controller.
"""
import argparse
import json
import math
import pathlib
import time
import unittest
import zipfile
from stock_cit_pass_plan import load_package, stamp, iso
from stock_cit_live_pass import select, track, live, SUPPORTED

MAX_STANDBY = 900

class VirtualRadio:
    def __init__(self, base, start):
        self.hz = base
        self.t = float(start)
        self.writes = 0
    def reset_input_buffer(self): pass
    def flush(self): pass
    def write(self, wire):
        if len(wire) != 11 or wire[:5] != bytes.fromhex("FE FE A4 E0 05") or wire[-1] != 0xfd:
            raise ValueError("Unexpected simulated command")
        self.hz = sum(int(f"{b:02x}")*100**i for i,b in enumerate(wire[5:-1]))
        self.writes += 1
        return len(wire)
    def read_freq(self, s, cmd):
        if cmd != 3: raise ValueError("Unexpected simulated read")
        return {"frequency_hz": self.hz}
    def clock(self): return self.t
    def sleep(self, seconds): self.t += seconds

def geometry(p, t):
    pts = p["points"]
    j=0
    while j+1 < len(pts)-1 and t > pts[j+1]["utc"]:
        j += 1
    a,b = pts[j],pts[j+1]
    f=(t-a["utc"])/(b["utc"]-a["utc"])
    if not 0 <= f <= 1:
        raise ValueError("Geometry extrapolation forbidden")
    az0,az1=a["az_deg"],b["az_deg"]
    az=(az0+((az1-az0+180)%360-180)*f)%360
    return {"az_deg":round(az,1),
            "el_deg":round(a["el_deg"]+(b["el_deg"]-a["el_deg"])*f,1)}

def replay(data, mode, aos, now, emit=None):
    p,rows=select(data,mode,aos,now)
    base=p["rx_hz"]
    virtual=VirtualRadio(base,rows[0]["utc"])
    snapshots=[]
    first=rows[0]["utc"]
    last=rows[-1]["utc"]
    def report(row):
        t=stamp(row["utc"])
        if (t-first)%30==0 or t==last:
            item=dict(row, **geometry(p,t), offset_hz=row["target_hz"]-base,
                      readback_kind="simulated")
            snapshots.append(item)
            if emit: emit(item)
    out=track(virtual,rows,base,stamp(data["valid_until_utc"]),stamp(p["los_utc"]),
              reader=virtual.read_freq,acknowledge=lambda _:True,
              wall=virtual.clock,mono=virtual.clock,sleep=virtual.sleep,emit=report)
    return dict(out,radio_io=False,simulation=True,mode_id=mode,base_rx_hz=base,
                simulated_writes=virtual.writes,first_utc=iso(first),last_utc=iso(last),
                snapshots=snapshots)

def standby(start, expiry, los, launch, wall=time.time, mono=time.monotonic,
            sleep=time.sleep, emit=None):
    w0,m0=wall(),mono()
    if start-w0>MAX_STANDBY:
        raise ValueError("Standby limited to 15 minutes before first tracking sample")
    if not start<min(expiry,los) or w0>=min(expiry,los):
        raise ValueError("Expired tracking window")
    last_report=None
    while True:
        now=wall()
        if abs((now-w0)-(mono()-m0))>.5:
            raise ValueError("Wall clock changed during standby")
        if now>=min(expiry,los):
            raise ValueError("Pass or package expired in standby")
        remaining=start-now
        if remaining<=0:
            if remaining< -2:
                raise ValueError("Missed standby launch; restart with fresh selection")
            return launch()
        if emit and (last_report is None or now-last_report>=10):
            emit({"state":"standby","seconds_to_start":math.ceil(remaining),
                  "radio_io":False})
            last_report=now
        sleep(min(1,remaining))

def supervised(path, port, mode, aos, emit=None, *, sample_emit=None, on_open=None, expected_data=None):
    now=time.time()
    data=load_package(path,now)
    if expected_data is not None and data!=expected_data:
        raise ValueError("Observer package changed before arming")
    p,rows=select(data,mode,aos,now)
    start=rows[0]["utc"]
    def launch():
        fresh=load_package(path,time.time())
        if fresh!=data:
            raise ValueError("Observer package changed; review and re-arm")
        return live(port,fresh,mode,aos,emit=sample_emit,on_open=on_open)
    return standby(start,stamp(data["valid_until_utc"]),stamp(p["los_utc"]),
                   launch,emit=emit)

class Tests(unittest.TestCase):
    def fixture(self):
        from stock_cit_pass_plan import Tests as PlannerTests
        t,d,p=PlannerTests().fixture()
        d["modes"][0]["id"]="ISS-FM"
        p["mode_id"]="ISS-FM"
        p["los_utc"]=iso(t+90.5)
        for i,row in enumerate(p["points"]):
            row["az_deg"]=(350+10*i)%360
        return t,d,p
    def test_replay(self):
        t,d,p=self.fixture()
        out=replay(d,"ISS-FM",p["aos_utc"],t)
        self.assertEqual(out["status"],"complete")
        self.assertEqual(out["verified_samples"],31)
        self.assertFalse(out["radio_io"])
        self.assertTrue(out["simulation"])
        self.assertEqual(out["snapshots"][0]["az_deg"],350)
        self.assertEqual(geometry(p,t+75)["az_deg"],0)
        self.assertEqual(geometry(p,t+67.5)["az_deg"],355)
        self.assertEqual(out["snapshots"][-1]["target_hz"],437791200)
    def test_exact_los_excluded(self):
        t,d,p=self.fixture()
        p["los_utc"]=iso(t+90)
        out=replay(d,"ISS-FM",p["aos_utc"],t)
        self.assertEqual(out["status"],"complete")
        self.assertEqual(out["verified_samples"],30)
        self.assertEqual(out["last_utc"],iso(t+89))
    def test_standby(self):
        v=VirtualRadio(436795000,1000)
        events=[]
        def launch():
            self.assertGreaterEqual(v.t,1012)
            events.append("launch")
            return 42
        out=standby(1012,1100,1090,launch,wall=v.clock,mono=v.clock,sleep=v.sleep,
                    emit=lambda row:events.append(row))
        self.assertEqual(out,42)
        self.assertEqual(events[-1],"launch")
        self.assertTrue(all(not e["radio_io"] for e in events[:-1]))
        self.assertEqual(v.writes,0)
    def test_reject_standby(self):
        v=VirtualRadio(436795000,1000)
        def no_launch(): self.fail("Launch forbidden")
        for start,expiry,los in [(1901,2000,2000),(1010,1009,1100),(990,1100,1100)]:
            with self.assertRaises(ValueError):
                standby(start,expiry,los,no_launch,wall=v.clock,mono=v.clock,sleep=v.sleep)
    def test_clock_jump(self):
        v=VirtualRadio(436795000,1000)
        with self.assertRaises(ValueError):
            standby(1010,1100,1100,lambda:self.fail("Launch forbidden"),
                    wall=v.clock,mono=lambda:1000,sleep=v.sleep)

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("package",nargs="?",type=pathlib.Path)
    a.add_argument("--mode-id",choices=sorted(SUPPORTED))
    a.add_argument("--aos-utc")
    a.add_argument("--standby",action="store_true")
    a.add_argument("--port")
    a.add_argument("--confirm-normal-cit-rx-only",action="store_true")
    a.add_argument("--test",action="store_true")
    args=a.parse_args()
    if args.test:
        unittest.main(argv=["test"])
    elif args.package and args.mode_id and args.aos_utc:
        try:
            if args.standby and args.port and args.confirm_normal_cit_rx_only:
                out=supervised(args.package,args.port,args.mode_id,args.aos_utc,
                               emit=lambda r:print(json.dumps(r),flush=True))
            elif not (args.standby or args.port or args.confirm_normal_cit_rx_only):
                now=time.time()
                data=load_package(args.package,now)
                out=replay(data,args.mode_id,args.aos_utc,now,
                           emit=lambda r:print(json.dumps(r),flush=True))
                out.pop("snapshots")
            else:
                raise ValueError("Standby requires port and manual RX-only confirmation")
            print(json.dumps({"summary":out},indent=2))
            raise SystemExit(0 if out["status"]=="complete" else 1)
        except KeyboardInterrupt:
            print(json.dumps({"status":"operator_stop","check_radio_display":True}))
            raise SystemExit(1)
        except (ValueError,OSError,TimeoutError,KeyError,TypeError,zipfile.BadZipFile) as exc:
            print(json.dumps({"error":str(exc),"check_radio_display":True,"retry_sent":False}))
            raise SystemExit(1)
    else:
        a.error("Provide observer ZIP, mode ID and exact AOS, or --test")
