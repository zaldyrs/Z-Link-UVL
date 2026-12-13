"""Offline MOD 0.5 preflight. Never opens a radio or authorizes a write."""
import argparse
import json
from pathlib import Path
from zipfile import BadZipFile
from codeplug_pair_audit import read_image, compare
from codeplug_layout_audit import audit
from mod05_readiness import manifest


def backups(paths):
    if not paths:
        return {"status": "not_checked"}
    a, b = paths
    if not all(p.is_file() for p in paths) or a.samefile(b):
        raise ValueError("Expected two distinct backup files")
    images = [read_image(p) for p in paths]
    result = compare(*images)
    layouts = [audit(image, group_details=True) for image in images]
    problems = [layout["affected_groups"] for layout in layouts]
    flags = []
    if not result["payloads_match"]:
        flags.append("payload_mismatch")
    if any(groups for item in problems for groups in item.values()):
        flags.append("group_inconsistencies")
    if not all(layout["valid_channels"] for layout in layouts):
        flags.append("no_active_channels")
    return dict(status="review_required" if flags else "payloads_match_checks_only",
                flags=flags, changed_bytes=result["changed_bytes"],
                valid_channels=[layout["valid_channels"] for layout in layouts],
                affected_groups=problems, independent_reads_verified=False)


def preflight(stock, paths=None):
    report = manifest(stock)
    return dict(target="TYT UVL-15W HW 2.05.00 FW 3.09.21",
                stock_matches=report["stock_set_clean"], backups=backups(paths),
                application_candidate=None, blockers=report["blockers"],
                calibration_preservation_verified=False, rollback_verified=False,
                radio_io=False, flash_allowed=False, decision="NO_GO")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path, help="Stock review ZIP or isolated directory")
    parser.add_argument("--backups", type=Path, nargs=2, metavar=("BACKUP_A", "BACKUP_B"))
    args = parser.parse_args()
    try:
        result = preflight(args.stock, args.backups)
    except (OSError, ValueError, BadZipFile, RuntimeError, EOFError):
        print(json.dumps(dict(decision="NO_GO", flash_allowed=False, radio_io=False,
                              error="Invalid stock input or backup pair. Check ZIP, V2 layout and distinct files.")))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
