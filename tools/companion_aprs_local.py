"""Supervised one-session APRS receiver and loopback read-only Navigator host.
No network control endpoints, application characteristic writes, or auto reconnect.
"""
import argparse
import asyncio
import datetime as dt
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from companion_ble_rx import receive
from aprs_rx_decode import Collector

HOST, PORT = "127.0.0.1", 8766
ORIGIN = f"http://{HOST}:{PORT}"
ROOT = Path(__file__).resolve().parents[1]/"docs"/"companion"
ENDPOINT = "/companion-local/v1/snapshot"
MIME = {".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",
        ".css":"text/css; charset=utf-8",".png":"image/png",".webmanifest":"application/manifest+json"}
STATS = ("notification_chunks","received_bytes","kiss_frames","data_frame_candidates","invalid_frames")
PHASES = ("ready","connecting","receiving","complete","interrupted","error")

class Store:
    def __init__(self,demo):
        self.demo=demo
        self.lock=threading.Lock()
        self.sequence=0
        self.body=b""
        self.publish("ready",[],{})
    def publish(self,phase,positions,stats):
        if phase not in PHASES or len(positions)>1000:
            raise ValueError("Snapshot limit")
        with self.lock:
            self.sequence+=1
            self.body=json.dumps({
                "schema":"zlink.aprs.local.v1","demo":self.demo,
                "phase":phase,"sequence":self.sequence,
                "utc":dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"),
                "protocol_verified":False,"tx_control":False,"flash_allowed":False,
                "stats":{k:stats.get(k,0) for k in STATS},
                "positions":{"schema":"zlink.aprs.positions.v1","demo":self.demo,
                             "own":None,"positions":positions}
            },allow_nan=False,separators=(",",":")).encode("utf-8")
    def snapshot(self):
        with self.lock:
            return self.body

def static_assets():
    # Exact SW shell list, no user-selected file paths, repository listing or JSON files.
    match=re.search(r"const ASSETS=(\[[^\n]+\]);",(ROOT/"sw.js").read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Missing static asset list")
    assets={}
    for name in json.loads(match[1]):
        path=(ROOT/name).resolve()
        if ROOT.resolve() not in path.parents or path.suffix not in MIME:
            raise ValueError("Invalid static asset")
        assets["/companion/"+name]=(MIME[path.suffix],path.read_bytes())
    assets["/companion/"]=assets["/companion/index.html"]
    return assets

def handler(store,assets,host_header):
    origin="http://"+host_header
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(3)
        def log_message(self,*args):
            pass
        def response(self,status,typ="text/plain",body=b""):
            self.send_response(status)
            self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Cross-Origin-Resource-Policy","same-origin")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            if (self.headers.get("Host")!=host_header or
                self.headers.get("Origin") not in (None,origin) or
                self.headers.get("Sec-Fetch-Site") not in (None,"none","same-origin")):
                return self.response(403)
            if self.path==ENDPOINT:
                if self.headers.get("X-ZLink-Local")!="1":
                    return self.response(403)
                return self.response(200,"application/json",store.snapshot())
            if self.path not in assets:
                return self.response(404)
            return self.response(200,*assets[self.path])
        def do_POST(self):
            return self.response(405)
        do_PUT=do_DELETE=do_PATCH=do_OPTIONS=do_HEAD=do_POST
    return Handler

async def physical(store,address,seconds):
    collector=Collector()
    store.publish("connecting",[],{})
    latest={}
    def progress(stats):
        latest.update(stats)
        store.publish("receiving",collector.positions,latest)
    try:
        report=await receive(address,seconds,confirmed=True,collector=collector,progress=progress)
        latest.update(report)
        store.publish("complete" if report["end_reason"]=="duration_complete" else "interrupted",
                      collector.positions,latest)
        return report
    except BaseException:
        store.publish("error",collector.positions,latest)
        raise

async def demonstration(store,seconds):
    # Explicit simulated data; never instantiate BLE or serial.
    points=[]
    for i in range(seconds):
        if i%3==0:
            points.append({"callsign":"DEMO1-2","lat":-6.6+i*.0001,
                           "lon":106.8,"utc":dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"),
                           "source":"demo"})
            store.publish("receiving",points,{"notification_chunks":len(points),"received_bytes":0,
                          "kiss_frames":0,"data_frame_candidates":0,"invalid_frames":0})
        await asyncio.sleep(1)
    store.publish("complete",points,{"notification_chunks":len(points)})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--demo",action="store_true")
    modes.add_argument("--address")
    p.add_argument("--seconds",type=int,default=60)
    p.add_argument("--confirm-normal-rx",action="store_true")
    a=p.parse_args()
    if not 5<=a.seconds<=180:
        p.error("Use 5..180 seconds")
    if not a.demo and (not a.confirm_normal_rx or not re.fullmatch(r"[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}",a.address)):
        p.error("Confirm actual TYT BLE address, normal KISS RX and auto TX disabled")
    store=Store(a.demo)
    server=HTTPServer((HOST,PORT),handler(store,static_assets(),f"{HOST}:{PORT}"))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        print(f"Open {ORIGIN}/companion/aprs.html#settings-screen and select Local receiver feed.",flush=True)
        input("Press Enter to begin one bounded session; Ctrl+C cancels. ")
        if a.demo:
            asyncio.run(demonstration(store,a.seconds))
        else:
            report=asyncio.run(physical(store,a.address,a.seconds))
            print(json.dumps(report,indent=2))
        print("Capture closed; last snapshot remains in memory. Ctrl+C or Enter closes the local host.",flush=True)
        input()
    except (KeyboardInterrupt,EOFError):
        pass
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

if __name__=="__main__":
    main()
