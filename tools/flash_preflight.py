"""Offline UVL-15W preflight. No serial access, no firmware writes.
Codeplug size only is not evidence of calibration or full firmware backup.
"""
import argparse, hashlib, json, pathlib, unittest
from factory_inventory import fir
RAW=102400
FOOTER_MAGIC=b'\x00\xffchirp\xeeimg\x00\x01'
MAX_FIR=16*1024*1024
def read_bounded(path,limit):
    with path.open("rb") as f: raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError("File exceeds expected bounds")
    return raw
def codeplug(raw):
    if len(raw)==RAW:return raw,"raw-length-only"
    if RAW<len(raw)<=RAW+4096 and raw[RAW:].startswith(FOOTER_MAGIC):
        return raw[:RAW],"CHIRP-footer-present"
    raise ValueError("Not an expected 100 KiB codeplug image")
def compare(a,b):
    a,af=codeplug(a);b,bf=codeplug(b)
    changed=sum(x!=y for x,y in zip(a,b))
    return {"payload_bytes":RAW,"first_format":af,"second_format":bf,"changed_bytes":changed,"payloads_match":changed==0,
            "independent_reads_must_be_confirmed_by_operator":True,"calibration_backup_verified":False}
def recovery(raw):
    info=fir(raw)
    return {"header_version":info["version"],"file_bytes":info["bytes"],"sha256":info["sha256"],
            "version_matches_3_09_21":info["matches_installed_version"],"july_layout_matches":info["layout_matches_july"],
            "candidate_only":True,"recovery_verified":False}
def assess(a=None,b=None,stock=None):
    result={"schema":"zlink.flash.preflight.v1","flash_allowed":False,"radio_io":False,"checks":{},
       "unresolved":["exact MCU and board pin mapping","bootloader protocol and firmware container validation","application and calibration flash boundaries","verified compatible recovery and actual rollback","native target executable and bench safety validation"]}
    if a is not None and b is not None:result["checks"]["codeplug_comparison"]=compare(a,b)
    else:result["checks"]["codeplug_comparison"]="two independent reads required"
    if stock is not None:result["checks"]["recovery_candidate"]=recovery(stock)
    else:result["checks"]["recovery_candidate"]="matching factory .Fir required"
    return result
class Test(unittest.TestCase):
    def test_compare(self):
        a=bytes(RAW);b=a+FOOTER_MAGIC+b"test"
        self.assertTrue(compare(a,b)["payloads_match"])
        self.assertEqual(compare(a,b"\x01"+a[1:])["changed_bytes"],1)
        with self.assertRaises(ValueError):compare(a,a+b"bad")
        with self.assertRaises(ValueError):compare(a,a[:-1])
    def test_gate(self):
        a=bytes(RAW);b=bytearray(4096);b[0x14:0x18]=(4096-2064).to_bytes(4,"little");b[0x18:0x20]=b"3.09.21 "
        r=assess(a,a,b)
        self.assertTrue(r["checks"]["recovery_candidate"]["version_matches_3_09_21"])
        self.assertFalse(r["checks"]["recovery_candidate"]["recovery_verified"])
        self.assertFalse(r["flash_allowed"])
        self.assertFalse(assess()["flash_allowed"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--first",type=pathlib.Path);p.add_argument("--second",type=pathlib.Path);p.add_argument("--recovery",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    else:
        if bool(a.first)!=bool(a.second):p.error("Supply both --first and --second, or neither")
        try:
            result=assess(read_bounded(a.first,RAW+4096) if a.first else None,read_bounded(a.second,RAW+4096) if a.second else None,read_bounded(a.recovery,MAX_FIR) if a.recovery else None)
        except (ValueError,OSError) as e:
            result={"flash_allowed":False,"error":str(e)}
        print(json.dumps(result,indent=2))
