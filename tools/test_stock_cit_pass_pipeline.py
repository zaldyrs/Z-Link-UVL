"""End-to-end offline regression using the archived public 2026-12-08 catalog.
The reference clock is historical by design, never live tracking or radio I/O.
"""
import datetime as dt
import json
import math
import pathlib
import tempfile
import unittest
import observer_sync as sync
import stock_cit_pass_plan as planner
import stock_cit_session as session

FIXTURE = pathlib.Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "cit-20261208"

class TestPipeline(unittest.TestCase):
    def test_archived_catalog(self):
        raw = (FIXTURE / "fm-aprs.json").read_bytes()
        manifest = json.loads((FIXTURE / "manifest.json").read_bytes())
        now = dt.datetime.fromtimestamp(math.ceil(sync.stamp(json.loads(raw)["generated_utc"]).timestamp()), sync.UTC)
        catalog = sync.verify_source(raw, manifest, now)
        observer = sync.profile(None, -6.60, 106.80, 250)
        with tempfile.TemporaryDirectory() as folder:
            obj, path = sync.prepare(catalog, observer, now, 24, 5, pathlib.Path(folder))
            loaded = planner.load_package(path, now.timestamp())
            self.assertEqual(obj, loaded)
            listing = planner.inspect(loaded, now.timestamp())
            self.assertFalse(listing["radio_io"])
            self.assertGreater(listing["eligible_count"], 0)
            uhf = [p for p in listing["passes"] if 400000000 <= p["base_rx_hz"] <= 470000000]
            self.assertTrue(uhf, "Expected UHF pass in archived Bogor snapshot")
            for p in listing["passes"]:
                preview = planner.inspect(loaded, now.timestamp(), p["index"])
                self.assertGreater(preview["samples"], 0)
                self.assertLessEqual(preview["min_rx_hz"], preview["max_rx_hz"])
                self.assertFalse(preview["radio_io"])
                self.assertEqual(preview["step_hz"], 100)
            print(json.dumps({"historical_reference_utc": now.isoformat(),
                              "eligible_passes": len(listing["passes"]),
                              "uhf_passes": len(uhf),
                              "first_uhf_preview": planner.inspect(loaded, now.timestamp(), uhf[0]["index"]),
                              "radio_io": False}, indent=2))
            replay = session.replay(loaded, uhf[0]["mode_id"], uhf[0]["aos_utc"], now.timestamp())
            self.assertEqual(replay["status"], "complete")
            self.assertFalse(replay["radio_io"])
            self.assertEqual(replay["verified_samples"], replay["requested_samples"])
            print(json.dumps({"archived_replay": {k:v for k,v in replay.items() if k!="snapshots"}}, indent=2))
            with self.assertRaises(ValueError):
                planner.load_package(path, planner.stamp(loaded["valid_until_utc"]))

if __name__ == "__main__":
    unittest.main()
