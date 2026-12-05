"""Public satellite catalog builder. No radio IO."""
import argparse, datetime as dt, hashlib, json, pathlib, tempfile, urllib.request, unittest
from urllib.parse import urlparse
UTC=dt.timezone.utc
PRIMARY="https://celestrak.org/NORAD/elements/gp.php?GROUP=amateur&FORMAT=TLE"
MIRROR="https://raw.githubusercontent.com/satvisorcom/satvisor-data/master/celestrak/tle/amateur.tle"
RADIO="https://db.satnogs.org/api/transmitters/?format=json"
MAX_AGE_H=72

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Z-Link-UVL/0.0.9","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=60) as response:
        data=response.read(30_000_001)
    if len(data)>30_000_000: raise ValueError("response too large")
    return data

def checksum(line):
    return len(line)==69 and line[-1].isdigit() and sum(int(c) if c.isdigit() else 1 if c=="-" else 0 for c in line[:68])%10==int(line[-1])

def parse_tle(text,now):
    lines=[x.rstrip("\r") for x in text.splitlines() if x.strip()]
    found={}
    for i,l1 in enumerate(lines[:-1]):
        l2=lines[i+1]
        if not l1.startswith("1 ") or not l2.startswith("2 "): continue
        if not checksum(l1) or not checksum(l2) or l1[2:7]!=l2[2:7]: continue
        try:
            norad=int(l1[2:7]); yy=int(l1[18:20]); day=float(l1[20:32])
            year=1900+yy if yy>=57 else 2000+yy
            limit=(dt.date(year+1,1,1)-dt.date(year,1,1)).days
            if not 1<=day<limit+1: continue
            epoch=dt.datetime(year,1,1,tzinfo=UTC)+dt.timedelta(days=day-1)
            age=(now-epoch).total_seconds()/3600
            if not -6<=age<=MAX_AGE_H: continue
            inc=float(l2[8:16]); raan=float(l2[17:25]); ecc=float("0."+l2[26:33])
            arg=float(l2[34:42]); anomaly=float(l2[43:51]); motion=float(l2[52:63])
            if not (0<=inc<=180 and 0<=raan<360 and 0<=ecc<1 and 0<=arg<360 and 0<=anomaly<360 and motion>0): continue
            name=lines[i-1].strip().removeprefix("0 ") if i and not lines[i-1].startswith(("1 ","2 ")) else str(norad)
            row={"norad":norad,"name":name,"epoch_utc":epoch.isoformat(),"tle":[l1,l2],"orbit":{"inclination_deg":inc,"raan_deg":raan,"eccentricity":ecc,"arg_perigee_deg":arg,"mean_anomaly_deg":anomaly,"mean_motion_rev_day":motion}}
            if norad not in found or row["epoch_utc"]>found[norad]["epoch_utc"]: found[norad]=row
        except (ValueError,OverflowError): continue
    return sorted(found.values(),key=lambda r:r["norad"])

def radio_metadata():
    rows=[]; url=RADIO
    for _ in range(100):
        if not url: return rows
        p=urlparse(url)
        if p.scheme!="https" or p.hostname!="db.satnogs.org": raise ValueError("Unexpected pagination URL")
        obj=json.loads(fetch(url))
        if isinstance(obj,list): return rows+obj
        rows.extend(obj["results"]); url=obj.get("next")
    raise ValueError("Too many metadata pages")

def merge_radio(catalog,metadata):
    by_id={r["norad"]:r for r in catalog}
    for r in catalog: r["radio_candidates"]=[]
    for tx in metadata:
        try: row=by_id.get(int(tx.get("norad_cat_id")))
        except (TypeError,ValueError): continue
        if row is None or tx.get("alive") is not True: continue
        if str(tx.get("status","")).lower() in ("inactive","invalid"): continue
        low=tx.get("downlink_low"); high=tx.get("downlink_high")
        if not isinstance(low,int) or not 100_000<=low<=10_000_000_000: continue
        if high is not None and (not isinstance(high,int) or high<low): continue
        row["radio_candidates"].append({"uuid":tx.get("uuid"),"description":tx.get("description"),"mode":tx.get("mode"),"downlink_low_hz":low,"downlink_high_hz":high,"uplink_low_hz":tx.get("uplink_low"),"uplink_high_hz":tx.get("uplink_high"),"status":tx.get("status"),"source":"SatNOGS DB","verified_on_air":False})

def jsonbytes(obj):
    return (json.dumps(obj,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode()

def build(out):
    now=dt.datetime.now(UTC); catalog=[]
    for source in (PRIMARY,MIRROR):
        try:
            catalog=parse_tle(fetch(source).decode("ascii"),now)
            if not catalog: raise ValueError("no fresh valid records")
            break
        except Exception as ex: print(source, str(ex)); catalog=[]
    if not catalog: raise RuntimeError("No fresh TLEs; retaining previous published snapshot")
    metadata=radio_metadata()
    merge_radio(catalog,metadata)
    files={"catalog.json":jsonbytes({"schema":"zlink.satellite.catalog.v1","generated_utc":now.isoformat(),"tle_source":source,"metadata_source":RADIO,"max_tle_age_hours":MAX_AGE_H,"factory_tyt_upload_supported":False,"satellites":catalog}),
           "satellites.tle":("\n".join(r["name"]+"\n"+"\n".join(r["tle"]) for r in catalog)+"\n").encode()}
    manifest={"schema":"zlink.satellite.manifest.v1","generated_utc":now.isoformat(),"count":len(catalog),"radio_candidates":sum(len(r["radio_candidates"]) for r in catalog),"max_tle_age_hours":MAX_AGE_H,"files":{n:{"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()} for n,b in files.items()}}
    files["manifest.json"]=jsonbytes(manifest)
    out.mkdir(parents=True,exist_ok=True)
    for n,b in files.items():
        with tempfile.NamedTemporaryFile(dir=out,delete=False) as f: f.write(b); p=pathlib.Path(f.name)
        p.replace(out/n)
    print(json.dumps(manifest,indent=2))

class Tests(unittest.TestCase):
    def test_checksum_and_age(self):
        def seal(s):
            s=s[:68].ljust(68); return s+str(sum(int(c) if c.isdigit() else int(c=="-") for c in s)%10)
        l1=seal("1 25544U 98067A   26338.50000000  .00010000  00000-0  18000-3 0  999")
        l2=seal("2 25544  51.6400  10.0000 0005000  20.0000  30.0000 15.5000000012345")
        now=dt.datetime(2026,12,5,tzinfo=UTC)
        rows=parse_tle("ISS\n"+l1+"\n"+l2,now)
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]["norad"],25544)
        self.assertEqual(parse_tle("ISS\n"+l1[:-1]+str((int(l1[-1])+1)%10)+"\n"+l2,now),[])
        self.assertEqual(parse_tle("ISS\n"+l1+"\n"+l2,now+dt.timedelta(days=4)),[])
        merge_radio(rows,[{"norad_cat_id":25544,"alive":True,"downlink_low":145800000,"mode":"FM"}])
        self.assertEqual(len(rows[0]["radio_candidates"]),1)
        self.assertFalse(rows[0]["radio_candidates"][0]["verified_on_air"])

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--test",action="store_true"); p.add_argument("--out",type=pathlib.Path,default=pathlib.Path("sat/data")); a=p.parse_args()
    if a.test: unittest.main(argv=["test"])
    else: build(a.out)
