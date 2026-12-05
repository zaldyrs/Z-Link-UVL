"""Download and verify the latest Z-Link satellite package; no serial/BLE access."""
import argparse, datetime as dt, hashlib, json, pathlib, struct, time, urllib.request, zlib
BASE="https://raw.githubusercontent.com/zaldyrs/Z-Link-UVL/main/sat/data/"
HEADER=struct.Struct("<4sHHQQQiiiHHII")

def fetch(name,limit):
    req=urllib.request.Request(BASE+name,headers={"User-Agent":"Z-Link-UVL/0.1.0","Cache-Control":"no-cache"})
    with urllib.request.urlopen(req,timeout=30) as response: data=response.read(limit+1)
    if len(data)>limit: raise ValueError("file too large")
    return data

def check(data,meta,now):
    if len(data)!=meta["bytes"] or hashlib.sha256(data).hexdigest()!=meta["sha256"]: raise ValueError("SHA-256/size mismatch")
    if len(data)<HEADER.size: raise ValueError("short package")
    magic,version,size,generated,end,valid,lat,lon,alt,min_el,step,count,crc=HEADER.unpack_from(data)
    if (magic,version,size)!=(b"ZSAT",1,HEADER.size): raise ValueError("unsupported format")
    if not generated<=now<valid<=end: raise ValueError("package expired or clock incorrect")
    if not count or not step or zlib.crc32(data[size:])&0xffffffff!=crc: raise ValueError("invalid body")
    return count,valid

def main(out):
    manifest_raw=fetch("manifest.json",100000)
    m=json.loads(manifest_raw)
    name="passes-bogor.zsat"
    pred=m["prediction"]
    if pred["profile"]!="bogor-city" or pred["factory_tyt_upload_supported"] is not False: raise ValueError("unexpected profile")
    data=fetch(name,16000000)
    count,expiry=check(data,m["files"][name],int(time.time()))
    out.mkdir(parents=True,exist_ok=True)
    tmp=out/(name+".tmp"); tmp.write_bytes(data); tmp.replace(out/name)
    tmp=out/"manifest.json.tmp"; tmp.write_bytes(manifest_raw); tmp.replace(out/"manifest.json")
    print("VALID:",count,"passes,",len(data),"bytes; expires",dt.datetime.fromtimestamp(expiry,dt.timezone.utc).isoformat())
    print("Saved:",out/name)
    print("Z-Link native format only. Factory TYT upload is disabled.")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,default=pathlib.Path("sat-cache"));a=p.parse_args();main(a.out)
