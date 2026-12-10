"""Build a single-label stock language resource candidate, never flash it."""
import argparse
import hashlib
import json
import pathlib
import re
import struct
import zlib

BASE = 0x740000
SIZE = 187840
STOCK_SHA = '9d5f52f2b8514caaa1c84f8027878c78e253f71aeb9fafe1818c43101358d40c'


def decode(raw):
    lines = raw.splitlines(keepends=True)
    if len(lines) != SIZE // 32:
        raise ValueError('Unexpected record count')
    data = bytearray()
    for i, line in enumerate(lines):
        if not re.fullmatch(rb'[0-9A-F]{76}\n', line):
            raise ValueError('Unexpected DAT record format')
        if int(line[:8], 16) != BASE + i * 32 or line[8:12] != b'0020':
            raise ValueError('Unexpected DAT address or length')
        data.extend(bytes.fromhex(line[12:76].decode('ascii')))
    return data


def encode(data):
    return b''.join(f'{BASE+i:08X}0020'.encode() + data[i:i+32].hex().upper().encode() + b'\n'
                    for i in range(0, len(data), 32))


def inspect(data):
    if len(data) != SIZE or data[:4] != b'LNGP':
        raise ValueError('Wrong resource')
    if struct.unpack_from('<HHIIII', data, 4) != (2, 5, 424, 64, 3456, SIZE):
        raise ValueError('Wrong language header')
    if struct.unpack_from('<I', data, 24)[0] != zlib.crc32(data[64:]):
        raise ValueError('CRC mismatch')
    if data[32:44] != hashlib.sha1(data[3456:]).digest()[:12]:
        raise ValueError('Text digest mismatch')
    cursor = 3456
    for i in range(424):
        count, width, offset = struct.unpack_from('<HHI', data, 64+8*i)
        if not count or not width or offset != cursor:
            raise ValueError('Unexpected group layout')
        cursor += count*width*5
        if cursor > SIZE:
            raise ValueError('Group overflow')
    if data[cursor:] != b'\xff'*24:
        raise ValueError('Unexpected padding')
    count, width, offset = struct.unpack_from('<HHI', data, 64+8*4)
    if (count, width, offset) != (9, 32, 3906):
        raise ValueError('Unexpected main menu group')
    return offset + (2*count+8)*width, width


def build(raw):
    if hashlib.sha256(raw).hexdigest() != STOCK_SHA:
        raise ValueError('Not exact stock Language 1.01.20.DAT')
    old = decode(raw)
    if encode(old) != raw:
        raise ValueError('Stock round-trip mismatch')
    pos, width = inspect(old)
    if old[pos:pos+width] != b'Radio INFO'.ljust(width, b'\0'):
        raise ValueError('Unexpected source label')
    new = old.copy()
    new[pos:pos+width] = b'Z-Link INFO'.ljust(width, b'\0')
    struct.pack_into('<I', new, 24, zlib.crc32(new[64:]))
    new[32:44] = hashlib.sha1(new[3456:]).digest()[:12]
    inspect(new)
    changed = [i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    if not all(24<=i<28 or 32<=i<44 or pos<=i<pos+width for i in changed):
        raise ValueError('Unexpected changed bytes')
    out = encode(new)
    if decode(out) != new or len(out)!=len(raw):
        raise ValueError('Candidate round-trip mismatch')
    return out, {'stock_sha256':STOCK_SHA,'candidate_sha256':hashlib.sha256(out).hexdigest(),
                 'label_before':'Radio INFO','label_after':'Z-Link INFO',
                 'encoded_address':hex(BASE+pos),'decoded_changed_bytes':len(changed),
                 'changed_records':len({i//32 for i in changed}), 'record_addresses_unchanged':True,
                 'resource_integrity_fields_match':True,'mcu_firmware_modified':False,
                 'radio_io':False,'physical_acceptance_verified':False,'flash_allowed':False,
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
