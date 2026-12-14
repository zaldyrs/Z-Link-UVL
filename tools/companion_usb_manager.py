"""Local bounded USB readback session; reuses stock CI-T command 03."""
import datetime as dt
import math
import statistics
import time
from threading import Event
from stock_cit_read import read_one

VID, PID = 0x2E3C, 0x9900


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def candidates(ports):
    return sorted({p.device for p in ports if p.vid == VID and p.pid == PID})


def list_usb():
    from serial.tools import list_ports
    return candidates(list_ports.comports())


def open_usb(port):
    import serial
    from serial.tools import list_ports
    matches = [p for p in list_ports.comports()
               if p.device.upper() == port.upper() and p.vid == VID and p.pid == PID]
    if len(matches) != 1:
        raise ValueError("Expected exactly one matching TYT USB serial interface")
    # Normal stock mode must be verified by the operator, not inferred from VID/PID.
    s = serial.Serial(port=None, baudrate=115200, timeout=.1, write_timeout=1,
                      rtscts=False, dsrdtr=False)
    s.dtr = False
    s.rts = False
    s.port = matches[0].device
    return s


def session(port, count, interval, *, confirmed=False, demo=False, stop=None,
            emit=lambda event: None, opener=open_usb, reader=read_one,
            clock=time.monotonic):
    if type(count) is not int or not 1 <= count <= 120 or not math.isfinite(interval) or not .5 <= interval <= 5:
        raise ValueError("Use 1..120 samples and 0.5..5 seconds")
    if not demo and (not confirmed or not isinstance(port, str) or not port.strip()):
        raise ValueError("Physical USB requires port and explicit operator confirmation")
    stop = stop if stop is not None else Event()
    started = utc()
    rows, error = [], None
    def poll(s):
        nonlocal error
        for i in range(count):
            if stop.is_set():
                error = "Stopped by operator"
                break
            begin = clock()
            try:
                hz = 433525000 if demo else reader(s, 3)["frequency_hz"]
                if type(hz) is not int or not 1 <= hz <= 999999999:
                    raise ValueError("Invalid frequency readback")
            except (OSError, ValueError, TimeoutError, KeyError) as exc:
                error = str(exc) or type(exc).__name__
                break
            row = {"sample": i+1, "frequency_hz": hz,
                   "response_ms": round(max(0, (clock()-begin)*1000), 1), "utc": utc()}
            rows.append(row)
            emit({"state": "simulation" if demo else "reading", "sample": dict(row)})
            if i+1 < count and stop.wait(max(0, interval-(clock()-begin))):
                error = "Stopped by operator"
                break
    if stop.is_set():
        error = "Stopped before opening"
    else:
        try:
            if demo:
                poll(None)
            else:
                emit({"state": "opening"})
                with opener(port) as s:
                    poll(s)
        except (OSError, ValueError, TimeoutError, ImportError) as exc:
            error = str(exc) or type(exc).__name__
    times = [r["response_ms"] for r in rows]
    summary = {"requested": count, "received": len(rows),
               "complete": len(rows)==count and error is None,
               "frequency_changes": sum(a["frequency_hz"] != b["frequency_hz"] for a,b in zip(rows, rows[1:])),
               "median_response_ms": round(statistics.median(times), 1) if times else None,
               "max_response_ms": max(times) if times else None,
               "error": error, "retry_sent": False}
    return {"schema":"zlink.radio.readback.v1", "target":"TYT UVL-15W",
            "source":"simulation" if demo else "operator_usb_capture",
            "simulation":demo, "radio_io":not demo, "flash_allowed":False,
            "tx_control":False, "started_utc":started, "finished_utc":utc(),
            "nominal_interval_s":interval, "samples":rows, "summary":summary}
