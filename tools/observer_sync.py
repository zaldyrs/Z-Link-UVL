"""Private observer-specific satellite preparation and BLE discovery.
Run from repo: python tools/observer_sync.py --grid OI33 --alt 250
No radio write operation exists in this version.
"""
import argparse, asyncio, datetime as dt, hashlib, json, math, pathlib, re, sys, tempfile, unittest, urllib.request, zipfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import build_passes as bp
from zsat_services import encode_services
from build_satellite_data import parse_tle
UTC=dt.timezone.utc
BASE="https://raw.githubusercontent.com/zaldyrs/Z-Link-UVL/main/sat/data/"

def grid_center(grid):
    g=grid.strip().upper()
    if not re.fullmatch(r"[A-R]{2}[0-9]{2}([A-X]{2}([0-9]{2})?)?",g): raise ValueError("Maidenhead grid must have 4, 6 or 8 characters")
    lon=-180+(ord(g[0])-65)*20+int(g[2])*2
    lat=-90+(ord(g[1])-65)*10+int(g[3])
    w,h=2.,1.
    if len(g)>=6:
        w/=24;h/=24;lon+=(ord(g[4])-65)*w;lat+=(ord(g[5])-65)*h
    if len(g)==8:
        w/=10;h/=10;lon+=int(g[6])*w;lat+=int(g[7])*h
    return lat+h/2,lon+w/2

def profile(grid,lat,lon,alt):
    if grid:
        if lat is not None or lon is not None: raise ValueError("Choose grid OR coordinates")
        lat,lon=grid_center(grid)
    if lat is None or lon is None or not all(math.isfinite(x) for x in (lat,lon,alt)) or not(-90<lat<90 and -180<=lon<=180 and -500<=alt<=10000): raise ValueError("Valid observer coordinates and altitude required")
    return {"id":"local-observer","grid":grid.upper() if grid else None,"latitude_deg":lat,"longitude_deg":lon,"altitude_m":round(alt)}

def fetch(name,limit):
    req=urllib.request.Request(BASE+name,headers={"User-Agent":"Z-Link-UVL/0.1.1","Cache-Control":"no-cache"})
    with urllib.request.urlopen(req,timeout=30) as res: raw=res.read(limit+1)
    if len(raw)>limit: raise ValueError("Oversize response")
    return raw

def stamp(s):
    t=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.tzinfo is None: raise ValueError("Missing UTC offset")
    return t.astimezone(UTC)

def verify_source(raw,manifest,now):
    meta=manifest["files"]["fm-aprs.json"]
    if len(raw)!=meta["bytes"] or hashlib.sha256(raw).hexdigest()!=meta["sha256"]: raise ValueError("Catalog integrity mismatch; retry after refresh")
    data=json.loads(raw)
    if data["schema"]!="zlink.fm-aprs.v1" or not dt.timedelta(0)<=now-stamp(data["generated_utc"])<=dt.timedelta(hours=12): raise ValueError("FM/APRS status catalog stale or unsupported")
    return data

def eligible(m,now):
    if m["mode"] not in ("FM","APRS") or (m["mode"]=="APRS" and m.get("baud")!=1200): return False
    if any(not isinstance(m[k],int) or not any(a<=m[k]<=b for a,b in ((136000000,174000000),(400000000,470000000))) for k in ("rx_hz","tx_hz")): return False
    if m["activity"]["heard_reports"]<1 or not dt.timedelta(0)<=now-stamp(m["activity"]["last_heard_utc"])<=dt.timedelta(days=7): return False
    return any(r["norad"]==m["norad"] for r in parse_tle("\n".join(m["tle"]),now))

