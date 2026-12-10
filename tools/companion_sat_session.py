"""Review, replay, or explicitly supervise one stock USB CI-T RX pass.
No new wire commands, PTT, TX mode, firmware, reconnect or automatic restore.
Local reports distinguish predicted geometry, simulation and operator readback.
"""
import argparse
import datetime as dt
import json
import math
import pathlib
import time
import zipfile
from stock_cit_pass_plan import load_package, stamp, iso
from stock_cit_live_pass import select, SUPPORTED
from stock_cit_session import replay, geometry, supervised, MAX_STANDBY

WIB=dt.timezone(dt.timedelta(hours=7))

def wib(t):
    return dt.datetime.fromtimestamp(t,WIB).isoformat()

def details(data,mode,aos,now):
    p,rows=select(data,mode,aos,now)
    peak=p["max_el_deg"]
    if not isinstance(peak,(int,float)) or not math.isfinite(peak) or not 0<=peak<=90:
        raise ValueError("Invalid peak elevation")
    for point in p["points"]:
        az=point["az_deg"]
        if not isinstance(az,(int,float)) or not math.isfinite(az) or not 0<=az<360:
            raise ValueError("Invalid predicted azimuth")
    start,end=rows[0]["utc"],rows[-1]["utc"]
    return p,{"mode_id":mode,"aos_utc":p["aos_utc"],"los_utc":p["los_utc"],
              "first_utc":iso(start),"last_utc":iso(end),"first_wib":wib(start),
              "last_wib":wib(end),"base_rx_hz":p["rx_hz"],"max_el_deg":peak,
              "min_rx_hz":min(r["target_hz"] for r in rows),
              "max_rx_hz":max(r["target_hz"] for r in rows),
              "remaining_samples":len(rows),"within_standby_limit":0<=start-now<=MAX_STANDBY}

def listing(data,now):
    passes=[]
    for p in data["passes"]:
        if p.get("mode_id") not in SUPPORTED:
            continue
        try:
            _,summary=details(data,p["mode_id"],p["aos_utc"],now)
            passes.append(summary)
        except (ValueError,KeyError,TypeError,OverflowError):
            continue
    return {"schema":"zlink.sat.session.list.v1","radio_io":False,
            "flash_allowed":False,"evaluated_utc":iso(now),
            "valid_until_utc":data["valid_until_utc"],
            "passes":sorted(passes,key=lambda p:stamp(p["first_utc"]))}

def run(data,path,mode,aos,now,*,physical=False,port=None,confirmed=False,
        supervisor=supervised,clock=time.time,standby_emit=None):
    if physical and (not port or not confirmed):
        raise ValueError("Physical session requires explicit port and normal CI-T RX-only confirmation")
    p,plan=details(data,mode,aos,now)
    if physical and not plan["within_standby_limit"]:
        raise ValueError("Selected pass outside 15-minute supervised standby limit")
    result={"schema":"zlink.sat.session.v1","session_kind":"operator_usb" if physical else "simulation",
            "simulation":not physical,"radio_io":False,"usb_opened":False,
            "flash_allowed":False,"tx_control":False,"rf_reception_verified":False,
            "started_utc":iso(now),"package_valid_until_utc":data["valid_until_utc"],
            "plan":plan,"samples":[]}
    if not physical:
        out=replay(data,mode,aos,now)
        result["samples"]=out.pop("snapshots")
        result["summary"]=out
    else:
        def opened():
            result["usb_opened"]=True
            # Port open is not evidence a command was sent or answered.
        def sample(row):
            if len(result["samples"])>=1801:
                raise ValueError("Session sample bound exceeded")
            t=stamp(row["utc"])
            result["samples"].append(dict(row,**geometry(p,t),offset_hz=row["target_hz"]-plan["base_rx_hz"],
                                          readback_kind="operator_usb",host_received_utc=iso(clock())))
            result["radio_io"]=True
        try:
            result["summary"]=supervisor(path,port,mode,aos,emit=standby_emit,
                                          sample_emit=sample,on_open=opened,expected_data=data)
        except KeyboardInterrupt:
            result["summary"]={"status":"operator_stop","error":None,"retry_sent":False,
                               "check_radio_display":True,"restore_manually_hz":plan["base_rx_hz"]}
        except (ValueError,OSError,TimeoutError,KeyError,TypeError,ImportError,zipfile.BadZipFile) as e:
            result["summary"]={"status":"stopped","error":str(e),"retry_sent":False,
                               "check_radio_display":True,"restore_manually_hz":plan["base_rx_hz"]}
        # An opened port may have sent a read or tune even if no sample was verified.
        if result["usb_opened"]:
            result["radio_io"]=True
    result["finished_utc"]=iso(clock())
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("package",type=pathlib.Path)
    p.add_argument("--mode-id",choices=sorted(SUPPORTED))
    p.add_argument("--aos-utc")
    p.add_argument("--execute",action="store_true")
    p.add_argument("--port")
    p.add_argument("--confirm-normal-cit-rx-only",action="store_true")
    p.add_argument("--output",type=pathlib.Path)
    a=p.parse_args()
    try:
        now=time.time()
        data=load_package(a.package,now)
        if not (a.mode_id or a.aos_utc or a.execute or a.output or a.port or a.confirm_normal_cit_rx_only):
            print(json.dumps(listing(data,now),indent=2,allow_nan=False))
            return 0
        if not a.mode_id or not a.aos_utc or not a.output:
            raise ValueError("Select exact mode/AOS and a new output file")
        if a.execute:
            if not a.port or not a.confirm_normal_cit_rx_only:
                raise ValueError("Confirm normal stock CI-T, single VFO, all automatic TX disabled, no PTT; use TX inhibit if available")
        elif a.port or a.confirm_normal_cit_rx_only:
            raise ValueError("Port/confirmation require --execute; default replay is offline")
        # Reserve report before opening the radio. No previous report overwritten.
        with a.output.open("x",encoding="utf-8") as f:
            try:
                result=run(data,a.package,a.mode_id,a.aos_utc,now,physical=a.execute,
                           port=a.port,confirmed=a.confirm_normal_cit_rx_only,
                           standby_emit=lambda r:print(json.dumps(r),flush=True))
                json.dump(result,f,indent=2,allow_nan=False)
                f.write("\n")
            except BaseException:
                f.close()
                a.output.unlink(missing_ok=True)
                raise
        print(json.dumps({"output":str(a.output),"session_kind":result["session_kind"],
                          "usb_opened":result["usb_opened"],"summary":result["summary"]},indent=2))
        return 0 if result["summary"]["status"]=="complete" else 1
    except (ValueError,OSError,TimeoutError,KeyError,TypeError,zipfile.BadZipFile) as e:
        p.exit(1,f"Session rejected: {e}; no automatic retry\n")

if __name__=="__main__":
    raise SystemExit(main())
