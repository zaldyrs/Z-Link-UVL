"""Read ZIP central directory and small direct FIR members using HTTPS range requests.
Never execute or persist vendor files. Fail closed if server ignores Range.
"""
import argparse, collections, io, json, re, urllib.request, unittest, zipfile
from factory_inventory import fir

BLOCK=65536
BUDGET=8*1024*1024
MAX_ARCHIVE=512*1024*1024
MAX_FIR=2*1024*1024

class RemoteZip(io.RawIOBase):
    def __init__(self,url,request=None):
        super().__init__()
        self.url=url;self.request=request or self.http_range
        self.pos=0;self.received=0;self.cache=collections.OrderedDict()
        data,total=self.request(0,0)
        if len(data)!=1 or not 22<=total<=MAX_ARCHIVE:raise ValueError("Invalid ZIP size")
        self.size=total;self.received=1
    def http_range(self,a,b):
        if not self.url.startswith("https://"):raise ValueError("HTTPS required")
        req=urllib.request.Request(self.url,headers={"Range":f"bytes={a}-{b}","Accept-Encoding":"identity","User-Agent":"Z-Link-UVL/0.1.6"})
        with urllib.request.urlopen(req,timeout=25) as r:
            if r.status!=206 or not r.geturl().startswith("https://"):raise ValueError("Server does not support verified HTTPS ranges")
            m=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",r.headers.get("Content-Range",""))
            if not m or (int(m[1]),int(m[2]))!=(a,b):raise ValueError("Unexpected Content-Range")
            raw=r.read(b-a+2)
            if len(raw)!=b-a+1:raise ValueError("Incomplete or oversized range")
            return raw,int(m[3])
    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.pos
    def seek(self,off,whence=0):
        pos=off if whence==0 else self.pos+off if whence==1 else self.size+off if whence==2 else -1
        if pos<0:raise ValueError("Invalid seek")
        self.pos=pos;return pos
    def read(self,n=-1):
        n=min(self.size-self.pos,n if n>=0 else self.size-self.pos)
        if n<=0:return b""
        if n>BUDGET:raise ValueError("Read exceeds budget")
        out=bytearray()
        while n:
            a=self.pos//BLOCK*BLOCK;b=min(a+BLOCK,self.size)-1
            if a not in self.cache:
                if self.received+b-a+1>BUDGET:raise ValueError("Range transfer budget exceeded")
                raw,total=self.request(a,b)
                if total!=self.size or len(raw)!=b-a+1:raise ValueError("Archive changed or truncated")
                self.received+=len(raw);self.cache[a]=raw
                if len(self.cache)>32:self.cache.popitem(last=False)
            else:self.cache.move_to_end(a)
            raw=self.cache[a];offset=self.pos-a;k=min(n,len(raw)-offset)
            out+=raw[offset:offset+k];self.pos+=k;n-=k
        return bytes(out)

def inspect_remote(url,request=None):
    with RemoteZip(url,request) as f,zipfile.ZipFile(f) as z:
        rows=[]
        if len(z.infolist())>5000:raise ValueError("Too many entries")
        for i in z.infolist():
            if i.is_dir():continue
            row={"name":i.filename,"bytes":i.file_size,"compressed_bytes":i.compress_size}
            if i.filename.lower().endswith(".fir") and 0<i.file_size<=MAX_FIR and i.compress_size<=MAX_FIR:
                with z.open(i) as member:raw=member.read(MAX_FIR+1)
                if len(raw)!=i.file_size:raise ValueError("FIR size mismatch")
                row["firmware"]=fir(raw)
            rows.append(row)
        return {"archive_bytes":f.size,"downloaded_range_bytes":f.received,"members":rows,"recovery_verified":False}

class Test(unittest.TestCase):
    def test_zip(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr("large_nested.rar",b"x"*3000000)
            b=bytearray(4096);b[0x14:0x18]=(4096-2064).to_bytes(4,"little");b[0x18:0x20]=b"3.09.21 "
            z.writestr("sample.Fir",b)
        blob=buf.getvalue()
        obj=inspect_remote("https://example.invalid/archive.zip",lambda a,b:(blob[a:b+1],len(blob)))
        self.assertEqual(len(obj["members"]),2)
        self.assertTrue(obj["members"][1]["firmware"]["matches_installed_version"])
        self.assertLess(obj["downloaded_range_bytes"],len(blob)//2)
    def test_bad_range(self):
        with self.assertRaises(ValueError):RemoteZip("https://example.invalid",lambda a,b:(b"",1000))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("url",nargs="?");p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    else:print(json.dumps(inspect_remote(a.url),indent=2))
