"""Read-only CI-T RX Doppler planning from existing private observer ZIP.
No serial, network, tuning, TX or firmware operation.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import pathlib
import unittest
import zipfile
import io

UTC = dt.timezone.utc
C = 299792458
LIMIT = 16 * 1024 * 1024

def stamp(s):
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("UTC offset required")
    return t.timestamp()

def read_member(z, name, limit):
    matches = [x for x in z.infolist() if x.filename == name]
    if len(matches) != 1 or matches[0].file_size > limit:
        raise ValueError("Missing, duplicated or oversize member: " + name)
    with z.open(matches[0]) as f:
        raw = f.read(limit + 1)
    if len(raw) != matches[0].file_size:
        raise ValueError("Member size mismatch")
    return raw

def load_package(path, now):
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(read_member(z, "manifest.json", 100000))
        raw = read_member(z, "observer.json", LIMIT)
    if manifest["schema"] != "zlink.observer.manifest.v1":
        raise ValueError("Unsupported manifest")
    meta = manifest["files"]["observer.json"]
    if meta["bytes"] != len(raw) or meta["sha256"] != hashlib.sha256(raw).hexdigest():
        raise ValueError("Observer JSON size/hash mismatch")
    data = json.loads(raw)
    if data["schema"] != "zlink.observer.fm-aprs.v1":
        raise ValueError("Expected Python observer_sync ZIP")
    gen = stamp(data["generated_utc"])
    exp = stamp(data["valid_until_utc"])
    if gen != stamp(manifest["generated_utc"]) or exp != stamp(manifest["valid_until_utc"]):
        raise ValueError("Manifest time mismatch")
    if not gen <= now < exp <= gen + 30*3600:
        raise ValueError("Expired package, future generation or invalid window")
    return data

def plan_pass(data, p, now):
    gen = stamp(data["generated_utc"])
    expiry = stamp(data["valid_until_utc"])
    if not gen <= now < expiry:
        raise ValueError("Package outside validity")
    modes = [m for m in data["modes"] if m["id"] == p["mode_id"]]
    if len(modes) != 1:
        raise ValueError("Mode selection ambiguous")
    m = modes[0]
    if m["mode"] not in ("FM", "APRS") or (m["mode"] == "APRS" and m.get("baud") != 1200):
        raise ValueError("Unsupported service mode")
    base = m["rx_hz"]
    if type(base) is not int or not any(a <= base <= b for a,b in ((136000000,174000000),(400000000,470000000))):
        raise ValueError("RX outside planned band")
    if p["norad"] != m["norad"] or p["mode"] != m["mode"] or p["rx_hz"] != base or p["reference_rx_hz"] != base:
        raise ValueError("Pass and mode mismatch")
    start, end = stamp(p["aos_utc"]), stamp(p["los_utc"])
    epoch = stamp(m["epoch_utc"])
    heard = stamp(m["activity"]["last_heard_utc"])
    if not gen-72*3600 <= epoch <= gen+6*3600 or not gen-7*86400 <= heard <= gen or m["activity"]["heard_reports"] < 1:
        raise ValueError("Stale orbit/activity")
    if not gen <= start < end <= min(expiry,epoch+72*3600,heard+7*86400) or end <= now:
        raise ValueError("Pass ended or outside source validity")
    pts = p["points"]
    if not 2 <= len(pts) <= 3000:
        raise ValueError("Unexpected point count")
    threshold = data["min_el"]
    if type(threshold) is not int or threshold not in (5,10,15,20,30):
        raise ValueError("Unexpected elevation threshold")
    previous = None
    for pt in pts:
        t, rate, el = pt["utc"], pt["range_rate_m_s"], pt["el_deg"]
        if type(t) is not int or not start <= t <= end or not math.isfinite(rate) or abs(rate) >= 20000 or not math.isfinite(el) or not threshold-.05 <= el <= 90:
            raise ValueError("Invalid geometry")
        if previous is not None and not 0 < t-previous <= 15:
            raise ValueError("Missing or unordered points")
        previous = t
    if pts[0]["utc"] != math.ceil(start) or pts[-1]["utc"] != math.floor(end):
        raise ValueError("Missing boundary samples")
    first = max(pts[0]["utc"], math.ceil(now))
    last = pts[-1]["utc"]
    if not first <= last or last-first > 1800:
        raise ValueError("No remaining samples or pass exceeds first-stage limit")
    j = 0
    result = []
    for t in range(first,last+1):
        while j+1 < len(pts)-1 and t > pts[j+1]["utc"]:
            j += 1
        a,b = pts[j],pts[j+1]
        frac = (t-a["utc"])/(b["utc"]-a["utc"])
        rate = a["range_rate_m_s"]+(b["range_rate_m_s"]-a["range_rate_m_s"])*frac
        el = a["el_deg"]+(b["el_deg"]-a["el_deg"])*frac
        if el < threshold:
            continue
        hz = base + 100*round(-base*rate/C/100)
        if not any(lo<=base<=hi and lo<=hz<=hi for lo,hi in ((136000000,174000000),(400000000,470000000))):
            raise ValueError("Corrected frequency outside receive band")
        result.append({"utc":t,"target_hz":hz})
    if not result:
        raise ValueError("No remaining points above elevation threshold")
    return result

def iso(t):
    return dt.datetime.fromtimestamp(t,UTC).isoformat()

def inspect(data,now,index=None):
    options=[]
    for p in data["passes"]:
        try:
            points=plan_pass(data,p,now)
        except ValueError:
            continue
        options.append((p,points))
    options.sort(key=lambda row:row[1][0]["utc"])
    listing=[{"index":i+1,"mode_id":p["mode_id"],"base_rx_hz":p["rx_hz"],
              "aos_utc":p["aos_utc"],"los_utc":p["los_utc"],"max_el_deg":p["max_el_deg"]}
             for i,(p,points) in enumerate(options)]
    if index is None:
        return {"radio_io":False,"passes":listing,"eligible_count":len(listing)}
    if not 1<=index<=len(options):
        raise ValueError("Index outside eligible pass list")
    p,points=options[index-1]
    hz=[r["target_hz"] for r in points]
    return {"radio_io":False,"mode_id":p["mode_id"],"base_rx_hz":p["rx_hz"],
            "first_utc":iso(points[0]["utc"]),"last_utc":iso(points[-1]["utc"]),
            "samples":len(points),"unique_consecutive_tunes":1+sum(a!=b for a,b in zip(hz,hz[1:])),
            "min_rx_hz":min(hz),"max_rx_hz":max(hz),"step_hz":100,
            "preview":[dict(utc=iso(x["utc"]),target_hz=x["target_hz"]) for x in points[::30]],
            "source":"SGP4 range-rate samples from observer_sync, linear interpolation; not an RF measurement"}

class Tests(unittest.TestCase):
    def fixture(self):
        t=1800000000
        m={"id":"TEST-FM","norad":25544,"mode":"FM","rx_hz":437800000,
           "epoch_utc":iso(t-3600),"activity":{"heard_reports":1,"last_heard_utc":iso(t-10)}}
        p={"mode_id":"TEST-FM","mode":"FM","norad":25544,"rx_hz":437800000,"reference_rx_hz":437800000,
           "aos_utc":iso(t+60),"los_utc":iso(t+90),"max_el_deg":20,
           "points":[{"utc":t+60+i,"range_rate_m_s":-6000+i*400,"el_deg":20} for i in (0,15,30)]}
        d={"schema":"zlink.observer.fm-aprs.v1","generated_utc":iso(t),
           "valid_until_utc":iso(t+3600),"min_el":10,"modes":[m],"passes":[p]}
        return t,d,p
    def test_plan(self):
        t,d,p=self.fixture()
        rows=plan_pass(d,p,t)
        self.assertEqual(len(rows),31)
        self.assertEqual(rows[0]["target_hz"],437808800)
        self.assertEqual(rows[15]["target_hz"],437800000)
        self.assertEqual(rows[-1]["target_hz"],437791200)
        self.assertEqual(len(plan_pass(d,p,t+75)),16)
        self.assertEqual(inspect(d,t,1)["samples"],31)
    def test_reject(self):
        t,d,p=self.fixture()
        with self.assertRaises(ValueError): plan_pass(d,p,t+3600)
        p["points"][1]["utc"]+=1
        with self.assertRaises(ValueError): plan_pass(d,p,t)
    def test_manifest(self):
        t,d,p=self.fixture()
        raw=json.dumps(d).encode()
        m={"schema":"zlink.observer.manifest.v1","generated_utc":d["generated_utc"],
           "valid_until_utc":d["valid_until_utc"],"files":{"observer.json":{
               "bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}}
        for corrupt in (False,True):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                z.writestr("manifest.json",json.dumps(m))
                z.writestr("observer.json",raw+(b"x" if corrupt else b""))
            buf.seek(0)
            if corrupt:
                with self.assertRaises(ValueError): load_package(buf,t)
            else:
                self.assertEqual(load_package(buf,t),d)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("package",nargs="?",type=pathlib.Path)
    p.add_argument("--index",type=int)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    elif a.package:
        try:
            now=dt.datetime.now(UTC).timestamp()
            print(json.dumps(inspect(load_package(a.package,now),now,a.index),indent=2))
        except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile) as exc:
            print(json.dumps({"radio_io":False,"error":str(exc)}))
            raise SystemExit(1)
    else:
        p.error("Provide observer ZIP or --test")