def prepare(data,p,now,hours,minel,out):
    bp.HOURS=hours;bp.MIN_EL=minel
    passes=[];selected=[];rejected=[]
    end=now+dt.timedelta(hours=hours)
    for m in data["modes"]:
        if not eligible(m,now):
            rejected.append({"id":m["id"],"reason":"stale orbit/activity or unsupported mode/frequency"});continue
        row={"norad":m["norad"],"name":m["id"],"tle":m["tle"],"radio_candidates":[{"downlink_low_hz":m["rx_hz"],"downlink_high_hz":m["rx_hz"]}]}
        ps,skip,_=bp.predict([row],now,p)
        if not ps:
            rejected.append({"id":m["id"],"reason":"propagation error" if skip else "no pass above minimum elevation"});continue
        valid=min(end,stamp(m["epoch_utc"])+dt.timedelta(hours=72),stamp(m["activity"]["last_heard_utc"])+dt.timedelta(days=7),stamp(data["generated_utc"])+dt.timedelta(hours=30))
        if valid<=now: continue
        ps=[x for x in ps if stamp(x["los_utc"])<=valid]
        if not ps:
            rejected.append({"id":m["id"],"reason":"no pass before source expiry"});continue
        selected.append(m)
        for x in ps:
            x["mode_id"]=m["id"];x["mode"]=m["mode"];x["rx_hz"]=m["rx_hz"];x["tx_hz"]=m["tx_hz"];x["tx_ctcss_hz"]=m["tx_ctcss_hz"]
            for point in x["points"]:
                rate=point["range_rate_m_s"]
                point["rx_corrected_hz"]=m["rx_hz"]+round(-m["rx_hz"]*rate/bp.C)
                point["tx_corrected_hz"]=m["tx_hz"]+round(m["tx_hz"]*rate/bp.C)
        passes.extend(ps)
    if not passes: raise ValueError("No eligible pass. No upload package generated. Review location, activity and source freshness.")
    passes.sort(key=lambda x:(x["points"][0]["utc"],x["mode_id"]))
    valid=min([end,stamp(data["generated_utc"])+dt.timedelta(hours=30)]+[stamp(m["epoch_utc"])+dt.timedelta(hours=72) for m in selected]+[stamp(m["activity"]["last_heard_utc"])+dt.timedelta(days=7) for m in selected])
    passes=[x for x in passes if stamp(x["los_utc"])<=valid]
    if not passes: raise ValueError("No pass before common package expiry")
    selected=[m for m in selected if any(x["mode_id"]==m["id"] for x in passes)]
    blob=bp.encode(passes,now,end,p,valid_until=valid);bp.validate(blob)
    obj={"schema":"zlink.observer.fm-aprs.v1","observer":p,"generated_utc":now.isoformat(),"valid_until_utc":valid.isoformat(),"hours":hours,"min_el":minel,"attribution":data["attribution"],"factory_tyt_upload_supported":False,"modes":selected,"passes":passes,"excluded":data["excluded"]+rejected}
    files={"observer.json":bp.jsonbytes(obj),"tracking.zsat":blob,"services.zsrv":encode_services(blob,passes)}
    unique={m["norad"]:m for m in selected}
    files["selected.tle"]=("\n".join(m["name"]+"\n"+"\n".join(m["tle"]) for m in unique.values())+"\n").encode()
    files["manifest.json"]=bp.jsonbytes({"schema":"zlink.observer.manifest.v1","generated_utc":now.isoformat(),"valid_until_utc":valid.isoformat(),"factory_tyt_upload_supported":False,"files":{k:{"sha256":hashlib.sha256(v).hexdigest(),"bytes":len(v)} for k,v in files.items()}})
    out.mkdir(parents=True,exist_ok=True)
    # Timestamped package, never silently overwrite previous usable data.
    target=out/("observer-"+now.strftime("%Y%m%dT%H%M%SZ")+".zip")
    if target.exists(): raise ValueError("Package already exists")
    with tempfile.NamedTemporaryFile(dir=out,delete=False) as f: temp=pathlib.Path(f.name)
    try:
        with zipfile.ZipFile(temp,"w",zipfile.ZIP_DEFLATED) as z:
            for k,v in files.items(): z.writestr(k,v)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return obj,target

async def scan():
    from bleak import BleakScanner
    for d,a in (await BleakScanner.discover(timeout=15,return_adv=True)).values():
        print(d.name or a.local_name or "(unnamed)",d.address,a.rssi,"services:",",".join(a.service_uuids))
    print("Discovery only. No connections, writes, pairing commands or RF transmissions.")

async def inspect(address):
    from bleak import BleakClient
    async with BleakClient(address,timeout=20) as c:
        for service in c.services:
            print("SERVICE",service.uuid)
            for ch in service.characteristics: print("  ",ch.uuid,",".join(ch.properties))
    print("GATT enumeration only; no characteristic reads or writes initiated by this script.")

