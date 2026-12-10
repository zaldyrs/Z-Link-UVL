"""V0.2.53: offline readiness report for the stock TYT satellite companion.

No serial access, network, radio commands, firmware or station data upload.
Reuses the existing package validator, pass planner and supervised replay.
WIB is UTC+07:00; pass identities and all controller inputs remain UTC.
"""
import argparse
import datetime as dt
import json
import math
import pathlib
import time
import unittest
import zipfile
from stock_cit_pass_plan import load_package, plan_pass, stamp, iso
from stock_cit_live_pass import select, SUPPORTED
from stock_cit_session import replay

WIB = dt.timezone(dt.timedelta(hours=7))

def local(t):
    return dt.datetime.fromtimestamp(t, WIB).isoformat()

def readiness(data, now):
    generated, expires = stamp(data["generated_utc"]), stamp(data["valid_until_utc"])
    if not generated <= now < expires:
        raise ValueError("Observer package outside validity")
    passes = []
    excluded = 0
    for p in data["passes"]:
        try:
            rows = plan_pass(data, p, now)
            start, end = stamp(p["aos_utc"]), stamp(p["los_utc"])
            peak = p["max_el_deg"]
            if not isinstance(peak, (int, float)) or not math.isfinite(peak) or not 0 <= peak <= 90:
                raise ValueError("Invalid peak elevation")
        except (ValueError, KeyError, TypeError, OverflowError):
            excluded += 1
            continue
        mode, aos = p["mode_id"], p["aos_utc"]
        supported = False
        reason = "Planning only; no verified live controller profile"
        if mode in SUPPORTED:
            try:
                _, rows = select(data, mode, aos, now)
                supported = True
                reason = "Existing supervised RX controller profile; live pass not yet validated"
            except (ValueError, KeyError, TypeError) as exc:
                reason = str(exc)
        freqs = [r["target_hz"] for r in rows]
        passes.append({"mode_id": mode, "mode": p["mode"],
                       "aos_utc": aos, "los_utc": p["los_utc"],
                       "aos_wib": local(start), "los_wib": local(end),
                       "max_el_deg": peak, "base_rx_hz": p["rx_hz"],
                       "min_rx_hz": min(freqs), "max_rx_hz": max(freqs),
                       "samples": len(rows), "rx_controller_profile": supported,
                       "state": "active" if start <= now < end else "upcoming",
                       "reason": reason})
    passes.sort(key=lambda p: (stamp(p["aos_utc"]), p["mode_id"]))
    candidates = [p for p in passes if p["rx_controller_profile"]]
    # Prefer the earliest active or upcoming eligible pass, not the highest peak.
    candidate = candidates[0] if candidates else None
    simulated = None
    if candidate:
        simulated = replay(data, candidate["mode_id"], candidate["aos_utc"], now)
        # Preserve sparse replay snapshots for the offline dashboard.
    return {"schema": "zlink.companion.readiness.v1",
            "target": "TYT UVL-15W HW2.05.00 / stock3.09.21",
            "generated_utc": iso(generated), "valid_until_utc": iso(expires),
            "evaluated_utc": iso(now), "time_display": "WIB (UTC+07:00)",
            "radio_io": False, "flash_allowed": False,
            "live_tracking_verified": False, "ble_control_verified": False,
            "aprs_radio_feed_verified": False, "excluded_passes": excluded,
            "passes": passes, "next_rx_profile": candidate,
            "offline_replay": simulated}

class Tests(unittest.TestCase):
    def fixture(self):
        from stock_cit_session import Tests as SessionTests
        return SessionTests().fixture()
    def test_reuse_and_local_time(self):
        t, d, p = self.fixture()
        out = readiness(d, t)
        self.assertEqual(out["next_rx_profile"]["mode_id"], "ISS-FM")
        self.assertTrue(out["next_rx_profile"]["aos_wib"].endswith("+07:00"))
        self.assertEqual(out["offline_replay"]["status"], "complete")
        self.assertTrue(out["offline_replay"]["simulation"])
        self.assertGreater(len(out["offline_replay"]["snapshots"]), 0)
        self.assertTrue(all(x["readback_kind"] == "simulated" for x in out["offline_replay"]["snapshots"]))
        self.assertFalse(out["radio_io"])
        self.assertFalse(out["flash_allowed"])
        self.assertFalse(out["live_tracking_verified"])
    def test_aprs_planning_only(self):
        t, d, p = self.fixture()
        p["mode_id"] = d["modes"][0]["id"] = "ISS-APRS"
        p["mode"] = d["modes"][0]["mode"] = "APRS"
        d["modes"][0]["baud"] = 1200
        out = readiness(d, t)
        self.assertEqual(len(out["passes"]), 1)
        self.assertFalse(out["passes"][0]["rx_controller_profile"])
        self.assertIsNone(out["next_rx_profile"])
        self.assertIsNone(out["offline_replay"])
    def test_expiry_and_bad_pass(self):
        t, d, p = self.fixture()
        with self.assertRaises(ValueError):
            readiness(d, stamp(d["valid_until_utc"]))
        p["max_el_deg"] = float("nan")
        out = readiness(d, t)
        self.assertEqual(out["excluded_passes"], 1)
        self.assertEqual(out["passes"], [])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("package", nargs="?", type=pathlib.Path)
    p.add_argument("--test", action="store_true")
    a = p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    elif a.package:
        try:
            now = time.time()
            print(json.dumps(readiness(load_package(a.package, now), now), indent=2, allow_nan=False))
        except (OSError, ValueError, KeyError, TypeError, OverflowError, zipfile.BadZipFile) as exc:
            print(json.dumps({"error": str(exc), "radio_io": False, "flash_allowed": False}))
            raise SystemExit(1)
    else:
        p.error("Provide private observer ZIP or --test")
