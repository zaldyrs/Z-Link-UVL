"""Offline compatibility contract for future Z-Link-to-Z-Link RX updates.
Synthetic tests only; not a bootloader, signature verifier, or flash authorization.
"""
import argparse
import json
import re
import unittest

TARGET = "TYT UVL-15W HW2.05.00"
FROZEN = ("hardware_profile_sha256", "memory_map_sha256",
          "bootloader_contract_sha256", "protected_regions_sha256",
          "codeplug_schema_sha256")
FIELDS = {"target", "version", "image_sha256", "mode", *FROZEN}

def valid_hash(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{64}", value)) and len(set(value)) > 1

def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})", value):
        raise ValueError("Expected three-part numeric release version")
    return tuple(map(int, value.split(".")))

def validate_record(record):
    if not isinstance(record, dict) or set(record) != FIELDS:
        raise ValueError("Incomplete or unexpected metadata fields")
    if record["target"] != TARGET or record["mode"] != "RX":
        raise ValueError("Wrong target or release mode")
    version(record["version"])
    if not all(valid_hash(record[k]) for k in (*FROZEN, "image_sha256")):
        raise ValueError("Missing or placeholder evidence digest")

def assess(installed, candidate):
    errors=[]
    try:
        validate_record(installed)
        validate_record(candidate)
        if version(candidate["version"]) <= version(installed["version"]):
            errors.append("Candidate is not a newer release")
        if candidate["image_sha256"] == installed["image_sha256"]:
            errors.append("Candidate image digest unchanged")
        for key in FROZEN:
            if installed[key] != candidate[key]:
                errors.append("Changed frozen contract: "+key)
    except ValueError as e:
        errors.append(str(e))
    return {"schema":"zlink.native.update_contract.v1",
            "metadata_compatible":not errors, "errors":errors,
            "artifact_bytes_verified":False, "authentication_verified":False,
            "hardware_evidence_verified":False, "rollback_verified":False,
            "radio_io":False, "flash_allowed":False, "decision":"NO_GO"}

class Tests(unittest.TestCase):
    def pair(self):
        import hashlib
        digest=lambda x:hashlib.sha256(x.encode()).hexdigest()
        old={"target":TARGET,"version":"0.1.0","mode":"RX",
             "image_sha256":digest("synthetic-image-1"),
             **{key:digest("synthetic-"+key) for key in FROZEN}}
        new={**old,"version":"0.1.1","image_sha256":digest("synthetic-image-2")}
        return old,new

    def test_compatible_is_not_authorized(self):
        a,b=self.pair()
        r=assess(a,b)
        self.assertTrue(r["metadata_compatible"])
        self.assertFalse(r["flash_allowed"])
        self.assertFalse(r["authentication_verified"])
        self.assertFalse(r["artifact_bytes_verified"])
        self.assertFalse(r["radio_io"])

    def test_frozen_contracts(self):
        for key in FROZEN:
            a,b=self.pair()
            b[key]=b["image_sha256"]
            self.assertFalse(assess(a,b)["metadata_compatible"],key)

    def test_rejected_metadata(self):
        for key,val in (("version","0.1.0"),("version","0.0.9"),
                        ("version","0.1.01"),("mode","TX"),
                        ("target","unknown"),("image_sha256","0"*64)):
            a,b=self.pair()
            b[key]=val
            self.assertFalse(assess(a,b)["metadata_compatible"],key)
        a,b=self.pair()
        b["image_sha256"]=a["image_sha256"]
        self.assertFalse(assess(a,b)["metadata_compatible"])
        del b["image_sha256"]
        self.assertFalse(assess(a,b)["metadata_compatible"])
        self.assertFalse(assess(None,b)["metadata_compatible"])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--test",action="store_true")
    args=p.parse_args()
    if args.test:
        unittest.main(argv=["test"])
    else:
        print(json.dumps(assess(None,None),indent=2))
