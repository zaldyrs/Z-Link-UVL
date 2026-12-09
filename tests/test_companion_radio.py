import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from companion_radio_capture import report
from stock_cit_monitor import monitor
class Tests(unittest.TestCase):
    def test_demo(self):
        r=report(2,1,demo=True,runner=lambda *a,**k:self.fail("radio access"))
        self.assertTrue(r["simulation"])
        self.assertFalse(r["radio_io"])
        self.assertEqual(len(r["samples"]),2)
    def test_stop(self):
        commands=[]
        def reader(s,c):
            commands.append(c)
            raise TimeoutError("no readback")
        def runner(port,count,interval,emit):
            self.assertEqual(port,"MOCK")
            return monitor(None,count,interval,emit=emit,reader=reader,sleep=lambda _:None)
        r=report(10,1,port="MOCK",runner=runner)
        self.assertEqual(commands,[3])
        self.assertFalse(r["summary"]["complete"])
        self.assertFalse(r["summary"]["retry_sent"])
        self.assertEqual(r["samples"],[])
    def test_bounds(self):
        for n,i in [(0,1),(121,1),(1,float("nan"))]:
            with self.assertRaises(ValueError):
                report(n,i,demo=True)
if __name__=="__main__":unittest.main()
