"""Offline TSV of selected USB bulk payloads; never opens a serial port.
Input: endpoint address<TAB>hex payload, one transfer per line.
Known normal-mode framing is a candidate for bootloader traffic, not a proven
bootloader decoder. No payloads, device IDs, serials, filenames or hashes output.
"""
import argparse, collections, json, pathlib, re, unittest
from read_normal_identity import decode_data, encode_data

MAX_INPUT=4*1024*1024
MAX_FRAME=4096
KNOWN={0xe0,0xe1,0xc0,0xc1,0x9c,0x0c,0x1c,0x2c,0x3c,0xe8,0x4c}
HEADER=re.compile(rb'\xfe{2,}(?:\xee\xef|\xef\xee)')
def audit(rows):
    streams={};events=[];stats=collections.Counter();total=0
    def collect(ep,chunk):
        buf=streams.get(ep,b'')+chunk
        while buf:
            m=HEADER.search(buf)
            if not m:
                # Keep at most 2 FE and partial direction header across USB transfers.
                keep=next((n for n in range(min(3,len(buf)),0,-1) if buf[-n:] in (b'\xfe',b'\xfe\xfe',b'\xfe\xfe\xee',b'\xfe\xfe\xef')),0)
                stats["unframed_bytes"]+=len(buf)-keep
                buf=buf[-keep:] if keep else b''
                break
            stats["unframed_bytes"]+=m.start()
            buf=buf[m.start():];header_end=m.end()-m.start()
            end=buf.find(b'\xfd',header_end)
            if end<0:
                if len(buf)>MAX_FRAME:
                    stats["oversize_or_incomplete"]+=1;buf=b''
                break
            wire=buf[:end+1];buf=buf[end+1:]
            if len(wire)>MAX_FRAME or len(wire)<header_end+3:
                stats["invalid_frames"]+=1;continue
            op=wire[header_end]
            try:body=decode_data(wire[header_end+1:-1])
            except ValueError:
                stats["invalid_frames"]+=1;continue
            if not body or sum(body)&255:
                stats["checksum_fail"]+=1;continue
            outbound=wire[header_end-2:header_end]==b'\xee\xef'
            if outbound==bool(ep&0x80):
                stats["direction_mismatch"]+=1;continue
            stats["valid_envelope_frames"]+=1
            if len(events)<256:
                events.append({"direction":"host_to_radio" if outbound else "radio_to_host",
                               "opcode":f"{op:02X}" if op in KNOWN else "other",
                               "payload_bytes":len(body)-1,"wire_bytes":len(wire),"checksum":"PASS"})
            else:stats["unlisted_frames"]+=1
        streams[ep]=buf
    for line in rows:
        total+=len(line)
        if total>MAX_INPUT:raise ValueError("Trace exceeds local analysis limit")
        if not line.strip():continue
        parts=line.strip().split('\t')
        if len(parts)!=2:raise ValueError("Expected two TSV fields")
        ep_s,data=parts
        if not re.fullmatch(r'(?:0x)?[0-9a-fA-F]{1,2}',ep_s):raise ValueError("Invalid endpoint")
        ep=int(ep_s,16)
        if ep&0x70 or not ep&0x0f:raise ValueError("Not a non-control endpoint")
        data=data.replace(':','')
        if len(data)>MAX_INPUT or len(data)%2 or not re.fullmatch(r'[0-9a-fA-F]+',data):raise ValueError("Invalid hex payload")
        collect(ep,bytes.fromhex(data))
    stats["trailing_bytes"]=sum(map(len,streams.values()))
    return {"scope":"candidate envelopes only; not a verified bootloader session",
            "counts":dict(stats),"frames":events,"raw_payloads":"omitted","flash_allowed":False}
class Tests(unittest.TestCase):
    def test_split_and_privacy(self):
        def packet(op,data,rx=False):
            return (b'\xfe\xfe\xef\xee' if rx else b'\xfe\xfe\xee\xef')+bytes([op])+encode_data(data+bytes([-sum(data)&255]))+b'\xfd'
        q=packet(0xc0,b'\x00');r=packet(0x0c,b'PRIVATE_UID',True)
        out=audit(['01\t'+q[:3].hex(),'01\t'+q[3:].hex(),'81\t'+r.hex()])
        self.assertEqual([x["opcode"] for x in out["frames"]],["C0","0C"])
        self.assertNotIn("PRIVATE",json.dumps(out));self.assertFalse(out["flash_allowed"])
        self.assertEqual(audit(['81\t'+q.hex()])["counts"]["direction_mismatch"],1)
        q=bytearray(q);q[-2]^=1
        self.assertEqual(audit(['01\t'+q.hex()])["counts"]["checksum_fail"],1)
    def test_input(self):
        for bad in ('01\txyz','00\tab','01\tab\textra'):
            with self.assertRaises(ValueError):audit([bad])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("trace",nargs="?",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    elif a.trace:
        if a.trace.stat().st_size>MAX_INPUT:p.error("Trace exceeds local analysis limit")
        with a.trace.open(encoding="ascii") as f:print(json.dumps(audit(f),indent=2))
    else:p.error("Supply offline TSV or --test")
