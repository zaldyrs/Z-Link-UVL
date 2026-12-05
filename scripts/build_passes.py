"""SGP4 pass package for Z-Link, NOT a TYT factory upload format."""
import datetime as dt
import hashlib
import json
import math
import pathlib
import struct
import unittest
import zlib
from skyfield.api import EarthSatellite, load, wgs84
import numpy as np

UTC=dt.timezone.utc
# Generic public city reference, not the radio owner's position.
PROFILE={"id":"bogor-city","latitude_deg":-6.60,"longitude_deg":106.80,"altitude_m":250}
MIN_EL=5
STEP=15
HOURS=30
C=299792458
HEADER=struct.Struct("<4sHHQQQiiiHHII")
PASS=struct.Struct("<IIQQHHI")
POINT=struct.Struct("<IHhii")

def jsonbytes(o):
    return (json.dumps(o,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode()

def rx_candidates(sat):
    def band(lo,hi):
        return any(a<=lo<=hi<=b for a,b in ((136000000,174000000),(400000000,470000000)))
    rows=[]
    for r in sat.get("radio_candidates",[]):
        lo=r.get("downlink_low_hz"); hi=r.get("downlink_high_hz")
        if hi is None: hi=lo
        if isinstance(lo,int) and isinstance(hi,int) and band(lo,hi):
            rows.append(r)
    return rows

def sample_pass(sat,site,ts,start,end,peak,ref):
    # Integer UTC seconds. Include boundaries and predicted culmination.
    a=math.ceil(start.timestamp()); b=math.floor(end.timestamp())
    if b<=a: return []
    ticks=sorted(set([a,b]+list(range(a,b,STEP))+([round(peak.timestamp())] if peak and a<=round(peak.timestamp())<=b else [])))
    t=ts.from_datetimes([dt.datetime.fromtimestamp(x,UTC) for x in ticks])
    pos=(sat-site).at(t)
    alt,az,dist=pos.altaz()
    rates=np.sum(pos.position.km*pos.velocity.km_per_s,axis=0)/dist.km*1000
    result=[]
    for sec,el,azm,r,rate in zip(ticks,alt.degrees,az.degrees,dist.km,rates):
        if not all(math.isfinite(float(x)) for x in (el,azm,r,rate)): raise ValueError("nonfinite propagation")
        if not (0<r and abs(rate)<20000 and -90<=el<=90): raise ValueError("invalid propagation")
        result.append({"utc":sec,"az_deg":round(float(azm)%360,2)%360,"el_deg":round(float(el),2),"range_km":round(float(r),2),"range_rate_m_s":round(float(rate),3),"doppler_hz":round(-ref*float(rate)/C) if ref else None})
    return result

def predict(catalog,now,profile=PROFILE):
    ts=load.timescale(builtin=True)
    site=wgs84.latlon(profile["latitude_deg"],profile["longitude_deg"],elevation_m=profile["altitude_m"])
    end=now+dt.timedelta(hours=HOURS); t0,t1=ts.from_datetime(now),ts.from_datetime(end)
    result=[]; skipped=[]
    for row in catalog:
        candidates=rx_candidates(row)
        if not candidates: continue
        fixed=sorted({r["downlink_low_hz"] for r in candidates if r.get("downlink_high_hz") in (None,r["downlink_low_hz"])})
        ref=fixed[0] if fixed else 0 # deterministic reference only, never auto-tune
        try:
            sat=EarthSatellite(*row["tle"],row["name"],ts)
            times,events=sat.find_events(site,t0,t1,altitude_degrees=MIN_EL)
            initial=float((sat-site).at(t0).altaz()[0].degrees)
            start=now if initial>=MIN_EL else None; peak=None; clipped_start=start is not None
            intervals=[]
            for t,event in zip(times.utc_datetime(),events):
                if event==0:
                    if start is None: start=t; peak=None; clipped_start=False
                elif event==1:
                    if start is not None:
                        if peak is None or float((sat-site).at(ts.from_datetime(t)).altaz()[0].degrees)>float((sat-site).at(ts.from_datetime(peak)).altaz()[0].degrees): peak=t
                elif event==2 and start is not None:
                    intervals.append((start,t,peak,clipped_start,False)); start=None; peak=None
            if start is not None: intervals.append((start,end,peak,clipped_start,True))
            for a,b,p,cs,ce in intervals:
                if b<=a: continue
                points=sample_pass(sat,site,ts,a,b,p,ref)
                if len(points)<2: continue
                if max(x["el_deg"] for x in points)<MIN_EL-0.05: continue
                result.append({"norad":row["norad"],"name":row["name"],"aos_utc":a.isoformat(),"los_utc":b.isoformat(),"window_clipped_start":cs,"window_clipped_end":ce,"max_el_deg":max(x["el_deg"] for x in points),"reference_rx_hz":ref or None,"radio_candidates":candidates,"points":points})
        except (ValueError,OverflowError,ArithmeticError) as e:
            skipped.append({"norad":row["norad"],"reason":str(e)})
    return sorted(result,key=lambda p:(p["points"][0]["utc"],p["norad"])),skipped,end

def encode(passes,now,end,profile=PROFILE,valid_until=None):
    body=bytearray()
    for p in passes:
        pts=p["points"]; start=pts[0]["utc"]; finish=pts[-1]["utc"]
        flags=int(p["window_clipped_start"])|2*int(p["window_clipped_end"])
        body+=PASS.pack(p["norad"],p["reference_rx_hz"] or 0,start,finish,round(p["max_el_deg"]*100),flags,len(pts))
        for x in pts:
            body+=POINT.pack(x["utc"]-start,round(x["az_deg"]*100)%36000,round(x["el_deg"]*100),round(x["range_rate_m_s"]),x["doppler_hz"] or 0)
    return HEADER.pack(b"ZSAT",1,HEADER.size,int(now.timestamp()),int(end.timestamp()),int((valid_until or end).timestamp()),round(profile["latitude_deg"]*1e6),round(profile["longitude_deg"]*1e6),profile["altitude_m"],MIN_EL*100,STEP,len(passes),zlib.crc32(body)&0xffffffff)+body

def validate(blob):
    if len(blob)<HEADER.size: raise ValueError("short header")
    magic,version,hsize,generated,expires,valid_until,lat,lon,alt,minel,step,count,crc=HEADER.unpack_from(blob)
    if (magic,version,hsize)!=(b"ZSAT",1,HEADER.size) or not generated<valid_until<=expires or step==0: raise ValueError("invalid header")
    if abs(lat)>90000000 or abs(lon)>180000000: raise ValueError("invalid observer")
    if zlib.crc32(blob[hsize:])&0xffffffff!=crc: raise ValueError("CRC mismatch")
    cursor=hsize; total=0
    for _ in range(count):
        if cursor+PASS.size>len(blob): raise ValueError("truncated pass")
        norad,ref,start,end,peak,flags,n=PASS.unpack_from(blob,cursor); cursor+=PASS.size
        if not (norad>0 and generated<=start<end<=expires and 0<=peak<=9000 and flags<=3 and 2<=n<100000 and cursor+n*POINT.size<=len(blob)): raise ValueError("invalid pass")
        prev=-1
        for j in range(n):
            off,az,el,rate,dop=POINT.unpack_from(blob,cursor); cursor+=POINT.size
            if not (prev<off<=end-start and az<36000 and -9000<=el<=9000 and abs(rate)<20000): raise ValueError("invalid sample")
            if j==0 and off!=0: raise ValueError("missing first sample")
            if ref and abs(dop+ref*rate/C)>2: raise ValueError("Doppler mismatch")
            if not ref and dop!=0: raise ValueError("no reference frequency")
            prev=off
        if prev!=end-start: raise ValueError("missing last sample")
        total+=n
    if cursor!=len(blob): raise ValueError("trailing data")
    return total

def build(out=pathlib.Path("sat/data")):
    catalog=json.loads((out/"catalog.json").read_text())
    manifest=json.loads((out/"manifest.json").read_text())
    now=dt.datetime.now(UTC).replace(microsecond=0)
    # Reject stale input; the generated package expires with either the prediction window or input epochs.
    rows=[]
    for s in catalog["satellites"]:
        age=(now-dt.datetime.fromisoformat(s["epoch_utc"])).total_seconds()/3600
        if -6<=age<=72: rows.append(s)
    passes,skipped,end=predict(rows,now)
    if not passes: raise ValueError("No eligible predicted passes")
    earliest_expiry=min(dt.datetime.fromisoformat(s["epoch_utc"])+dt.timedelta(hours=72) for s in rows if s["norad"] in {p["norad"] for p in passes})
    usable_until=min(end,earliest_expiry)
    if usable_until<=now: raise ValueError("Stale prediction input")
    blob=encode(passes,now,end,valid_until=usable_until)
    samples=validate(blob)
    report={"schema":"zlink.satellite.passes.v1","profile":PROFILE,"generated_utc":now.isoformat(),"window_end_utc":end.isoformat(),"usable_until_utc":usable_until.isoformat(),"min_elevation_deg":MIN_EL,"sample_step_seconds":STEP,"factory_tyt_upload_supported":False,"reference_frequency_policy":"lowest fixed candidate downlink; not verified on air; no automatic tuning","passes":passes,"skipped":skipped}
    files={"passes-bogor.json":jsonbytes(report),"passes-bogor.zsat":blob}
    for n,b in files.items(): (out/n).write_bytes(b)
    manifest["prediction"]={"profile":PROFILE["id"],"pass_count":len(passes),"satellite_count":len({p["norad"] for p in passes}),"samples":samples,"skipped":len(skipped),"usable_until_utc":usable_until.isoformat(),"window_end_utc":end.isoformat(),"format":"ZSAT v1","factory_tyt_upload_supported":False}
    manifest["files"].update({n:{"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()} for n,b in files.items()})
    (out/"manifest.json").write_bytes(jsonbytes(manifest))
    print(json.dumps(manifest["prediction"],indent=2))

class Test(unittest.TestCase):
    def test_binary(self):
        now=dt.datetime(2026,12,5,tzinfo=UTC); sec=int(now.timestamp())
        ref=435000000
        pts=[{"utc":sec+i,"az_deg":45+i,"el_deg":10,"range_rate_m_s":-5000,"doppler_hz":round(ref*5000/C)} for i in (0,15)]
        p={"norad":25544,"reference_rx_hz":ref,"max_el_deg":10,"window_clipped_start":False,"window_clipped_end":False,"points":pts}
        blob=encode([p],now,now+dt.timedelta(hours=30))
        self.assertEqual(validate(blob),2)
        with self.assertRaises(ValueError): validate(blob[:-1])
        with self.assertRaises(ValueError): validate(blob[:-1]+bytes([blob[-1]^1]))
    def test_sgp4(self):
        now=dt.datetime(2026,12,5,tzinfo=UTC)
        l1="1 25544U 98067A   26338.50000000  .00010000  00000-0  18000-3 0  999"
        l2="2 25544  51.6400  10.0000 0005000  20.0000  30.0000 15.5000000012345"
        def seal(s):
            s=s[:68].ljust(68); return s+str(sum(int(c) if c.isdigit() else int(c=="-") for c in s)%10)
        row={"norad":25544,"name":"synthetic ISS-like orbit","tle":[seal(l1),seal(l2)],"radio_candidates":[{"downlink_low_hz":145800000,"downlink_high_hz":145800000}]}
        passes,skipped,end=predict([row],now)
        self.assertFalse(skipped); self.assertGreater(len(passes),0)
        self.assertGreater(validate(encode(passes,now,end)),0)

if __name__=="__main__":
    import sys
    if "--test" in sys.argv: unittest.main(argv=["test"])
    else: build()
