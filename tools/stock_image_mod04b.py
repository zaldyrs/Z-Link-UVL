"""Bounded MOD 0.4B Z-Link palette image-resource candidate, offline only."""
import argparse
import hashlib
import json
import pathlib
import re
import struct

BASE=0x170000
SIZE=2966944
STOCK='0164e952aca45c345f152936fd57b54744be5aff78f6ef0b9ec5f63c2abbb5d2'
EXPECTED='1bf20fe716e426fa7ccf97f680984cbd69e5eb48f5f237eaec877de6c3015df9'
TARGETS={196:(70,70),197:(80,80)}
OLD=bytes((0,255,255))
NEW=bytes((0x19,0xC7,0xAC))

def decode(raw):
    lines=raw.splitlines(keepends=True)
    if len(lines)!=SIZE//32:
        raise ValueError('Unexpected record count')
    data=bytearray()
    for i,line in enumerate(lines):
        if not re.fullmatch(rb'[0-9A-F]{76}\n',line) or int(line[:8],16)!=BASE+32*i or line[8:12]!=b'0020':
            raise ValueError('Invalid record')
        data.extend(bytes.fromhex(line[12:76].decode('ascii')))
    return data

def encode(data):
    return b''.join(f'{BASE+i:08X}0020'.encode()+data[i:i+32].hex().upper().encode()+b'\n' for i in range(0,len(data),32))

def inspect(data):
    if len(data)!=SIZE or data[:32]!=b'\x01\x01\x00'+b'\xff'*29:
        raise ValueError('Wrong stock image header')
    table=struct.unpack_from('<504I',data,32)
    if table[237:]!=(0xffffffff,)*267 or table[0]!=0:
        raise ValueError('Wrong image table')
    offsets=[2048+x for x in table[:237]]
    entries=[]
    for o,e in zip(offsets,offsets[1:]+[len(data)]):
        if o%32 or not 2048<=o<e<=len(data) or data[o:o+4]!=b'BM\x1b\x00':
            raise ValueError('Invalid image entry')
        w,h,stride,bits=struct.unpack_from('<HHHH',data,o+4)
        p=o+16;q=p+w*h*3
        if not (0<w<=320 and 0<h<=320) or stride!=3*w or bits!=24 or data[o+12:p]!=bytes(4) or e-o!=((16+w*h*3+31)//32)*32 or data[q:e]!=b'\xff'*(e-q):
            raise ValueError('Invalid bitmap extent')
        entries.append((o,w,h,p,q,e))
    return entries

def build(raw):
    if hashlib.sha256(raw).hexdigest()!=STOCK:
        raise ValueError('Wrong stock SHA256')
    old=decode(raw)
    if encode(old)!=raw:
        raise ValueError('Stock roundtrip mismatch')
    entries=inspect(old);new=old.copy();counts={};allowed=set()
    for i,(w,h) in TARGETS.items():
        _,a,b,p,q,_=entries[i]
        if (a,b)!=(w,h):
            raise ValueError('Unexpected target dimensions')
        count=0
        for y in range(4,h-4):
            for x in range(4,w-4):
                j=p+3*(y*w+x)
                if old[j:j+3]==OLD:
                    new[j:j+3]=NEW
                    allowed.update(range(j,j+3));count+=1
        counts[i]=count
    if counts!={196:946,197:1252}:
        raise ValueError('Unexpected pixel counts')
    changed=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    if not set(changed)<=allowed or inspect(new)!=entries:
        raise ValueError('Unexpected changed ranges')
    out=encode(new)
    digest=hashlib.sha256(out).hexdigest()
    if len(out)!=len(raw) or decode(out)!=new or digest!=EXPECTED:
        raise ValueError('Candidate roundtrip or digest mismatch')
    return out,{'stock_sha256':STOCK,'candidate_sha256':digest,'bytes':len(out),'image_entries':len(entries),'changed_images_zero_based':list(TARGETS),'changed_pixels':counts,'changed_decoded_bytes':len(changed),'changed_records':len({i//32 for i in changed}),'headers_offsets_dimensions_preserved':True,'mcu_firmware_modified':False,'radio_io':False,'physical_acceptance_verified':False,'flash_allowed':False,'decision':'OFFLINE_IMAGE_CANDIDATE_ONLY'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stock',type=pathlib.Path)
    p.add_argument('--output',required=True,type=pathlib.Path)
    a=p.parse_args()
    try:
        if a.stock.stat().st_size!=7139209 or a.output.suffix.lower()!='.dat' or a.output.name==a.stock.name:
            raise ValueError('Invalid input/output')
        out,report=build(a.stock.read_bytes())
        with a.output.open('xb') as f:
            f.write(out)
        print(json.dumps(report,indent=2))
    except (ValueError,OSError) as e:
        p.exit(1,f'Build failed: {e}\n')

if __name__=='__main__':
    main()
