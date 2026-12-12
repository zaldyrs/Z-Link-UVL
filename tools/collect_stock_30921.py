"""Windows or Linux, Python 3.8+. Collect only hash-matched 3.09.21 stock files."""
import hashlib
import io
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

# Copied for standalone use. Tests enforce equality with recovery_set_30921.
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


def collect(source, output, expected=EXPECTED):
    found = {}
    budget = 512 * 1024 * 1024

    def scan(stream, depth):
        nonlocal budget
        with ZipFile(stream) as archive:
            for item in archive.infolist():
                name = item.filename.replace(chr(92), "/").split("/")[-1]
                nested = depth < 3 and name.lower().endswith(".zip")
                if not nested and (name not in expected or item.file_size != expected[name][0]):
                    continue
                budget -= item.file_size
                if budget < 0:
                    raise ValueError("Archive exceeds scan budget")
                data = archive.read(item)
                if nested:
                    scan(io.BytesIO(data), depth + 1)
                elif hashlib.sha256(data).hexdigest() == expected[name][1]:
                    found[name] = data
                if len(found) == len(expected):
                    return

    scan(source, 0)
    missing = sorted(set(expected) - set(found))
    if missing:
        raise ValueError("Missing or mismatched files: " + ", ".join(missing))
    with ZipFile(output, "x") as bundle:
        for name in sorted(found):
            bundle.writestr(ZipInfo(name), found[name], compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    source = Path(sys.argv[1] if len(sys.argv) > 1 else "20261203161545_3690.zip")
    output = source.with_name("stock-30921-review.zip")
    collect(source, output)
    print("Four SHA256 matches. Offline review only. Do not flash.", output)
