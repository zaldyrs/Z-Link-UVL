"""Publish mode-specific recent activity and a curated FM/APRS frequency shortlist.
Satellite status data: AMSAT, https://status.amsat.org (CC BY 4.0).
Only aggregate report counts/times are retained; no observer identifiers.
"""
import datetime as dt, hashlib, json, pathlib, re, urllib.request, unittest
UTC=dt.timezone.utc
ROOT="https://status.amsat.org/api/v1/"
FM="https://www.amsat.org/live-fm-satellites/"
DIGI="https://www.amsat.org/live-digipeater-satellites/"
# Names are normalized without punctuation, never matched just by spacecraft for multimode spacecraft.
# RX/TX are ground-station frequencies in Hz. Tone is uplink CTCSS in Hz.
MODES=[
 ("ISS-FM",["ISS[FM]"],"FM",437800000,145990000,67.0,FM,"Check ARISS mode before use"),
 ("ISS-APRS",["ISS[VHF Digi]","ISS[APRS]","ISS[VHF APRS]"],"APRS",145825000,145825000,None,DIGI,"1k2 AFSK; ARISS"),
 ("IO-86-FM",["IO-86[FM]"],"FM",435880000,145880000,88.5,FM,"Scheduled operation"),
 ("IO-86-APRS",["IO-86[APRS]","IO-86[VHF Digi]"],"APRS",145825000,145825000,None,DIGI,"1k2 AFSK; YB0X"),
 ("SO-50",["SO-50","SO-50[FM]"],"FM",436795000,145850000,67.0,FM,"Timer arming may be required; 74.4 Hz"),
 ("AO-91",["AO-91","AO-91[FM]"],"FM",145960000,435250000,None,FM,"Do not access in eclipse"),
 ("AO-123",["AO-123[FM]"],"FM",435400000,145850000,67.0,FM,"Check current status"),
 ("CAS-3H",["CAS-3H[FM]","CAS-3H"],"FM",437200000,144350000,None,FM,"Telemetry may replace FM"),
 ("PO-101",["PO-101[FM]"],"FM",145900000,437500000,141.3,FM,"Scheduled / intermittent"),
 ("SO-131",["SO-131[FM]"],"FM",436888000,145925000,None,FM,"Telemetry interrupts voice"),
 ("SONATE-2",["SONATE-2[APRS]","SONATE-2[VHF Digi]","SONATE-2"],"APRS",145825000,145825000,None,DIGI,"1k2 AFSK; DP0SNX"),
 ("NO-44",["NO-44","NO-44[APRS]"],"APRS",145825000,145825000,None,DIGI,"1k2 AFSK; W3ADO-1 or PCSAT-1"),
]
# Explicitly no unsupported 9k6 digipeaters, linear transponders, SSTV or beacon-only.
def norm(s): return re.sub(r"[^A-Z0-9]","",s.upper())
def when(s):
    t=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.tzinfo is None: raise ValueError("Missing UTC offset")
    return t.astimezone(UTC)
