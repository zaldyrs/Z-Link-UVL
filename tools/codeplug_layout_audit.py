"""Independent read-only structural audit.
Layout 2 corroborated by CHIRP driver revision f0b6c77a, tested on 3.09.21.
No raw channel data, IDs, names, serial I/O or image modification.
"""
import argparse, json, pathlib, unittest
from july_codeplug_audit import codeplug

def audit(raw):
    b=codeplug(raw)
    markers=(b[0x13b00:0x13b05]==b"EDG1\x01",b[0x16b00:0x16b05]==b"EDG1\x02")
    out={"layout":None,"layout_verified":False,"flash_allowed":False}
    if markers==(True,False):
        count,width,order=16,2,"little"
        offsets=((0x10000,0x12000),(0x11000,0x12800))
        out["layout"]=1
    elif markers==(False,True):
        count,width,order=32,4,"big"
        offsets=((0x10000,0x14000),(0x12000,0x15000))
        out["layout"]=2
    else:
        out["reason"]="missing or conflicting explicit layout markers"
        return out
    out["layout_verified"]=True
    out["capacity_per_group"]=128
    out["group_count"]=count
    out["valid_channels"]=sum(v.bit_count() for v in b[0xd000:0xd07d])
    for kind,(base,bitmap) in zip(("zones","scan_lists"),offsets):
        memberships=[int.from_bytes(b[bitmap+i*width:bitmap+(i+1)*width],"little") for i in range(1000)]
        totals={"nonempty_groups":0,"member_entries":0,"out_of_range_entries":0,"duplicate_entries":0,"bitmap_disagreements":0,"references_to_empty_channels":0}
        for g in range(count):
            start=base+g*256
            ids=[int.from_bytes(b[start+i:start+i+2],order) for i in range(0,256,2)]
            valid=[i for i in ids if i<1000]
            unique=set(valid)
            totals["nonempty_groups"]+=bool(valid)
            totals["member_entries"]+=len(valid)
            totals["out_of_range_entries"]+=sum(1000<=v<65535 for v in ids)
            totals["duplicate_entries"]+=len(valid)-len(unique)
            totals["bitmap_disagreements"]+=sum((i in unique)!= (not bool(mask&(1<<g))) for i,mask in enumerate(memberships))
            totals["references_to_empty_channels"]+=sum(not bool(b[0xd000+i//8]&(1<<(i%8))) for i in unique)
        out[kind]=totals
    return out

class Tests(unittest.TestCase):
    def test_new(self):
        b=bytearray([255])*102400
        b[0x16b00:0x16b05]=b"EDG1\x02"
        b[0xd000:0xd07d]=bytes(125);b[0xd000]=1
        b[0x10000:0x10002]=b"\x00\x00";b[0x14000]=254
        r=audit(b);self.assertEqual(r["layout"],2)
        self.assertEqual(r["zones"]["member_entries"],1)
        self.assertEqual(r["zones"]["bitmap_disagreements"],0)
        self.assertEqual(r["zones"]["references_to_empty_channels"],0)
        b[0x10002:0x10006]=b"\x00\x00\x04\x00";b[0x14000]=255
        r=audit(b);self.assertEqual(r["zones"]["duplicate_entries"],1)
        self.assertEqual(r["zones"]["out_of_range_entries"],1)
        self.assertEqual(r["zones"]["bitmap_disagreements"],1)
    def test_old(self):
        b=bytearray([255])*102400;b[0x13b00:0x13b05]=b"EDG1\x01"
        b[0x10000:0x10002]=b"\x01\x00";b[0x12002]=254
        self.assertEqual(audit(b)["zones"]["bitmap_disagreements"],0)
        self.assertEqual(audit(b)["zones"]["member_entries"],1)
    def test_unknown(self):
        b=bytearray([255])*102400
        self.assertIsNone(audit(b)["layout"])
        b[0x13b00:0x13b05]=b"EDG1\x01";b[0x16b00:0x16b05]=b"EDG1\x02"
        self.assertIsNone(audit(b)["layout"])
        self.assertFalse(audit(b)["flash_allowed"])

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("file",nargs="?",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    elif a.file:
        if a.file.stat().st_size>106496:p.error("Oversize backup")
        print(json.dumps(audit(a.file.read_bytes()),indent=2))
    else:p.error("Specify backup or --test")
