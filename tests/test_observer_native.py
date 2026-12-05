"""Synthetic observer-package integration test, no network or radio access."""
import ctypes as c, datetime as dt, hashlib, json, pathlib, subprocess, tempfile, unittest, zipfile
from test_zsat_services import DB, Service, ROOT
from observer_sync import prepare, profile, UTC
class Tests(unittest.TestCase):
    def test_observer_zip_native(self):
        now=dt.datetime(2026,12,5,tzinfo=UTC)
        def seal(s):
            s=s[:68].ljust(68)
            return s+str(sum(int(x) if x.isdigit() else int(x=="-") for x in s)%10)
        l1=seal("1 25544U 98067A   26338.50000000  .00010000  00000-0  18000-3 0  999")
        l2=seal("2 25544  51.6400  10.0000 0005000  20.0000  30.0000 15.5000000012345")
        common={"norad":25544,"name":"synthetic","tle":[l1,l2],"epoch_utc":"2026-12-04T12:00:00+00:00","activity":{"heard_reports":1,"last_heard_utc":now.isoformat()}}
        modes=[dict(common,id="TEST-FM",mode="FM",rx_hz=437800000,tx_hz=145990000,tx_ctcss_hz=67),
               dict(common,id="TEST-APRS",mode="APRS",baud=1200,rx_hz=145825000,tx_hz=145825000,tx_ctcss_hz=None)]
        data={"modes":modes,"generated_utc":now.isoformat(),"attribution":"synthetic test","excluded":[]}
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp);obj,path=prepare(data,profile("OI33",None,None,250),now,24,5,d)
            with zipfile.ZipFile(path) as z:
                manifest=json.loads(z.read("manifest.json"))
                for name,meta in manifest["files"].items():
                    raw=z.read(name);self.assertEqual(len(raw),meta["bytes"]);self.assertEqual(hashlib.sha256(raw).hexdigest(),meta["sha256"])
                t=z.read("tracking.zsat");s=z.read("services.zsrv")
            lib=d/"native.so"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",*(str(ROOT/"native"/x) for x in ("zsat_reader.c","zsat_navigation.c","zsat_service.c")),"-o",str(lib)],check=True)
            l=c.CDLL(str(lib))
            l.zsat_service_open.argtypes=[c.POINTER(DB),c.c_void_p,c.c_size_t,c.c_void_p,c.c_size_t,c.c_uint64]
            l.zsat_service_get.argtypes=[c.POINTER(DB),c.c_uint32,c.c_uint64,c.POINTER(Service)]
            db=DB();tb=c.create_string_buffer(t);sb=c.create_string_buffer(s);epoch=int(now.timestamp())
            self.assertEqual(l.zsat_service_open(c.byref(db),tb,len(t),sb,len(s),epoch),1)
            self.assertEqual(db.nav.count,len(obj["passes"]))
            seen=set()
            for i,p in enumerate(obj["passes"]):
                v=Service();self.assertEqual(l.zsat_service_get(c.byref(db),i,epoch,c.byref(v)),1)
                self.assertEqual((v.norad,v.rx,v.tx,v.mode,v.id.decode()),(p["norad"],p["rx_hz"],p["tx_hz"],1 if p["mode"]=="FM" else 2,p["mode_id"]))
                seen.add(v.mode)
            self.assertEqual(seen,{1,2})
            self.assertEqual(l.zsat_service_get(c.byref(db),0,db.nav.valid_until,c.byref(Service())),0)
if __name__=="__main__":unittest.main()
