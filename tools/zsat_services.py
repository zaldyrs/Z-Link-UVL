"""ZSRV v1: little-endian sidecar paired to complete ZSAT v1 bytes.
CRC detects accidental mismatch, not authenticity. No radio I/O.
"""
import re,struct,zlib
HEADER=struct.Struct("<4sHHIIIIQ")
RECORD=struct.Struct("<IIIHBB16s")
def inband(v):
    return type(v) is int and (136000000<=v<=174000000 or 400000000<=v<=470000000)
def encode_services(tracking,passes):
    if len(tracking)<56 or tracking[:4]!=b"ZSAT" or struct.unpack_from("<HH",tracking,4)!=(1,56):
        raise ValueError("Invalid tracking header")
    count=struct.unpack_from("<I",tracking,48)[0]
    if not 1<=count<=512 or count!=len(passes):raise ValueError("Pass count mismatch or limit")
    if zlib.crc32(tracking[56:])!=struct.unpack_from("<I",tracking,52)[0]:raise ValueError("Tracking CRC mismatch")
    records=[];at=56
    for p in passes:
        if len(tracking)-at<32:raise ValueError("Truncated pass")
        norad,rx,start,end,_,_,n=struct.unpack_from("<IIQQHHI",tracking,at)
        if n<2 or n>(len(tracking)-at-32)//16:raise ValueError("Truncated samples")
        if (norad,rx,start,end)!=(p["norad"],p["rx_hz"],p["points"][0]["utc"],p["points"][-1]["utc"]):
            raise ValueError("Pass order mismatch")
        tx=p["tx_hz"];mode={"FM":1,"APRS":2}.get(p["mode"])
        name=p["mode_id"]
        tone=p.get("tx_ctcss_hz")
        tone10=0 if tone is None else round(tone*10)
        if not mode or not inband(rx) or not inband(tx) or not re.fullmatch(r"[A-Za-z0-9_-]{1,15}",name):
            raise ValueError("Unsupported service")
        if tone is not None and (not 670<=tone10<=2541 or abs(tone*10-tone10)>1e-6):
            raise ValueError("Invalid CTCSS")
        if mode==2 and tone10:raise ValueError("APRS tone not supported")
        records.append(RECORD.pack(norad,rx,tx,tone10,mode,0,name.encode("ascii")))
        at+=32+16*n
    if at!=len(tracking):raise ValueError("Trailing tracking data")
    body=b"".join(records)
    return HEADER.pack(b"ZSRV",1,HEADER.size,count,len(tracking),zlib.crc32(tracking),zlib.crc32(body),struct.unpack_from("<Q",tracking,24)[0])+body
