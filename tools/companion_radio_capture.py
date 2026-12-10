"""Capture a bounded read-only frequency report for the Z-Link companion.
Default invocation requires explicit --demo or confirmed physical USB operation.
No mode, tuning, PTT, BLE, firmware, arbitrary commands, retries or web server.
"""
import argparse
import datetime as dt
import json
import math
import time
from pathlib import Path
from stock_cit_monitor import run, monitor

SCHEMA = "zlink.radio.readback.v1"

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def report(count, interval, demo=False, port=None, runner=run):
    if not isinstance(count, int) or not 1 <= count <= 120 or not math.isfinite(interval) or not .5 <= interval <= 5:
        raise ValueError("Expected 1..120 samples and 0.5..5 second interval")
    started = utc()
    rows = []
    def emit(row):
        rows.append({**row, "utc": utc()})
    if demo:
        summary = monitor(None, count, interval, emit=emit,
                          reader=lambda _, command: {"frequency_hz": 433525000},
                          sleep=lambda _: None)
    else:
        if not port:
            raise ValueError("Specify the observed normal CI-T port")
        summary = runner(port, count, interval, emit=emit)
    return {"schema": SCHEMA, "target": "TYT UVL-15W",
            "source": "simulation" if demo else "operator_usb_capture",
            "simulation": demo, "radio_io": not demo,
            "flash_allowed": False, "tx_control": False,
            "started_utc": started, "finished_utc": utc(),
            "nominal_interval_s": interval, "samples": rows, "summary": summary}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--port", help="Observed USB serial port, e.g. COM13")
    p.add_argument("--confirm-normal-cit", action="store_true")
    p.add_argument("--confirm-auto-tx-disabled", action="store_true",
                   help="Confirm single VFO, normal CI-T, all automatic transmission disabled; do not press PTT")
    p.add_argument("--count", type=int, default=10, choices=range(1, 121), metavar="1..120")
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    if a.port and not (a.confirm_normal_cit and a.confirm_auto_tx_disabled):
        p.error("Confirm normal CI-T and automatic TX disabled before opening the port")
    if not math.isfinite(a.interval) or not .5 <= a.interval <= 5:
        p.error("Interval must be 0.5..5 seconds")
    # Reserve new output path before radio I/O, never overwrite an earlier capture.
    try:
        with a.output.open("x", encoding="utf-8") as f:
            try:
                result = report(a.count, a.interval, a.demo, a.port)
                json.dump(result, f, indent=2, allow_nan=False)
                f.write("\n")
            except BaseException:
                f.close()
                a.output.unlink(missing_ok=True)
                raise
    except (OSError, ValueError, TimeoutError, ImportError) as exc:
        p.exit(1, f"Capture stopped: {exc}; no retry.\n")
    print(json.dumps({"output": str(a.output), "source": result["source"],
                      "received": len(result["samples"]), "complete": result["summary"]["complete"]}))
    return 0 if result["summary"]["complete"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