class Tests(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(grid_center("AA00"),(-89.5,-179.0))
        self.assertAlmostEqual(grid_center("JJ00AA")[0],1/48)
        self.assertAlmostEqual(grid_center("JJ00AA")[1],1/24)
        self.assertAlmostEqual(grid_center("JJ00AA00")[0],1/480)
        for g in ("ZZ00","OI3","OI33ZZ","OI33AA0"):
            with self.assertRaises(ValueError): grid_center(g)
    def test_doppler_sign(self):
        rx,tx,rate=435000000,145000000,-5000
        self.assertGreater(-rx*rate/bp.C,0);self.assertLess(tx*rate/bp.C,0)
    def test_package(self):
        now=dt.datetime(2026,12,5,tzinfo=UTC)
        def seal(s):
            s=s[:68].ljust(68);return s+str(sum(int(c) if c.isdigit() else int(c=="-") for c in s)%10)
        l1=seal("1 25544U 98067A   26338.50000000  .00010000  00000-0  18000-3 0  999")
        l2=seal("2 25544  51.6400  10.0000 0005000  20.0000  30.0000 15.5000000012345")
        m={"id":"TEST-FM","norad":25544,"name":"synthetic","mode":"FM","tle":[l1,l2],"epoch_utc":"2026-12-04T12:00:00+00:00","rx_hz":437800000,"tx_hz":145990000,"tx_ctcss_hz":67,"activity":{"heard_reports":1,"last_heard_utc":now.isoformat()}}
        data={"modes":[m],"generated_utc":now.isoformat(),"attribution":"synthetic test","excluded":[]}
        with tempfile.TemporaryDirectory() as d:
            obj,path=prepare(data,profile("OI33",None,None,250),now,24,5,pathlib.Path(d))
            self.assertGreater(len(obj["passes"]),0)
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip());self.assertGreater(bp.validate(z.read("tracking.zsat")),0)
                self.assertEqual(z.read("services.zsrv"),encode_services(z.read("tracking.zsat"),obj["passes"]))
                manifest=json.loads(z.read("manifest.json"))
                for name,meta in manifest["files"].items():self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),meta["sha256"])
    def test_integrity(self):
        now=dt.datetime.now(UTC);raw=bp.jsonbytes({"schema":"zlink.fm-aprs.v1","generated_utc":now.isoformat()})
        manifest={"files":{"fm-aprs.json":{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}}
        self.assertEqual(verify_source(raw,manifest,now)["schema"],"zlink.fm-aprs.v1")
        with self.assertRaises(ValueError):verify_source(raw+b"x",manifest,now)
        with self.assertRaises(ValueError):verify_source(raw,manifest,now+dt.timedelta(hours=13))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--grid");a.add_argument("--lat",type=float);a.add_argument("--lon",type=float);a.add_argument("--alt",type=float,default=0);a.add_argument("--hours",type=int,choices=(6,12,24),default=24);a.add_argument("--min-el",type=int,choices=(5,10,15,20,30),default=10);a.add_argument("--out",type=pathlib.Path,default=pathlib.Path("observer-cache"));a.add_argument("--test",action="store_true");a.add_argument("--ble-scan",action="store_true");a.add_argument("--ble-inspect");args=a.parse_args()
    if args.test:unittest.main(argv=["test"])
    elif args.ble_scan:asyncio.run(scan())
    elif args.ble_inspect:asyncio.run(inspect(args.ble_inspect))
    else:
        if not args.grid and args.lat is None and args.lon is None:args.grid=input("Maidenhead grid (4/6/8 characters): ").strip()
        p=profile(args.grid,args.lat,args.lon,args.alt)
        print("Observer (local only):",p)
        manifest=json.loads(fetch("manifest.json",100000));raw=fetch("fm-aprs.json",2000000)
        now=dt.datetime.now(UTC).replace(microsecond=0)
        data=verify_source(raw,manifest,now)
        obj,path=prepare(data,p,now,args.hours,args.min_el,args.out)
        for m in obj["modes"]:
            ps=[x for x in obj["passes"] if x["mode_id"]==m["id"]]
            print(m["id"],m["mode"],"RX",m["rx_hz"]/1e6,"TX",m["tx_hz"]/1e6,"MHz",len(ps),"passes; next",ps[0]["aos_utc"],"max EL",ps[0]["max_el_deg"])
        print("Prepared",path,"valid until",obj["valid_until_utc"],"UTC")
        print("Satellite status data: AMSAT, https://status.amsat.org. Factory TYT upload disabled.")
