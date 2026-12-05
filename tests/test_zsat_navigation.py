import ctypes as c, pathlib, struct, subprocess, tempfile, unittest, zlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Nav(c.Structure):
    _fields_=[("data",c.c_void_p),("size",c.c_size_t),("valid_until",c.c_uint64),("count",c.c_uint32)]
class Pass(c.Structure):
    _fields_=[("norad",c.c_uint32),("reference_rx_hz",c.c_uint32),("start",c.c_uint64),("end",c.c_uint64),("max_el",c.c_uint16),("flags",c.c_uint16)]
class Pos(c.Structure):
    _fields_=[("az",c.c_uint16),("el",c.c_int16),("rate",c.c_int32),("dop",c.c_int32),("rx",c.c_uint32)]
def fixture():
    rx=145825000
    def point(t,az,el,rate):
        return struct.pack("<IHhii",t,az,el,rate,round(-rx*rate/299792458))
    body=struct.pack("<IIQQHHI",25544,rx,1010,1030,3000,0,3)+point(0,35900,1000,-2000)+point(10,100,3000,0)+point(20,300,1000,2000)
    return struct.pack("<4sHHQQQiiiHHII",b"ZSAT",1,56,1000,1100,1050,-6500000,106800000,250,500,10,1,zlib.crc32(body))+body
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        lib=pathlib.Path(cls.tmp.name)/"nav.so"
        subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-O2","-shared","-fPIC",str(ROOT/"native/zsat_reader.c"),str(ROOT/"native/zsat_navigation.c"),"-o",str(lib)],check=True)
        cls.l=c.CDLL(str(lib))
        cls.l.zsat_nav_open.argtypes=[c.POINTER(Nav),c.c_void_p,c.c_size_t,c.c_uint64]
        cls.l.zsat_nav_pass.argtypes=[c.POINTER(Nav),c.c_uint32,c.c_uint64,c.POINTER(Pass)]
        cls.l.zsat_nav_position.argtypes=[c.POINTER(Nav),c.c_uint32,c.c_uint64,c.POINTER(Pos)]
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.raw=fixture();self.buf=c.create_string_buffer(self.raw);self.n=Nav()
        self.assertEqual(self.l.zsat_nav_open(c.byref(self.n),self.buf,len(self.raw),1000),1)
    def test_interpolation(self):
        p=Pos()
        self.assertEqual(self.l.zsat_nav_position(c.byref(self.n),0,1015,c.byref(p)),1)
        self.assertEqual((p.az,p.el,p.rate),(0,2000,-1000))
        self.assertGreater(p.rx,145825000)
        self.assertEqual(self.l.zsat_nav_position(c.byref(self.n),0,1025,c.byref(p)),1)
        self.assertLess(p.rx,145825000)
        self.assertEqual(self.l.zsat_nav_position(c.byref(self.n),0,1030,c.byref(p)),1)
        self.assertEqual(p.az,300)
    def test_bounds(self):
        p=Pos();r=Pass()
        self.assertEqual(self.l.zsat_nav_pass(c.byref(self.n),0,1000,c.byref(r)),1)
        self.assertEqual((r.norad,r.start,r.end),(25544,1010,1030))
        for i,t in [(1,1020),(0,1000),(0,1040),(0,1050),(0,999)]:
            self.assertEqual(self.l.zsat_nav_position(c.byref(self.n),i,t,c.byref(p)),0)
        self.assertEqual(self.l.zsat_nav_pass(c.byref(self.n),0,1050,c.byref(r)),0)
    def test_invalid(self):
        for raw in (self.raw[:-1],self.raw[:-1]+bytes([self.raw[-1]^1])):
            buf=c.create_string_buffer(raw)
            self.assertEqual(self.l.zsat_nav_open(c.byref(self.n),buf,len(raw),1000),0)
            self.assertFalse(self.n.data)
if __name__=="__main__":unittest.main()
