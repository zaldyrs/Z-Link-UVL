"""Conservative plaintext-vector heuristic. Does not decrypt, write or flash.
A negative result cannot identify a processor or prove encryption.
"""
import argparse, json, pathlib, struct, unittest, hashlib
LABELS=(b"AT32F403",b"AT32F435",b"AT32F437",b"STM32",b"BK4819",b"SI4732",b"RDA1846")
def scan(data):
    hits=[]
    def thumb(v):return 0x08000001<=v<0x08400000 and bool(v&1)
    for i in range(0,len(data)-63,4):
        sp,reset=struct.unpack_from("<II",data,i)
        if not (0x20000000<sp<=0x20100000 and sp%8==0 and thumb(reset)):continue
        rest=struct.unpack_from("<14I",data,i+8)
        if sum(v==0 or thumb(v) for v in rest)>=12 and sum(bool(thumb(v)) for v in rest)>=4:hits.append(i)
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
            "plaintext_vector_candidates":hits,"public_chip_markers":[v.decode() for v in LABELS if v in data],
            "scope":"aligned Cortex-M heuristic, conventional SRAM/flash windows only",
            "exact_mcu_verified":False,"flash_map_verified":False,"flash_allowed":False}
class Tests(unittest.TestCase):
    def test_vector(self):
        v=[0x20004000,0x08002101]+[0x08002201]*4+[0]*10
        b=b"\xff"*32+struct.pack("<16I",*v)
        self.assertEqual(scan(b)["plaintext_vector_candidates"],[32])
        self.assertFalse(scan(b)["flash_allowed"])
    def test_rejection(self):
        self.assertEqual(scan(bytes(128))["plaintext_vector_candidates"],[])
        v=[0x20004000,0x08002100]+[0x08002201]*14
        self.assertEqual(scan(struct.pack("<16I",*v))["plaintext_vector_candidates"],[])
        self.assertEqual(scan(b"AT32F435")["public_chip_markers"],["AT32F435"])
        self.assertFalse(scan(b"AT32F435")["exact_mcu_verified"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("files",nargs="*",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    else:
        if not a.files:p.error("Provide factory .Fir file(s)")
        for f in a.files:
            if f.stat().st_size>16*1024*1024:p.error("File exceeds 16 MiB analysis limit")
            print(json.dumps({"file":f.name,**scan(f.read_bytes())},indent=2))
