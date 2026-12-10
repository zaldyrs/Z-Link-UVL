"""Read-only intake for TYT UVL-15W stock firmware. No device communication."""
import argparse
import hashlib
import json
from pathlib import Path
import math
from collections import Counter

EXPECTED = "c502f9f2220d876cd7cfbb5a0184dc3a5f437c1aa5487dba9cc77a249c5ff4df"
SIZE = 990848

def inspect(path):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    counts = Counter(raw)
    entropy = -sum((n / len(raw)) * math.log2(n / len(raw)) for n in counts.values()) if raw else 0
    return {"filename": path.name, "size": len(raw), "sha256": digest,
            "stock_identity_match": digest == EXPECTED and len(raw) == SIZE,
            "first_64_bytes": raw[:64].hex(), "last_64_bytes": raw[-64:].hex(),
            "entropy_bits_per_byte": round(entropy, 4),
            "elf_magic_offset": raw.find(b"\x7fELF"),
            "firmware_modified": False, "flash_allowed": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("firmware", type=Path)
    args = parser.parse_args()
    report = inspect(args.firmware)
    print(json.dumps(report, indent=2))
    return 0 if report["stock_identity_match"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
