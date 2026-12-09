"""Receive-only AX.25 UI / unambiguous APRS !/= positions in standard KISS."""
import datetime as dt
import re

class Unsupported(ValueError):
    pass

def address(raw):
    if len(raw)!=7 or any(x&1 for x in raw[:6]) or raw[6]&0x60!=0x60:
        raise ValueError("Malformed AX.25 address")
    name=bytes(x>>1 for x in raw[:6]).decode("ascii").rstrip(" ")
    if not re.fullmatch(r"[A-Z0-9]{1,6}",name):
        raise ValueError("Malformed AX.25 callsign")
    ssid=(raw[6]>>1)&15
    return name+(f"-{ssid}" if ssid else "")

def coordinate(value,digits,positive,negative):
    m=re.fullmatch(rf"(\d{{{digits}}})(\d{{2}}\.\d{{2}})([{positive}{negative}])",value,flags=re.ASCII)
    if m is None:
        raise Unsupported("Unsupported or ambiguous coordinate")
    deg=int(m[1]);minutes=float(m[2]);limit=90 if digits==2 else 180
    if minutes>=60 or deg>limit or (deg==limit and minutes):
        raise ValueError("Position out of range")
    return (deg+minutes/60)*(-1 if m[3]==negative else 1)

def decode(frame,received_utc):
    if not 17<=len(frame)<=328:
        raise ValueError("AX.25 frame size")
    names=[];end=0
    for i in range(10):
        raw=frame[i*7:i*7+7]
        names.append(address(raw))
        if raw[6]&1:
            end=(i+1)*7
            break
    if not end or len(names)<2 or len(frame)<end+3:
        raise ValueError("AX.25 address termination")
    if frame[end:end+2]!=b"\x03\xf0":
        raise Unsupported("Not supported APRS UI/PID")
    info=frame[end+2:]
    if not 1<=len(info)<=256:
        raise ValueError("Information length")
    if info[:1] not in (b"!",b"="):
        raise Unsupported("Unsupported APRS data type")
    if len(info)<20:
        raise ValueError("Short position")
    field=info[1:20].decode("ascii")
    if not re.fullmatch(r"[/\\0-9A-Z]",field[8]) or not 33<=ord(field[18])<=126:
        raise Unsupported("Unsupported symbol")
    lat=coordinate(field[:8],2,"N","S")
    lon=coordinate(field[9:18],3,"E","W")
    when=dt.datetime.fromisoformat(received_utc.replace("Z","+00:00"))
    if when.tzinfo is None:
        raise ValueError("Receive timestamp must have UTC offset")
    return {"callsign":names[1],"lat":lat,"lon":lon,
            "utc":when.astimezone(dt.timezone.utc).isoformat(timespec="milliseconds"),
            "source":"unknown"}

class Collector:
    def __init__(self,clock=lambda:dt.datetime.now(dt.timezone.utc)):
        self.clock=clock
        self.positions=[]
        self.unsupported=self.invalid=self.duplicates=self.dropped=0
        self.seen=set()
    def __call__(self,frame):
        try:
            fix=decode(frame,self.clock().isoformat())
        except Unsupported:
            self.unsupported+=1
            return
        except ValueError:
            self.invalid+=1
            return
        key=(fix["callsign"],fix["utc"])
        if key in self.seen:
            self.duplicates+=1
            return
        if len(self.positions)>=1000:
            self.dropped+=1
            return
        self.seen.add(key)
        self.positions.append(fix)
    def export(self):
        return {"schema":"zlink.aprs.positions.v1","demo":False,"own":None,
                "positions":self.positions}
