"""Build a deterministic, source-only UI review ZIP from a closed file list."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo
import argparse

ROOT = Path(__file__).resolve().parents[1]
UNITS = ("zstock zfactory ztyt_stream zapp zui zui_draw zsat_reader "
         "zsat_navigation zsat_service zgps zaprs zchannel zsync zfb").split()
EXTRA = ("native/zrx_metadata.h native/ztyt_reference.h native/build_ui_library.sh "
         "native/engineering_link.ld native/TYT_APPLICATION_REQUEST.md "
         "tests/test_zstock.c tests/mod05_frames.c tests/mod05_frames.sh "
         "tests/check_ui_source.sh tests/arm/frames.py").split()


def build(destination):
    paths = EXTRA + ["native/" + unit + ".c" for unit in UNITS]
    paths += ["native/" + unit + ".h" for unit in UNITS if unit != "zsat_reader"]
    sources = {name: (ROOT/name).read_bytes() for name in paths}
    sources["README.md"] = (ROOT/"native/UI_REVIEW.md").read_bytes()
    sources["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n"
        for name, data in sorted(sources.items())).encode()
    with ZipFile(destination, "x") as archive:
        for name, data in sorted(sources.items()):
            item = ZipInfo(name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.destination.suffix.lower() != ".zip":
        parser.error("Use a new .zip destination")
    build(args.destination)
