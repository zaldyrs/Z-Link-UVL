"""Build MOD 0.3 from exact stock language DAT, offline only."""
import argparse
import hashlib
import json
import pathlib
import struct
import zlib
from stock_language_mod import BASE, STOCK_SHA, decode, encode, inspect, build as build02

EXPECTED = '5dcebee9eba93154fdca83c280ef6ab52cf9036269a837bc0597683bb3d5ae6d'
LABELS = {0: ('Channel Set', 'Channels'), 1: ('Radio Set', 'Z-Link Settings'),
          8: ('Radio INFO', 'Z-Link INFO')}

def build(raw):
    if hashlib.sha256(raw).hexdigest() != STOCK_SHA:
        raise ValueError('Not exact stock Language 1.01.20.DAT')
    old = decode(raw)
    inspect(old)
    if encode(old) != raw:
        raise ValueError('Stock round-trip mismatch')
    count, width, offset = struct.unpack_from('<HHI', old, 96)
    new = old.copy()
    slots = []
    for index, (before, after) in LABELS.items():
        pos = offset + (2*count+index)*width
        expected = before.encode('ascii').ljust(width, b'\0')
        replacement = after.encode('ascii')
        if old[pos:pos+width] != expected or len(replacement) >= width:
            raise ValueError('Unexpected label or slot width')
        new[pos:pos+width] = replacement.ljust(width, b'\0')
        slots.append((pos, pos+width))
    struct.pack_into('<I', new, 24, zlib.crc32(new[64:]))
    new[32:44] = hashlib.sha1(new[3456:]).digest()[:12]
    inspect(new)
    changed = [i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    if not all(24<=i<28 or 32<=i<44 or any(a<=i<b for a,b in slots) for i in changed):
        raise ValueError('Unexpected changed bytes')
    prev = decode(build02(raw)[0])
    diff02 = [i for i,(a,b) in enumerate(zip(prev,new)) if a!=b]
    if not all(24<=i<28 or 32<=i<44 or any(a<=i<b for a,b in slots[:2]) for i in diff02):
        raise ValueError('Unexpected difference from MOD 0.2')
    out = encode(new)
    digest = hashlib.sha256(out).hexdigest()
    if decode(out) != new or len(out)!=len(raw) or digest!=EXPECTED:
        raise ValueError('Candidate validation failed')
    return out, {'candidate_sha256':digest, 'bytes':len(out),
                 'labels':LABELS, 'changed_bytes_vs_stock':len(changed),
                 'changed_records_vs_stock':len({i//32 for i in changed}),
                 'changed_bytes_vs_mod02':len(diff02),
                 'changed_records_vs_mod02':len({i//32 for i in diff02}),
                 'resource_integrity_fields_match':True,
                 'mcu_firmware_modified':False,'radio_io':False,
                 'physical_acceptance_verified':False,'flash_allowed':False,
                 'decision':'OFFLINE_RESOURCE_CANDIDATE_ONLY'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stock',type=pathlib.Path)
    p.add_argument('--output',required=True,type=pathlib.Path)
    a=p.parse_args()
    try:
        if a.stock.stat().st_size != 451990:
            raise ValueError('Wrong stock file size')
        if a.output.suffix.lower() != '.dat' or a.output.name == a.stock.name:
            raise ValueError('Use a distinct candidate DAT filename')
        out,report=build(a.stock.read_bytes())
        with a.output.open('xb') as f:
            f.write(out)
        print(json.dumps(report,indent=2))
    except (OSError,ValueError) as e:
        p.exit(1,f'Candidate generation failed: {e}\n')

if __name__=='__main__':
    main()
