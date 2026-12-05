import ctypes as c, pathlib, struct, subprocess, sys, tempfile, unittest, zlib
from test_zsat_navigation import fixture, Nav
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from zsat_services import encode_services
class DB(c.Structure):
    _fields_=[("nav",Nav),("services",c.c_void_p),("size",c.c_size_t)]
class Service(c.Structure):
    _fields_=[("norad",c.c_uint32),("rx",c.c_uint32),("tx",c.c_uint32),("tone",c.c_uint16),("mode",c.c_uint8),("id",c.c_char*16)]
def entry():
    return {"norad":25544,"rx_hz":145825000,"tx_hz":145825000,"mode":"APRS","mode_id":"ISS-APRS","tx_ctcss_hz":None,"points":[{"utc":1010},{"utc":1030}]}
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        lib=pathlib.Path(cls.tmp.name)/"services.so"
        subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-O2","-shared","-fPIC",*(str(ROOT/"native"/f) for f in ["zsat_reader.c","zsat_navigation.c","zsat_service.c"]),"-o",str(lib)],check=True)
        cls.l=c.CDLL(str(lib))
        cls.l.zsat_service_open.argtypes=[c.POINTER(DB),c.c_void_p,c.c_size_t,c.c_void_p,c.c_size_t,c.c_uint64]
        cls.l.zsat_service_get.argtypes=[c.POINTER(DB),c.c_uint32,c.c_uint64,c.POINTER(Service)]
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.raw=fixture();self.track=c.create_string_buffer(self.raw);self.side=encode_services(self.raw,[entry()]);self.db=DB()
    def open(self,side=None,t=1000):
        raw=self.side if side is None else side
        self.buf=c.create_string_buffer(bytes(raw))
        return self.l.zsat_service_open(c.byref(self.db),self.track,len(self.raw),self.buf,len(raw),t)
    def test_read(self):
        self.assertEqual(len(self.side),64)
        self.assertEqual(self.open(),1)
        s=Service()
        self.assertEqual(self.l.zsat_service_get(c.byref(self.db),0,1000,c.byref(s)),1)
        self.assertEqual((s.norad,s.rx,s.tx,s.tone,s.mode,s.id),(25544,145825000,145825000,0,2,b"ISS-APRS"))
        self.assertEqual(self.l.zsat_service_get(c.byref(self.db),0,1050,c.byref(s)),0)
    def test_reject(self):
        bad=bytearray(self.side);bad[-1]^=1
        self.assertEqual(self.open(bad),0)
        self.assertEqual(self.open(self.side[:-1]),0)
        self.assertEqual(self.open(t=1050),0)
        bad=bytearray(self.side);struct.pack_into("<I",bad,32,12345);struct.pack_into("<I",bad,20,zlib.crc32(bad[32:]))
        self.assertEqual(self.open(bad),0)
        p=entry();p["tx_hz"]=123
        with self.assertRaises(ValueError):encode_services(self.raw,[p])
        p=entry();p["mode_id"]="too-long-mode-identifier"
        with self.assertRaises(ValueError):encode_services(self.raw,[p])
if __name__=="__main__":unittest.main()
