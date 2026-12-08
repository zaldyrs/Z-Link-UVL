"""Consolidated offline deployment gate; cannot authorize firmware flashing.
Reads only explicitly selected backup files and an extracted stock recovery directory.
"""
import argparse
import json
import pathlib
import tempfile
import unittest
from flash_preflight import compare, read_bounded, RAW
from recovery_set_30921 import assess as recovery_assess

def assess(first, second, folder, independent=False, recovery_check=recovery_assess):
    report = {"schema":"zlink.native.deployment.v1", "flash_allowed":False,
              "radio_io":False, "target":"UVL-15W HW2.05.00 / stock3.09.21",
              "checks":{}, "unresolved":["exact MCU, flash and RAM geometry",
                "board pin map, startup and LCD/keypad/RF drivers",
                "supported bootloader image format and application boundaries",
                "calibration and activation preservation and verified rollback",
                "physical TX inhibit and bench validation"]}
    if first is not None and second is not None:
        if first.samefile(second):
            report["checks"]["codeplug"]={"pass":False,"error":"Same physical file supplied twice"}
        else:
            result=compare(read_bounded(first,RAW+4096),read_bounded(second,RAW+4096))
            result["operator_confirmed_independent_reads"]=independent
            result["pass"]=result["payloads_match"] and independent
            report["checks"]["codeplug"]=result
    else:
        report["checks"]["codeplug"]={"pass":False,"error":"Two independently read images required"}
    if folder is not None:
        stock=recovery_check(folder)
        report["checks"]["recovery"]=stock
    else:
        stock={"candidate_set_matches":False}
        report["checks"]["recovery"]=stock
    report["offline_prerequisites_pass"]=bool(report["checks"]["codeplug"]["pass"] and stock["candidate_set_matches"])
    report["physical_recovery_verified"]=False
    report["calibration_backup_verified"]=False
    return report

class Tests(unittest.TestCase):
    def test_gates(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            a=root/"a.img"; b=root/"b.img"
            a.write_bytes(bytes(RAW)); b.write_bytes(bytes(RAW))
            ok=lambda p:{"candidate_set_matches":True}
            self.assertFalse(assess(a,a,root,True,ok)["offline_prerequisites_pass"])
            self.assertFalse(assess(a,b,root,False,ok)["offline_prerequisites_pass"])
            r=assess(a,b,root,True,ok)
            self.assertTrue(r["offline_prerequisites_pass"])
            self.assertFalse(r["flash_allowed"])
            self.assertFalse(r["physical_recovery_verified"])
            b.write_bytes(b"x"+bytes(RAW-1))
            self.assertFalse(assess(a,b,root,True,ok)["offline_prerequisites_pass"])
    def test_missing(self):
        self.assertFalse(assess(None,None,None)["offline_prerequisites_pass"])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--first",type=pathlib.Path)
    p.add_argument("--second",type=pathlib.Path)
    p.add_argument("--stock",type=pathlib.Path)
    p.add_argument("--confirm-independent-reads",action="store_true")
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    else:
        try:
            out=assess(a.first,a.second,a.stock,a.confirm_independent_reads)
            print(json.dumps(out,indent=2))
            raise SystemExit(0 if out["offline_prerequisites_pass"] else 1)
        except (OSError,ValueError) as exc:
            print(json.dumps({"flash_allowed":False,"radio_io":False,"error":str(exc)}))
            raise SystemExit(1)
