"""Offline verification of the supplied 2026-07-23 TYT package.
Matching hashes identify the previously examined files, NOT vendor authenticity,
board compatibility, downgrade support, or flash authorization.
"""
import argparse, hashlib, json, pathlib, re, struct, unittest

FILES = {
 "firmware": ("UVL-15W(R) 3.7.23 2026-07-23 19.06.47.Fir",814048,"3b4bc8f8feff871e0ea082a31f99488f411eaefd879903f13bbb7c30d385f6b4"),
 "cps": ("UVL-15W_Program_Software.exe",None,"6677766dee106cf143861b888a2c5322d5279af216a32817c8a699f356f59590"),
 "combined": ("Language 1.01.05 And Image 1.01.00.DAT",16084992,"56213735761983aefd5ea6e9e449c1cbb0d998ebe851857102a02275fdf80934"),
 "image": ("Image 1.01.00.DAT",7139209,"0164e952aca45c345f152936fd57b54744be5aff78f6ef0b9ec5f63c2abbb5d2"),
 "language": ("Language 1.01.05.DAT",237853,"bcf6c1f19233518d7bb7fde970a1062843f3868b5876d3ea6c3e6ed5e291e1e6"),
}
def resource(raw):
    out=bytearray(); start=None
    for line in raw.splitlines():
        if not re.fullmatch(b"[0-9A-Fa-f]{76}",line):raise ValueError("Invalid resource record")
        addr=int(line[:8],16); n=int(line[8:12],16)
        if start is None:start=addr
        if n!=32 or addr!=start+len(out):raise ValueError("Resource length or address discontinuity")
        out.extend(bytes.fromhex(line[12:].decode("ascii")))
    if start is None:raise ValueError("Empty resource")
    return start,bytes(out)
def contains(combined,part):
    offset=part[0]-combined[0]
    return offset>=0 and offset+len(part[1])<=len(combined[1]) and combined[1][offset:offset+len(part[1])]==part[1]
def verify(root):
    result={}; matched={}
    for kind,(name,size,sha) in FILES.items():
        paths=[p for p in root.rglob(name) if p.is_file()]
        if len(paths)!=1:
            result[kind]={"match":False,"reason":"missing or duplicate"};continue
        p=paths[0]
        if p.stat().st_size>64*1024*1024:
            result[kind]={"match":False,"reason":"oversize"};continue
        b=p.read_bytes(); match=(size is None or len(b)==size) and hashlib.sha256(b).hexdigest()==sha
        result[kind]={"match":match,"bytes":len(b)}
        if match:matched[kind]=b
    crosscheck=False; header=False
    if "firmware" in matched:
        b=matched["firmware"]
        header=b[24:32]==b"3.07.23 " and len(b)-struct.unpack_from("<I",b,20)[0]==2064
    if all(k in matched for k in ("combined","image","language")):
        c,i,l=(resource(matched[k]) for k in ("combined","image","language"))
        crosscheck=(c[0]==0x170000 and len(c[1])==6684672 and i[0]==0x170000 and l[0]==0x740000 and contains(c,i) and contains(c,l))
    return {"reference_version":"3.07.23","files":result,"firmware_header_matches":header,
            "resources_crosscheck":crosscheck,"reference_set_complete":len(matched)==len(FILES) and header and crosscheck,
            "target_installed_version":"3.09.21","downgrade_compatibility_verified":False,
            "exact_mcu_verified":False,"flash_allowed":False}
class Tests(unittest.TestCase):
    def test_resources(self):
        a=b"001700000020"+b"AB"*32
        b=b"001700200020"+b"CD"*32
        full=resource(a+b"\n"+b+b"\n")
        self.assertEqual(full,(0x170000,b"\xab"*32+b"\xcd"*32))
        self.assertTrue(contains(full,resource(b)))
        self.assertFalse(contains(full,(0x170020,b"\xef"*32)))
        for bad in (b"",a[:-1],a+b"\n"+a,a.replace(b"0020",b"0010",1)):
            with self.assertRaises(ValueError):resource(bad)
    def test_missing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r=verify(pathlib.Path(d))
            self.assertFalse(r["reference_set_complete"])
            self.assertFalse(r["flash_allowed"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("directory",nargs="?",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    elif a.directory and a.directory.is_dir():print(json.dumps(verify(a.directory),indent=2))
    else:p.error("Specify an extracted July package directory or --test")
