import sys
from pathlib import Path
from types import SimpleNamespace
from threading import Event
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from companion_usb_manager import candidates,session

class Fake:
    def __init__(self):
        self.closed=False
    def __enter__(self): return self
    def __exit__(self,*args): self.closed=True

class Tests(unittest.TestCase):
    def test_enumeration(self):
        self.assertEqual(candidates([SimpleNamespace(device="COM13",vid=0x2e3c,pid=0x9900),SimpleNamespace(device="COM15",vid=0x1a86,pid=0x7523)]),["COM13"])
    def test_gate(self):
        with self.assertRaises(ValueError):
            session("COM13",1,1,opener=lambda p:self.fail("opened"))
        s=Event();s.set()
        out=session("COM13",1,1,confirmed=True,stop=s,opener=lambda p:self.fail("opened"))
        self.assertEqual(out["summary"]["received"],0)
    def test_read_and_close(self):
        f=Fake();calls=[]
        def read(s,c):
            calls.append(c)
            return {"frequency_hz":433525000}
        out=session("MOCK",1,1,confirmed=True,opener=lambda p:f,reader=read)
        self.assertEqual(calls,[3]);self.assertTrue(f.closed);self.assertTrue(out["summary"]["complete"])
    def test_timeout(self):
        f=Fake();calls=[]
        def read(s,c):
            calls.append(c)
            raise TimeoutError("no response")
        out=session("MOCK",20,1,confirmed=True,opener=lambda p:f,reader=read)
        self.assertEqual(calls,[3]);self.assertTrue(f.closed);self.assertFalse(out["summary"]["retry_sent"])
    def test_cancel(self):
        f=Fake();stop=Event()
        def read(s,c):
            stop.set()
            return {"frequency_hz":145500000}
        out=session("MOCK",20,1,confirmed=True,stop=stop,opener=lambda p:f,reader=read)
        self.assertTrue(f.closed);self.assertEqual(out["summary"]["received"],1);self.assertFalse(out["summary"]["complete"])
    def test_demo(self):
        out=session(None,1,1,demo=True,opener=lambda p:self.fail("opened"))
        self.assertFalse(out["radio_io"]);self.assertTrue(out["simulation"])

if __name__=="__main__":unittest.main()
