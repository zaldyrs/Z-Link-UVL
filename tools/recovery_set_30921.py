"""Offline exact-match recovery candidate verifier. No device I/O."""
import argparse
import hashlib
import json
import pathlib
import unittest

EXPECTED = {
    "UVL-15W(R) 3.9.21 2026-09-21 15.32.16.Fir": (
        990848, "c502f9f2220d876cd7cfbb5a0184dc3a5f437c1aa5487dba9cc77a249c5ff4df"),
    "Image 1.01.00.DAT": (
        7139209, "0164e952aca45c345f152936fd57b54744be5aff78f6ef0b9ec5f63c2abbb5d2"),
    "Language 1.01.20.DAT": (
        451990, "9d5f52f2b8514caaa1c84f8027878c78e253f71aeb9fafe1818c43101358d40c"),
    "Font 1.00.03.DAT": (
        6462595, "4ad8ca79024d131ffb23acc28bb6bfe09f30b17abce1940001cd369a82a5c99f"),
}

def assess(folder, expected=EXPECTED):
    if not folder.is_dir():
        raise ValueError("Expected a directory containing the extracted firmware set")
    found = {name: [] for name in expected}
    for path in folder.rglob("*"):
        if path.name in found and path.is_file() and not path.is_symlink():
            found[path.name].append(path)
    results = {}
    for name, (size, digest) in expected.items():
        matches = found[name]
        valid = 0
        for path in matches:
            if path.stat().st_size != size:
                continue
            with path.open("rb") as f:
                raw = f.read(size + 1)
            if len(raw) == size and hashlib.sha256(raw).hexdigest() == digest:
                valid += 1
        results[name] = {"copies": len(matches), "exact_matches": valid,
                         "pass": bool(matches) and len(matches) == valid}
    return {
        "target": "3.09.21",
        "files": results,
        "candidate_set_matches": all(r["pass"] for r in results.values()),
        "authenticity_independently_verified": False,
        "physical_recovery_verified": False,
        "calibration_activation_verified": False,
        "radio_io": False,
        "flash_allowed": False,
    }

class Tests(unittest.TestCase):
    def test_match_and_reject(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            fixture = b"test"
            expected = {"sample.Fir": (4, hashlib.sha256(fixture).hexdigest())}
            self.assertFalse(assess(root, expected)["candidate_set_matches"])
            (root / "sample.Fir").write_bytes(fixture)
            result = assess(root, expected)
            self.assertTrue(result["candidate_set_matches"])
            self.assertFalse(result["flash_allowed"])
            self.assertFalse(result["physical_recovery_verified"])
            other = root / "nested"
            other.mkdir()
            (other / "sample.Fir").write_bytes(b"fail")
            self.assertFalse(assess(root, expected)["candidate_set_matches"])
            (other / "sample.Fir").write_bytes(fixture)
            self.assertTrue(assess(root, expected)["candidate_set_matches"])

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", nargs="?", type=pathlib.Path)
    p.add_argument("--test", action="store_true")
    a = p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    elif a.directory is not None:
        try:
            result = assess(a.directory)
        except (OSError, ValueError):
            result = {"candidate_set_matches": False, "flash_allowed": False,
                      "error": "Unable to inspect supplied directory"}
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["candidate_set_matches"] else 1)
    else:
        p.error("Provide directory or --test")
