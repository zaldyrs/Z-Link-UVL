"""Legacy V1.0 layout audit ONLY. Does not infer the newer 32-list map.
Input must be a raw 102400-byte codeplug or recognized CHIRP image.
No serial I/O, writes, names, channel numbers or identifiers in output.
"""
import argparse,json,pathlib,struct,unittest
RAW=102400
FOOTER=b"\x00\xffchirp\xeeimg\x00\x01"
def audit(raw):
    if len(raw)==RAW: b=raw
    elif RAW<len(raw)<=RAW+4096 and raw[RAW:].startswith(FOOTER): b=raw[:RAW]
    else: raise ValueError("Unsupported codeplug length or footer")
    def group(table,bitmap,settings):
        members=nonempty=invalid=duplicates=0
        for i in range(16):
            values=struct.unpack_from("<128H",b,table-0x8000+i*256)
            used=[v for v in values if v<1000]
            members+=len(used);nonempty+=bool(used)
            invalid+=sum(1000<=v<65535 for v in values)
            duplicates+=len(used)-len(set(used))
        bits=b[bitmap-0x8000:bitmap-0x8000+2000]
        sel=b[settings-0x8000:settings-0x8000+2]
        return {"nonempty_lists":nonempty,"valid_range_member_entries":members,
                "invalid_member_entries":invalid,"duplicate_member_entries":duplicates,
                "membership_bitmap_all_ff":all(v==255 for v in bits),
                "membership_bitmap_all_zero":not any(bits),
                "selection_state":["none" if v==255 else "legacy_range" if v<16 else "outside_legacy_range" for v in sel],
                "membership_semantics_verified":False}
    return {"layout":"storage V1.0 legacy 16-list hypothesis only",
            "zones":group(0x18000,0x1a000,0x1b200),
            "scan_lists":group(0x19000,0x1a800,0x1b600),
            "new_32_list_layout_verified":False,"flash_allowed":False}
class Tests(unittest.TestCase):
    def test_erased(self):
        r=audit(bytes([255])*RAW)
        for k in ("zones","scan_lists"):
            self.assertEqual(r[k]["nonempty_lists"],0)
            self.assertTrue(r[k]["membership_bitmap_all_ff"])
            self.assertEqual(r[k]["selection_state"],["none","none"])
        self.assertFalse(r["flash_allowed"])
    def test_mixed(self):
        b=bytearray([255])*RAW
        struct.pack_into("<4H",b,0x10000,0,999,999,1000)
        b[0x13200:0x13202]=bytes([15,16])
        z=audit(b)["zones"]
        self.assertEqual((z["nonempty_lists"],z["valid_range_member_entries"],z["invalid_member_entries"],z["duplicate_member_entries"]),(1,3,1,1))
        self.assertEqual(z["selection_state"],["legacy_range","outside_legacy_range"])
    def test_size(self):
        self.assertEqual(audit(bytes(RAW)+FOOTER)["zones"]["valid_range_member_entries"],2048)
        for b in (bytes(RAW-1),bytes(RAW)+b"x"):
            with self.assertRaises(ValueError):audit(b)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("file",nargs="?",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    elif a.file:
        if a.file.stat().st_size>RAW+4096:p.error("Oversize codeplug")
        print(json.dumps(audit(a.file.read_bytes()),indent=2))
    else:p.error("Provide codeplug or --test")
