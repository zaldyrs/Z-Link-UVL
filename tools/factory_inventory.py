"""Inspect manufacturer archives without executing or distributing their contents."""
import argparse, hashlib, io, json, pathlib, re, subprocess, tempfile, unittest, zipfile
LIMIT=100*1024*1024
ARCHIVE_LIMIT=512*1024*1024
TARGET="3.09.21"
def normalize(s):
    if not re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{1,2}",s): return None
    return ".".join([str(int(s.split(".")[0]))]+[x.zfill(2) for x in s.split(".")[1:]])
def fir(raw):
    tag=raw[0x18:0x20].decode("ascii",errors="replace").strip(" \x00")
    version=normalize(tag)
    length=int.from_bytes(raw[0x14:0x18],"little")
    return {"version":version,"header_tag":tag,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"length_delta":len(raw)-length,"matches_installed_version":version==TARGET,"layout_matches_july":len(raw)-length==2064,"recovery_verified":False}
def listing_7z(path):
    p=subprocess.run(["7z","l","-slt","-ba",str(path)],capture_output=True,timeout=40,check=True)
    rows=[]
    for block in p.stdout.decode("utf8",errors="replace").split("\n\n"):
        fields=dict(x.split(" = ",1) for x in block.splitlines() if " = " in x)
        if "Path" in fields and fields.get("Folder")!="+" and "Size" in fields:
            rows.append((fields["Path"],int(fields["Size"])))
    return rows
def member_7z(path,name,size):
    if size>LIMIT: raise ValueError("oversize member")
    # Exact archive member, stream only: no extraction to a filesystem path.
    with tempfile.TemporaryFile() as out:
        p=subprocess.run(["7z","x","-so","-spd","-y",str(path),"--",name],stdout=out,stderr=subprocess.PIPE,timeout=60,check=True)
        if out.tell()!=size: raise ValueError("member size mismatch")
        out.seek(0);return out.read(LIMIT+1)
def filehash(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def inspect(path,depth=0):
    if depth>3 or path.stat().st_size>ARCHIVE_LIMIT: raise ValueError("archive bounds exceeded")
    result=[]
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            if len(z.infolist())>5000: raise ValueError("too many archive entries")
            for item in z.infolist():
                if item.is_dir():continue
                name=item.filename; ext=pathlib.PurePosixPath(name).suffix.lower()
                row={"member":name,"bytes":item.file_size}
                if ext in (".fir",".rar",".zip",".7z") and item.file_size<=LIMIT:
                    with z.open(item) as f: raw=f.read(LIMIT+1)
                    if len(raw)!=item.file_size:raise ValueError("member size mismatch")
                    if ext==".fir":row["firmware"]=fir(raw)
                    else:
                        with tempfile.TemporaryDirectory() as d:
                            p=pathlib.Path(d)/("nested"+ext);p.write_bytes(raw);row["children"]=inspect(p,depth+1)
                result.append(row)
    else:
        rows=listing_7z(path)
        if len(rows)>5000:raise ValueError("too many entries")
        for name,size in rows:
            row={"member":name,"bytes":size};ext=pathlib.PurePosixPath(name).suffix.lower()
            if ext in (".fir",".rar",".zip",".7z") and size<=LIMIT:
                raw=member_7z(path,name,size)
                if ext==".fir":row["firmware"]=fir(raw)
                else:
                    with tempfile.TemporaryDirectory() as d:
                        p=pathlib.Path(d)/("nested"+ext);p.write_bytes(raw);row["children"]=inspect(p,depth+1)
            result.append(row)
    return result
class Test(unittest.TestCase):
    def test_fir(self):
        b=bytearray(4096);b[0x14:0x18]=(4096-2064).to_bytes(4,"little");b[0x18:0x20]=b"3.09.21 "
        self.assertTrue(fir(b)["matches_installed_version"]);self.assertFalse(fir(b)["recovery_verified"])
    def test_nested(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"test.zip"
            nested=io.BytesIO()
            with zipfile.ZipFile(nested,"w") as z:z.writestr("../sample.Fir",b"\0"*4096)
            with zipfile.ZipFile(p,"w") as z:z.writestr("nested.zip",nested.getvalue())
            self.assertIn("firmware",inspect(p)[0]["children"][0])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archives",nargs="*",type=pathlib.Path);p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test: unittest.main(argv=["test"])
    else:
        for path in a.archives:
            print(json.dumps({"archive":path.name,"sha256":filehash(path),"members":inspect(path)},indent=2))
