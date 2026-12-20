"""Receive-only AX.25 UI, unambiguous normal, compressed and Mic-E positions."""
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

def base91(raw):
    if len(raw)!=4 or any(not 33<=x<=123 for x in raw):
        raise ValueError("Invalid Base91 coordinate")
    value=0
    for x in raw:
        value=value*91+x-33
    return value

def compressed(raw):
    if len(raw)<13:
        raise ValueError("Short compressed position")
    if not re.fullmatch(rb"[/\\A-Za-j]",raw[:1]):
        raise Unsupported("Unsupported compressed symbol table")
    if not 33<=raw[9]<=126:
        raise ValueError("Invalid compressed symbol")
    # csT extension can be unused (space); otherwise check its alphabet.
    if raw[10]!=32 and not (33<=raw[10]<=123 and 33<=raw[11]<=123 and 33<=raw[12]<=96):
        raise Unsupported("Unsupported compressed extension")
    if raw[10]==32 and not (32<=raw[11]<=123 and 32<=raw[12]<=96):
        raise Unsupported("Unsupported compressed extension")
    lat=90-base91(raw[1:5])/380926
    lon=-180+base91(raw[5:9])/190463
    if not -90<=lat<=90 or not -180<=lon<=180:
        raise ValueError("Compressed coordinate out of range")
    return lat,lon

def mic_e(destination,info):
    # Destination is six shifted AX.25 characters; flags embedded in digits.
    # Reject ambiguity rather than supply a falsely precise coordinate.
    if len(destination)!=6 or len(info)<9:
        raise ValueError("Short Mic-E position")
    digits=[]
    for i,c in enumerate(destination):
        if c in "KLZ":
            raise Unsupported("Ambiguous Mic-E position")
        if "0"<=c<="9":
            digits.append(ord(c)-48)
        elif "P"<=c<="Y":
            digits.append(ord(c)-80)
        elif i<3 and "A"<=c<="J":
            digits.append(ord(c)-65)
        else:
            raise Unsupported("Unsupported Mic-E destination digit")
    latdeg=digits[0]*10+digits[1]
    latmin=digits[2]*10+digits[3]+(digits[4]*10+digits[5])/100
    if latdeg>90 or latmin>=60 or (latdeg==90 and latmin):
        raise ValueError("Mic-E latitude out of range")
    if not (38<=info[1]<=127 and 38<=info[2]<=97 and 28<=info[3]<=127):
        raise ValueError("Invalid Mic-E longitude bytes")
    if any(not 28<=x<=127 for x in info[4:7]) or not 33<=info[7]<=126 or not re.fullmatch(rb"[/\\0-9A-Z]",info[8:9]):
        raise Unsupported("Unsupported Mic-E extension or symbol")
    deg=info[1]-28+(100 if destination[4]>="P" else 0)
    if 180<=deg<=189:
        deg-=80
    elif 190<=deg<=199:
        deg-=190
    minutes=info[2]-28
    if minutes>=60:
        minutes-=60
    minutes+=(info[3]-28)/100
    if not 0<=deg<=179 or not 0<=minutes<60:
        raise ValueError("Mic-E longitude out of range")
    lat=(latdeg+latmin/60)*(1 if destination[3]>="P" else -1)
    lon=(deg+minutes/60)*(-1 if destination[5]>="P" else 1)
    return lat,lon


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
    if info[:1] in (b"\x60",b"\x27"):
        destination=bytes(x>>1 for x in frame[:6]).decode("ascii")
        lat,lon=mic_e(destination,info)
    elif info[:1] in (b"!",b"="):
        if info[1:2] and 48<=info[1]<=57:
            if len(info)<20:
                raise ValueError("Short position")
            field=info[1:20].decode("ascii")
            if not re.fullmatch(r"[/\\0-9A-Z]",field[8]) or not 33<=ord(field[18])<=126:
                raise Unsupported("Unsupported symbol")
            lat=coordinate(field[:8],2,"N","S")
            lon=coordinate(field[9:18],3,"E","W")
        else:
            lat,lon=compressed(info[1:])
    else:
        raise Unsupported("Unsupported APRS data type")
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
