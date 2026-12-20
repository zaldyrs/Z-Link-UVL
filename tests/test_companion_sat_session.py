import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from stock_cit_session import Tests as Fixtures
from stock_cit_pass_plan import iso
from companion_sat_session import listing,run

class Tests(unittest.TestCase):
    def setUp(self):
        self.t,self.data,self.p=Fixtures().fixture()
        self.mode="ISS-FM"
        self.aos=self.p["aos_utc"]
    def test_list_replay(self):
        listing_result=listing(self.data,self.t)
        self.assertEqual(len(listing_result["passes"]),1)
        self.assertTrue(listing_result["passes"][0]["first_wib"].endswith("+07:00"))
        r=run(self.data,None,self.mode,self.aos,self.t,supervisor=lambda *a,**k:self.fail("radio accessed"),clock=lambda:self.t)
        self.assertTrue(r["simulation"])
        self.assertFalse(r["radio_io"])
        self.assertFalse(r["rf_reception_verified"])
        self.assertEqual(r["summary"]["status"],"complete")
        self.assertTrue(all(s["readback_kind"]=="simulated" for s in r["samples"]))
    def test_physical_gate(self):
        with self.assertRaises(ValueError):
            run(self.data,None,self.mode,self.aos,self.t,physical=True,supervisor=lambda *a,**k:self.fail("radio accessed"))
    def test_fake_capture(self):
        def fake(path,port,mode,aos,*,emit,sample_emit,on_open,expected_data):
            self.assertEqual(expected_data,self.data)
            on_open()
            sample_emit({"utc":iso(self.t+60),"target_hz":437808800,"verified_hz":437808800,"changed":True})
            return {"status":"stopped","verified_samples":1,"retry_sent":False}
        r=run(self.data,None,self.mode,self.aos,self.t,physical=True,port="MOCK",confirmed=True,supervisor=fake,clock=lambda:self.t+60)
        self.assertTrue(r["usb_opened"])
        self.assertTrue(r["radio_io"])
        self.assertFalse(r["rf_reception_verified"])
        self.assertEqual(r["samples"][0]["offset_hz"],8800)
        self.assertEqual(r["samples"][0]["readback_kind"],"operator_usb")
    def test_preopen_failure(self):
        def reject(*a,**k): raise ValueError("gate")
        r=run(self.data,None,self.mode,self.aos,self.t,physical=True,port="MOCK",confirmed=True,supervisor=reject,clock=lambda:self.t)
        self.assertFalse(r["radio_io"])
        self.assertEqual(r["summary"]["status"],"stopped")
    def test_bad_geometry(self):
        self.p["points"][0]["az_deg"]=float("nan")
        self.assertEqual(listing(self.data,self.t)["passes"],[])
        with self.assertRaises(ValueError):
            run(self.data,None,self.mode,self.aos,self.t)

if __name__=="__main__":
    unittest.main()
