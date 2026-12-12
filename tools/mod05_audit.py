"""Verify the stock ZIP and reproduce historical resource checks in memory only."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile, BadZipFile

from mod05_readiness import manifest
from recovery_set_30921 import EXPECTED
import stock_image_mod04b
import stock_language_mod03


def regions(raw):
    """Report half-open resource spans without flattening gaps."""
    spans = []
    count = 0
    for row in BytesIO(raw):
        if not re.fullmatch(rb"[0-9A-F]{14,76}\n", row):
            raise ValueError("Malformed DAT record")
        address, size = int(row[:8], 16), int(row[8:12], 16)
        if len(row) != 13 + size * 2 or address + size > 2**32:
            raise ValueError("Invalid DAT size")
        if spans and address < spans[-1][1]:
            raise ValueError("Overlapping or unordered DAT records")
        if spans and address == spans[-1][1]:
            spans[-1][1] += size
        else:
            spans.append([address, address + size])
        count += 1
    if not count:
        raise ValueError("Empty DAT")
    return dict(records=count, payload_bytes=sum(b-a for a,b in spans),
                spans=[[hex(a), hex(b)] for a,b in spans])


def header(raw):
    length = int.from_bytes(raw[20:24], "little")
    if (len(raw) < 0x810 or len(raw)-length != 2064 or raw[24:32] != b"3.09.21 " or
            raw[52:72] != b"2026-09-21 15:32:18 " or raw[72:528] != b"\xff"*456):
        raise ValueError("Stock header mismatch")
    return dict(version="3.09.21", timestamp=raw[52:71].decode(),
                length_field=length, file_size_delta=2064, executable_offset=None)


def audit(path, docs):
    result = manifest(path, docs)
    if not result["stock_set_clean"] or result["documents"] != "matched":
        raise ValueError("Exact stock review ZIP and July documentation required")
    layouts = {}
    builds = {}
    with ZipFile(path) as archive:
        for name, (_, digest) in EXPECTED.items():
            raw = archive.read(name)
            if sha256(raw).hexdigest() != digest:
                raise ValueError("Stock file changed during verification")
            if name.endswith(".Fir"):
                result["stock_header"] = header(raw)
                continue
            layouts[name] = regions(raw)
            builder = {"Language": stock_language_mod03, "Image": stock_image_mod04b}.get(name.split()[0])
            if builder:
                candidate, info = builder.build(raw)
                if regions(candidate) != layouts[name] or sha256(candidate).hexdigest() != builder.EXPECTED:
                    raise ValueError("Resource reproduction failed")
                builds[name] = {k: v for k, v in info.items() if k.startswith("changed_") or
                                k in ("candidate_sha256", "decision", "flash_allowed")}
    result.update(resource_layouts=layouts, historical_resource_checks=builds)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", required=True, type=Path)
    parser.add_argument("--docs", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.stock, args.docs), sort_keys=True, indent=2))
    except (ValueError, OSError, BadZipFile, NotImplementedError) as exc:
        parser.error(str(exc))
    raise SystemExit(1)  # Same NO_GO status as mod05_readiness.
