"""Package previously obtained, authorized local XYZ PNG tiles; never fetches network data."""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import struct
import zlib

MAX_PACK = 16 * 1024 * 1024
MAX_TILE = 512 * 1024
MAX_TILES = 256


def validate_png(raw):
    if len(raw) < 45 or len(raw) > MAX_TILE or raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature or size")
    off = 8
    first = True
    has_data = False
    while off + 12 <= len(raw):
        n, typ = struct.unpack_from(">I4s", raw, off)
        end = off + 12 + n
        if end > len(raw):
            raise ValueError("Truncated PNG")
        data = raw[off + 8:off + 8 + n]
        checksum = struct.unpack_from(">I", raw, off + 8 + n)[0]
        if zlib.crc32(typ + data) & 0xffffffff != checksum:
            raise ValueError("PNG checksum mismatch")
        if first:
            if typ != b"IHDR" or n != 13 or struct.unpack_from(">II", data) != (256, 256):
                raise ValueError("Expected 256 x 256 PNG")
            first = False
        if typ == b"IDAT":
            has_data = True
        if typ == b"IEND":
            if n or not has_data or end != len(raw):
                raise ValueError("Invalid PNG ending")
            return
        off = end
    raise ValueError("PNG missing IEND")


def build(root, name, attribution, license_text, center):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("XYZ input must be a real local directory")
    for text, maximum in ((name, 80), (attribution, 300), (license_text, 200)):
        if not isinstance(text, str) or not text.strip() or len(text) > maximum:
            raise ValueError("Name, attribution and license must be nonempty and within limits")
    lat, lon = center
    if not all(math.isfinite(v) for v in center) or abs(lat) > 85 or abs(lon) > 180:
        raise ValueError("Invalid map center")
    tiles, seen = [], set()
    total = 0
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not (Path(directory) / d).is_symlink())
        for filename in sorted(files):
            if not filename.lower().endswith(".png"):
                continue
            p = Path(directory) / filename
            parts = p.relative_to(root).parts
            if p.is_symlink() or len(parts) != 3 or not all(s.isascii() and s.isdecimal() for s in (parts[0], parts[1], p.stem)):
                raise ValueError("Expected regular local files z/x/y.png")
            z, x, y = int(parts[0]), int(parts[1]), int(p.stem)
            if not 0 <= z <= 19 or not 0 <= x < 2**z or not 0 <= y < 2**z or (z, x, y) in seen:
                raise ValueError("Invalid or duplicate XYZ coordinates")
            if len(tiles) >= MAX_TILES or p.stat().st_size > MAX_TILE:
                raise ValueError("Tile count or size exceeds limit")
            with p.open("rb") as stream:
                raw = stream.read(MAX_TILE + 1)
            validate_png(raw)
            total += len(raw)
            if total > MAX_PACK:
                raise ValueError("Map pack exceeds size limit")
            seen.add((z, x, y))
            tiles.append({"z": z, "x": x, "y": y, "png": base64.b64encode(raw).decode("ascii")})
    if not tiles:
        raise ValueError("No PNG tiles found")
    pack = {"schema": "zlink.raster.xyz.v1", "name": name, "attribution": attribution,
            "license": license_text, "center": [lat, lon], "tiles": sorted(tiles, key=lambda t: (t["z"], t["x"], t["y"]))}
    encoded = json.dumps(pack, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    if len(encoded) > MAX_PACK:
        raise ValueError("Encoded JSON exceeds 16 MiB")
    return encoded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Local z/x/y.png directory")
    parser.add_argument("output", type=Path, help="New JSON file; will not overwrite")
    parser.add_argument("--name", required=True)
    parser.add_argument("--attribution", required=True)
    parser.add_argument("--license", dest="license_text", required=True)
    parser.add_argument("--center", type=float, nargs=2, required=True, metavar=("LAT", "LON"))
    parser.add_argument("--rights-confirmed", action="store_true")
    args = parser.parse_args()
    if not args.rights_confirmed:
        parser.error("Confirm the source permits offline use with --rights-confirmed")
    try:
        payload = build(args.root, args.name, args.attribution, args.license_text, args.center)
        with args.output.open("xb") as stream:
            stream.write(payload)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Map package rejected: {exc}\n")
    print(f"Created {args.output} ({len(payload)} bytes); no network requests.")


if __name__ == "__main__":
    main()
