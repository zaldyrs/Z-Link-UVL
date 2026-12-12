"""Read-only 3.09.21 UI resource correlation and FIR comparison. Never emits firmware."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from zipfile import BadZipFile, ZipFile

from mod05_audit import header
from recovery_set_30921 import EXPECTED
import stock_image_mod04b as image
import stock_language_mod as language


def compare(stock, candidate):
    if len(stock) != len(candidate):
        return {"reason": "size_mismatch", "candidate_bytes": len(candidate), "flash_allowed": False}
    changed = runs = 0
    previous = False
    for a, b in zip(stock, candidate):
        different = a != b
        runs += different and not previous
        changed += different
        previous = different
    return dict(sha256=hashlib.sha256(candidate).hexdigest(), changed_bytes=changed,
                changed_runs=runs, unapproved_bytes=changed, flash_allowed=False,
                reason="unapproved_changes" if changed else "unchanged_stock")


def correlate(fir, lang, pictures):
    language.inspect(lang)
    entries = image.inspect(pictures)
    count, width, offset = struct.unpack_from("<HHI", lang, 96)
    if (count, width) != (9, 32):
        raise ValueError("Unexpected language group")
    slots = [offset+(2*count+i)*width for i in range(count)]
    anchors = {"language_group_descriptor": lang[96:104],
               "english_slot_sequence": lang[slots[0]:slots[-1]+width],
               "image_directory_196_197": pictures[32+196*4:32+198*4]}
    labels = {}
    for i, pos in enumerate(slots):
        value = bytes(lang[pos:pos+width]).rstrip(b"\0").decode("ascii")
        labels[value] = hex(pos)
        anchors[f"slot_{i}_padded"] = lang[pos:pos+width]
        if len(value) >= 8:
            anchors[f"slot_{i}_ascii"] = value.encode("ascii")
            anchors[f"slot_{i}_utf16le"] = value.encode("utf-16le")
    if len(labels) != 9:
        raise ValueError("Duplicate labels")
    pixels = {}
    for i in image.TARGETS:
        start, _, _, first, end, _ = entries[i]
        anchors[f"bitmap_header_{i}"] = pictures[start:first]
        pixels[str(i)] = [hex(first), hex(end)]
    for name, positions in (("menu", slots), ("images", [entries[i][0] for i in image.TARGETS])):
        base = language.BASE if name == "menu" else image.BASE
        for origin, delta in (("relative", 0), ("dat_address", base)):
            anchors[name+"_"+origin] = b"".join(struct.pack("<I", p+delta) for p in positions)
    return dict(decoded_language_slot_offsets=labels, slot_bytes=width,
                decoded_image_pixel_spans=pixels,
                exact_fir_match_counts={name: fir.count(key) for name, key in anchors.items()})


def repeated_fragments(fir):
    """Compare aligned fragments across the inferred 0x810 split, including metadata."""
    offsets = {}
    for pos in range(0x210, len(fir)-15, 16):
        offsets.setdefault(bytes(fir[pos:pos+16]), []).append(pos)
    groups = [items for items in offsets.values() if len(items)>1]
    sector = fir[0x610:0x810]
    matches = [hex(pos) for pos in range(0x810, len(fir)-511, 512)
               if fir[pos:pos+512] == sector]
    return dict(repeated_16_byte_groups=len(groups),
                groups_spanning_length_boundary=sum(g[0]<0x810<=g[-1] for g in groups),
                groups_at_same_sector_phase=sum(len({p%512 for p in g})==1 for g in groups),
                copies_of_0x610_sector_after_length_boundary=matches)


def report(path, candidate=None):
    with ZipFile(path) as z:
        if sorted(z.namelist()) != sorted(EXPECTED):
            raise ValueError("Expected four stock files")
        files = {}
        for name, (size, digest) in EXPECTED.items():
            if z.getinfo(name).file_size != size:
                raise ValueError("Stock length mismatch")
            data = z.read(name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Stock identity mismatch")
            files[name.split()[0]] = data
    fir = files["UVL-15W(R)"]
    ui = correlate(fir, language.decode(files["Language"]), image.decode(files["Image"]))
    result = dict(stock_sha256=hashlib.sha256(fir).hexdigest(), stock_header=header(fir),
                  ui=ui, repetition=repeated_fragments(fir), verified_application_ranges=[], flash_allowed=False, decision="NO_GO")
    if candidate is not None:
        if candidate.stat().st_size != len(fir):
            raise ValueError("Candidate size differs from stock")
        result["comparison"] = compare(fir, candidate.read_bytes())
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock_zip", type=Path)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.stock_zip, args.candidate), sort_keys=True, indent=2))
    except (ValueError, OSError, BadZipFile, RuntimeError) as exc:
        parser.error(str(exc))
    raise SystemExit(1)
