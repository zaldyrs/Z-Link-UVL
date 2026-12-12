"""Read-only MOD 0.5 engineering manifest. A stock match never clears release gates."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from recovery_set_30921 import EXPECTED, assess
from read_normal_identity import REQUEST, encode_data

DOC_SHA = "5ee64c169a571b11136b6fcd9495b637be1ae58862026e83c00bd6adc1f2c949"


def documents(path):
    if not path:
        return "missing"
    if path.stat().st_size != 33929 or hashlib.sha256(path.read_bytes()).hexdigest() != DOC_SHA:
        return "mismatch"
    with ZipFile(path) as archive:
        if archive.testzip():
            return "bad_crc"
        storage, protocol = [archive.read(n).decode() for n in archive.namelist() if n.endswith(".html")]
    if not all(s in storage for s in ("0x0001BA00", "0x00015400", "bit165")):
        return "unexpected_storage"
    model = b"UVL-15W"
    if (REQUEST.hex(" ").upper() not in protocol or
            encode_data(model + bytes([-sum(model) & 255])) != REQUEST[5:-1]):
        return "protocol_mismatch"
    return "matched"


def review_zip(path, docs=None):
    """Accept only a flat, exact four-file collector ZIP. Never run or install it."""
    if path.is_symlink() or path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("Expected a local review ZIP up to 32 MiB")
    with ZipFile(path) as archive, TemporaryDirectory() as temp:
        entries = archive.infolist()
        if sorted(item.filename for item in entries) != sorted(EXPECTED):
            raise ValueError("Expected exactly the four stock filenames at ZIP root")
        for item in entries:
            kind = (item.external_attr >> 16) & 0o170000
            if (kind not in (0, 0o100000) or item.flag_bits & 1 or
                    item.file_size != EXPECTED[item.filename][0]):
                raise ValueError("Unexpected entry type, encryption or stock file size")
            # Only allowlisted flat names reach this point. assess checks SHA256.
            (Path(temp) / item.filename).write_bytes(archive.read(item))
        result = manifest(Path(temp), docs)
        result["review_zip_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return result


def manifest(folder=None, docs=None):
    if folder and folder.is_file():
        return review_zip(folder, docs)
    if folder and folder.is_symlink():
        raise ValueError("Expected a local stock folder")
    stock = assess(folder) if folder else None
    extras = []
    if folder:
        extras = sorted(p.name for p in folder.rglob("*")
                        if p.is_symlink() or (p.suffix.lower() in (".fir", ".dat") and
                        (p.name not in EXPECTED or not p.is_file())))
    clean = bool(stock and stock["candidate_set_matches"] and not extras and
                 all(item["copies"] == 1 for item in stock["files"].values()))
    blockers = ["no_verified_application_patch", "no_supported_repackaging",
                "no_updater_candidate", "physical_recovery_unproven"]
    if not clean:
        blockers.append("stock_set_missing_or_ambiguous")
    return dict(mod="0.5", model="TYT UVL-15W", hardware="2.05.00", baseline="3.09.21",
                factory_reference_only="3.12.09", documents=documents(docs),
                expected_document_sha256=DOC_SHA,
                reference_files={name: dict(size=size, sha256=digest)
                                 for name, (size, digest) in EXPECTED.items()},
                stock=stock, unexpected_resources=extras,
                stock_set_clean=clean, blockers=blockers,
                application_candidate=None, verified_patch_ranges=[], recovery_proven=False,
                flash_allowed=False, decision="NO_GO")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, help="Dedicated stock folder or stock-30921-review.zip")
    parser.add_argument("--docs", type=Path, help="July TYT documentation ZIP")
    args = parser.parse_args()
    try:
        print(json.dumps(manifest(args.stock, args.docs), sort_keys=True, indent=2))
    except (OSError, ValueError, BadZipFile, NotImplementedError) as exc:
        parser.error(str(exc))
    raise SystemExit(1)  # No verified updater candidate exists.
