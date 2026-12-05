"""Read-only codeplug comparison. Never imports serial or produces radio images.
The July TempFile.Dat is a packaged sample, not a confirmed factory reset image.
"""
import argparse, hashlib, json, pathlib, re, unittest
from july_baseline import resource

RAW=102400
TEMPLATE_SHA="d8e3c5f6b39a43874c90eb84aeadff726789d15a3918c394f5e51773ad41fe3c"
FOOTER=b"\x00\xffchirp\xeeimg\x00\x01"
REGIONS=((0,48000,"memory_records"),(48000,48192,"vfo_call_records"),(48192,0xd000,"unclassified_a"),(0xd000,0xd080,"valid_bitmap"),(0xd080,0xd400,"scan_flags_and_gap"),(0xd400,0xd500,"settings"),(0xd500,RAW,"remaining_data"))
def codeplug(raw):
    if len(raw)==RAW:return raw
    if RAW<len(raw)<=RAW+4096 and raw[RAW:].startswith(FOOTER):return raw[:RAW]
    raise ValueError("Expected raw 100 KiB or recognized CHIRP footer")
def compare(template,backup):
    if len(template)!=246400:raise ValueError("Unexpected July template length")
    if hashlib.sha256(template).hexdigest()!=TEMPLATE_SHA:raise ValueError("Not the reference July template")
    start,a=resource(template)
    if start!=0x8000 or len(a)!=RAW:raise ValueError("Unexpected template address range")
    b=codeplug(backup)
    return summarize(a,b)
def summarize(a,b):
    if len(a)!=RAW or len(b)!=RAW:raise ValueError("Expected complete 100 KiB codeplugs")
    slots=lambda x:sum(n.bit_count() for n in x[0xd000:0xd07d])
    return {"template_valid_channels":slots(a),"backup_valid_channels":slots(b),
            "changed_bytes":sum(x!=y for x,y in zip(a,b)),
            "changed_32_byte_blocks":sum(a[i:i+32]!=b[i:i+32] for i in range(0,RAW,32)),
            "regions":{name:sum(x!=y for x,y in zip(a[lo:hi],b[lo:hi])) for lo,hi,name in REGIONS},
            "template_is_recovery_image":False,"calibration_backup_verified":False,"flash_allowed":False}
class Tests(unittest.TestCase):
    def test_compare(self):
        a=bytes(RAW);b=bytearray(a);b[0]=1;b[0xd000]=3;b[-1]=1
        r=summarize(a,b);self.assertEqual(r["changed_bytes"],3)
        self.assertEqual(r["changed_32_byte_blocks"],3)
        self.assertEqual(r["backup_valid_channels"],2)
        self.assertEqual(sum(r["regions"].values()),3)
        self.assertFalse(r["flash_allowed"])
    def test_input(self):
        a=bytes(RAW)
        self.assertEqual(codeplug(a+FOOTER),a)
        for b in (a[:-1],a+b"random"):
            with self.assertRaises(ValueError):codeplug(b)
        with self.assertRaises(ValueError):compare(bytes(246400),a)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--template",type=pathlib.Path);p.add_argument("--backup",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    elif a.template and a.backup:
        if a.template.stat().st_size!=246400 or a.backup.stat().st_size>RAW+4096:p.error("Unexpected file size")
        print(json.dumps(compare(a.template.read_bytes(),a.backup.read_bytes()),indent=2))
    else:p.error("Supply --template and --backup or --test")
