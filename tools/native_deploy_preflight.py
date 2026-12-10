"""Consolidated offline deployment gate; cannot authorize firmware flashing.
Reads only explicitly selected backup files and an extracted stock recovery directory.
"""
import argparse
import hashlib
import datetime as dt
import json
import pathlib
import tempfile
import unittest
from flash_preflight import compare, codeplug, read_bounded, RAW
from codeplug_layout_audit import audit
from recovery_set_30921 import assess as recovery_assess

def assess(first, second, folder, independent=False, recovery_check=recovery_assess):
    report = {"schema":"zlink.native.deployment.v1", "flash_allowed":False,
              "radio_io":False, "target":"UVL-15W HW2.05.00 / stock3.09.21",
              "checks":{}, "unresolved":["exact MCU, flash and RAM geometry",
                "board pin map, startup and LCD/keypad/RF drivers",
                "supported bootloader image format and application boundaries",
                "calibration and activation preservation and verified rollback",
                "physical TX inhibit and bench validation"]}
    report["evaluated_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
    report["decision"]="NO_GO"
    # Validate each independent evidence lane even if the other is missing.
    try:
        if first is None or second is None:
            raise ValueError("Two independently read images required")
        if not first.is_file() or not second.is_file():
            raise ValueError("Both backup paths must be existing regular files")
        if first.samefile(second):
            raise ValueError("Same physical file supplied twice")
        raw_a=read_bounded(first,RAW+4096)
        raw_b=read_bounded(second,RAW+4096)
        payload_a,_=codeplug(raw_a)
        payload_b,_=codeplug(raw_b)
        result=compare(raw_a,raw_b)
        layouts=[audit(payload_a),audit(payload_b)]
        result["layout_audits"]=layouts
        result["both_v2_markers"]=all(a["layout"]==2 and a["layout_verified"] for a in layouts)
        result["operator_confirmed_independent_reads"]=bool(independent)
        result["independent_reads_verified"]=False  # operator claim is not attestation
        result["local_sha256"]={
            "first_file":hashlib.sha256(raw_a).hexdigest(),
            "second_file":hashlib.sha256(raw_b).hexdigest(),
            "first_payload":hashlib.sha256(payload_a).hexdigest(),
            "second_payload":hashlib.sha256(payload_b).hexdigest()}
        result["pass"]=result["payloads_match"] and bool(independent) and result["both_v2_markers"]
        result["scope"]="Codeplug consistency and reported acquisition only; layout marker is not proof of radio origin"
        report["checks"]["codeplug"]=result
    except (ValueError,OSError):
        # Avoid printing local paths/device-identifying filenames.
        report["checks"]["codeplug"]={"pass":False,"error":"Missing, duplicate, malformed or unreadable backup files"}
    try:
        if folder is None:
            raise ValueError("Stock directory required")
        stock=recovery_check(folder)
    except (ValueError,OSError):
        stock={"candidate_set_matches":False,"error":"Missing or unreadable stock recovery directory"}
    report["checks"]["recovery"]=stock
    report["offline_prerequisites_pass"]=bool(report["checks"]["codeplug"]["pass"] and stock["candidate_set_matches"])
    report["backup_scope"]="100 KiB programming area only; not full MCU, calibration or activation"
    report["physical_recovery_verified"]=False
    report["calibration_backup_verified"]=False
    return report

class Tests(unittest.TestCase):
    def test_gates(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            a=root/"a.img"; b=root/"b.img"
            fixture=bytearray([255])*RAW
            fixture[0x16B00:0x16B05]=b"EDG1\x02"
            fixture[0xD000:0xD07D]=bytes(125)
            a.write_bytes(fixture); b.write_bytes(fixture)
            ok=lambda p:{"candidate_set_matches":True}
            self.assertFalse(assess(a,a,root,True,ok)["offline_prerequisites_pass"])
            self.assertFalse(assess(a,b,root,False,ok)["offline_prerequisites_pass"])
            r=assess(a,b,root,True,ok)
            self.assertTrue(r["offline_prerequisites_pass"])
            self.assertFalse(r["flash_allowed"])
            self.assertFalse(r["physical_recovery_verified"])
            self.assertTrue(r["checks"]["codeplug"]["both_v2_markers"])
            self.assertEqual(r["checks"]["codeplug"]["local_sha256"]["first_payload"],r["checks"]["codeplug"]["local_sha256"]["second_payload"])
            self.assertFalse(r["checks"]["codeplug"]["independent_reads_verified"])
            self.assertEqual(r["decision"],"NO_GO")
            b.write_bytes(b"x"+fixture[1:])
            self.assertFalse(assess(a,b,root,True,ok)["offline_prerequisites_pass"])
    def test_false_pass_and_independent_lanes(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            a=root/"a.img";b=root/"b.img"
            a.write_bytes(bytes(RAW));b.write_bytes(bytes(RAW))
            ok=lambda _:{"candidate_set_matches":True}
            r=assess(a,b,root,True,ok)
            self.assertFalse(r["offline_prerequisites_pass"])
            self.assertTrue(r["checks"]["codeplug"]["payloads_match"])
            self.assertFalse(r["checks"]["codeplug"]["both_v2_markers"])
            self.assertTrue(r["checks"]["recovery"]["candidate_set_matches"])
            r=assess(a,root/"missing.img",root,True,ok)
            self.assertFalse(r["checks"]["codeplug"]["pass"])
            self.assertTrue(r["checks"]["recovery"]["candidate_set_matches"])
            fixture=bytearray([255])*RAW
            fixture[0x16B00:0x16B05]=b"EDG1\x02"
            fixture[0xD000:0xD07D]=bytes(125)
            a.write_bytes(fixture);b.write_bytes(fixture)
            def unavailable(_): raise OSError("missing")
            r=assess(a,b,root,True,unavailable)
            self.assertTrue(r["checks"]["codeplug"]["pass"])
            self.assertFalse(r["offline_prerequisites_pass"])
            self.assertFalse(r["flash_allowed"])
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