def get(path):
    req=urllib.request.Request(ROOT+path,headers={"User-Agent":"Z-Link-UVL/0.1.1 (+https://github.com/zaldyrs/Z-Link-UVL)","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as res: raw=res.read(3000001)
    if len(raw)>3000000: raise ValueError("Oversize AMSAT response")
    data=json.loads(raw)["data"]
    if not isinstance(data,list): raise ValueError("Bad AMSAT response")
    return data
def select(catalog,summary,orbits,now):
    by_name={}
    for row in catalog: by_name.setdefault(norm(row["name"]),[]).append(row)
    by_report={}
    for row in summary:
        t=when(row.get("latest_observation_time") or row["latest_reported_time"])
        if now-dt.timedelta(days=7)<=t<=now:
            by_report.setdefault(norm(row["name"]),[]).append((row["report"],int(row["report_count"]),t))
    out=[]; rejected=[]
    for label,aliases,mode,rx,tx,tone,source,note in MODES:
        matched=[r for a in aliases for r in by_name.get(norm(a),[])]
        unique={r["name"]:r for r in matched}
        if len(unique)!=1:
            rejected.append({"id":label,"reason":"no unique AMSAT mode match"}); continue
        row=next(iter(unique.values()))
        norad=row.get("norad_cat_id")
        if not isinstance(norad,int) or norad not in orbits:
            rejected.append({"id":label,"reason":"no matched fresh TLE"}); continue
        reports=by_report.get(norm(row["name"]),[])
        heard=[(n,t) for status,n,t in reports if status=="Heard" and n>0]
        if not heard:
            rejected.append({"id":label,"reason":"no Heard report in last 7 days"}); continue
        latest=max(t for n,t in heard)
        negative=[t for status,n,t in reports if status in ("Not Heard","Telemetry Only") and n>0]
        if negative and max(negative)>=latest:
            rejected.append({"id":label,"reason":"newer conflicting or telemetry-only report"}); continue
        sat=orbits[norad]
        out.append({"id":label,"norad":norad,"mode":mode,"name":sat["name"],"tle":sat["tle"],"epoch_utc":sat["epoch_utc"],"rx_hz":rx,"tx_hz":tx,"tx_ctcss_hz":tone,"baud":1200 if mode=="APRS" else None,"frequency_source":source,"notes":note,"activity":{"amsat_name":row["name"],"heard_reports":sum(n for n,t in heard),"last_heard_utc":latest.isoformat(),"window_days":7,"not_guaranteed_now":True}})
    return out,rejected

def build(out=pathlib.Path("sat/data")):
    now=dt.datetime.now(UTC)
    manifest=json.loads((out/"manifest.json").read_text())
    catalog_raw=(out/"catalog.json").read_bytes()
    if hashlib.sha256(catalog_raw).hexdigest()!=manifest["files"]["catalog.json"]["sha256"]: raise ValueError("Catalog mismatch")
    catalog=json.loads(catalog_raw)
    orbits={r["norad"]:r for r in catalog["satellites"] if -6<=(now-when(r["epoch_utc"])).total_seconds()/3600<=72}
    modes,rejected=select(get("catalog.php"),get("summary.php?hours=168"),orbits,now)
    payload={"schema":"zlink.fm-aprs.v1","generated_utc":now.isoformat(),"attribution":"Satellite status data: AMSAT, https://status.amsat.org (CC BY 4.0)","status_window_days":7,"factory_tyt_upload_supported":False,"modes":modes,"excluded":rejected}
    raw=(json.dumps(payload,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    (out/"fm-aprs.json").write_bytes(raw)
    manifest["files"]["fm-aprs.json"]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    manifest["fm_aprs"]={"mode_count":len(modes),"satellite_count":len({m["norad"] for m in modes}),"generated_utc":now.isoformat(),"window_days":7}
    (out/"manifest.json").write_text(json.dumps(manifest,separators=(",",":"))+"\n")
    print(json.dumps({"selected":[{k:m[k] for k in ("id","norad","rx_hz","tx_hz","activity")} for m in modes],"excluded":rejected},indent=2))

class Test(unittest.TestCase):
    def test_select(self):
        now=dt.datetime(2026,12,5,tzinfo=UTC)
        cat=[{"name":"ISS_[FM]","norad_cat_id":25544},{"name":"ISS_[VHF_Digi]","norad_cat_id":25544}]
        orbits={25544:{"name":"ISS","tle":["1","2"],"epoch_utc":now.isoformat()}}
        reports=[{"name":"ISS_[FM]","report":"Heard","report_count":2,"latest_observation_time":now.isoformat()}]
        modes,_=select(cat,reports,orbits,now)
        self.assertEqual([m["id"] for m in modes],["ISS-FM"])
        reports.append({"name":"ISS_[FM]","report":"Telemetry Only","report_count":1,"latest_observation_time":now.isoformat()})
        self.assertEqual(select(cat,reports,orbits,now)[0],[])
if __name__=="__main__":
    import sys
    if "--test" in sys.argv: unittest.main(argv=["test"])
    else: build()
