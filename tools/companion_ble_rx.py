"""Bounded, notification-only TYT BLE KISS candidate diagnostic.
Subscribing changes the BLE notification configuration. No application
characteristic data writes, KISS commands, pairing request or radio TX control.
No raw received packet contents or Bluetooth address in report.
"""
import argparse
import asyncio
import json
import re
from pathlib import Path
import unittest
from aprs_rx_decode import Collector

SERVICE = "00000001-ba2a-46c9-ae49-01b0961f68bb"
NOTIFY = "00000003-ba2a-46c9-ae49-01b0961f68bb"
WRITE = "00000002-ba2a-46c9-ae49-01b0961f68bb"
MAX_BYTES = 65536

class Kiss:
    def __init__(self, on_data=None):
        self.on_data = on_data
        self.active = False
        self.escaped = False
        self.bad = False
        self.frame = bytearray()
        self.frames = self.data_candidates = self.other = self.invalid = 0

    def feed(self, chunk):
        for x in chunk:
            if x == 0xc0:
                if self.active:
                    if self.bad or self.escaped:
                        self.invalid += 1
                    elif self.frame:
                        self.frames += 1
                        if self.frame[0] & 15 == 0 and len(self.frame) > 1:
                            self.data_candidates += 1
                            if self.on_data is not None:
                                self.on_data(bytes(self.frame[1:]))
                        else:
                            self.other += 1
                self.active, self.escaped, self.bad = True, False, False
                self.frame.clear()
                continue
            if not self.active or self.bad:
                continue
            if self.escaped:
                self.escaped = False
                if x not in (0xdc, 0xdd):
                    self.bad = True
                    continue
                x = 0xc0 if x == 0xdc else 0xdb
            elif x == 0xdb:
                self.escaped = True
                continue
            if len(self.frame) >= 2048:
                self.bad = True
                continue
            self.frame.append(x)

    def stats(self):
        return {"kiss_frames": self.frames, "data_frame_candidates": self.data_candidates,
                "other_frames": self.other, "invalid_frames": self.invalid,
                "unfinished_frame": bool(self.frame or self.bad or self.escaped)}

async def receive(address, seconds, *, confirmed=False, factory=None, collector=None, progress=None):
    if not confirmed or not re.fullmatch(r"[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}", address):
        raise ValueError("Confirm selected TYT device and supply its current Windows BLE address")
    if type(seconds) is not int or not 5 <= seconds <= 180:
        raise ValueError("Use 5–180 seconds")
    if factory is None:
        from bleak import BleakClient
        factory = BleakClient
    parser = Kiss(collector)
    chunks = total = 0
    stop = asyncio.Event()
    reason = "duration_complete"
    observing = True
    loop = asyncio.get_running_loop()
    def disconnected(_):
        nonlocal reason
        if observing and not stop.is_set():
            reason = "disconnected"
            stop.set()
    def publish():
        if progress is not None:
            progress({"notification_chunks":chunks,"received_bytes":total,**parser.stats()})
    def notified(_, payload):
        nonlocal chunks, total, reason
        if not observing or stop.is_set():
            return
        if total + len(payload) > MAX_BYTES or chunks >= 4096:
            reason = "capture_limit"
            stop.set()
            return
        chunks += 1
        total += len(payload)
        parser.feed(payload)
        publish()
    async with factory(address, timeout=15, disconnected_callback=disconnected) as client:
        service = client.services.get_service(SERVICE)
        if service is None:
            raise ValueError("Expected KISS candidate service absent")
        rx = service.get_characteristic(NOTIFY)
        tx = service.get_characteristic(WRITE)
        if rx is None or "notify" not in rx.properties or tx is None or not ({"write","write-without-response"} & set(tx.properties)):
            raise ValueError("Observed service properties do not match; stopped")
        await asyncio.wait_for(client.start_notify(rx, notified), timeout=10)
        started = loop.time()
        publish()
        try:
            try:
                await asyncio.wait_for(stop.wait(), timeout=seconds)
            except asyncio.TimeoutError:
                pass
        finally:
            elapsed = round(loop.time()-started, 3)
            connected_at_end = bool(client.is_connected)
            if not connected_at_end and reason == "duration_complete":
                reason = "disconnected"
            # Freeze observation outcome before local unsubscribe/disconnect callbacks.
            observing = False
            if connected_at_end:
                await asyncio.wait_for(client.stop_notify(rx), timeout=10)
    return {"schema":"zlink.ble.kiss_observation.v1","service_uuid":SERVICE,
            "notify_uuid":NOTIFY,"seconds_requested":seconds,
            "diagnostic_version":"0.2.67","subscription_completed":True,
            "observed_seconds":elapsed,"connected_at_observation_end":connected_at_end,
            "notification_chunks":chunks,"received_bytes":total,"end_reason":reason,
            "application_writes":0,"tx_control":False,"flash_allowed":False,
            "simulation":False,"protocol_verified":False, **parser.stats()}

class Tests(unittest.TestCase):
    def test_split_and_escape(self):
        p=Kiss()
        p.feed(b"\x99\xc0\x00\x01\xdb")
        p.feed(b"\xdc\x02\xc0\xc0\x06\x01\xc0")
        self.assertEqual((p.frames,p.data_candidates,p.other,p.invalid),(2,1,1,0))
    def test_invalid_and_bound(self):
        p=Kiss()
        p.feed(b"\xc0\x00\xdb\x01\xc0"+b"\x00"*2049+b"\xc0\x00\x01\xc0")
        self.assertEqual((p.invalid,p.data_candidates),(2,1))
    def test_gate(self):
        with self.assertRaises(ValueError):
            asyncio.run(receive("00:00:00:00:00:00",5,factory=lambda *a,**k:self.fail("opened")))
    def test_transport(self):
        from types import SimpleNamespace
        calls=[]
        rx=SimpleNamespace(properties=["notify"])
        tx=SimpleNamespace(properties=["write-without-response"])
        service=SimpleNamespace(get_characteristic=lambda u:{NOTIFY:rx,WRITE:tx}.get(u))
        class Client:
            is_connected=True
            services=SimpleNamespace(get_service=lambda u:service if u==SERVICE else None)
            def __init__(self,*a,**k): self.disconnect=k["disconnected_callback"]
            async def __aenter__(self): calls.append("connect");return self
            async def __aexit__(self,*a):
                calls.append("close")
                self.disconnect(self)
            async def start_notify(self,c,cb):
                self_test.assertIs(c,rx)
                calls.append("subscribe")
                cb(c,b"\xc0\x00\x01\xc0")
                cb(c,b"x"*(MAX_BYTES+1))
            async def stop_notify(self,c): calls.append("unsubscribe")
        self_test=self
        out=asyncio.run(receive("00:00:00:00:00:00",5,confirmed=True,factory=Client))
        self.assertEqual(calls,["connect","subscribe","unsubscribe","close"])
        self.assertEqual(out["data_frame_candidates"],1)
        self.assertEqual(out["end_reason"],"capture_limit")
        self.assertEqual(out["application_writes"],0)

    def test_disconnect_during_observation(self):
        from types import SimpleNamespace
        service=SimpleNamespace(get_characteristic=lambda u:SimpleNamespace(properties=["notify"] if u==NOTIFY else ["write"]))
        class Client:
            is_connected=True
            services=SimpleNamespace(get_service=lambda u:service)
            def __init__(self,*a,**k): self.disconnect=k["disconnected_callback"]
            async def __aenter__(self): return self
            async def __aexit__(self,*a): self.disconnect(self)
            async def start_notify(self,c,cb):
                self.is_connected=False
                self.disconnect(self)
            async def stop_notify(self,c): raise AssertionError("already disconnected")
        out=asyncio.run(receive("00:00:00:00:00:00",5,confirmed=True,factory=Client))
        self.assertEqual(out["end_reason"],"disconnected")
        self.assertFalse(out["connected_at_observation_end"])
        self.assertTrue(out["subscription_completed"])
        self.assertLess(out["observed_seconds"],1)

    def test_normal_timeout_and_cleanup(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        service=SimpleNamespace(get_characteristic=lambda u:SimpleNamespace(properties=["notify"] if u==NOTIFY else ["write"]))
        class Client:
            is_connected=True
            services=SimpleNamespace(get_service=lambda u:service)
            def __init__(self,*a,**k): self.disconnect=k["disconnected_callback"]
            async def __aenter__(self): return self
            async def __aexit__(self,*a):
                self.is_connected=False
                self.disconnect(self)
            async def start_notify(self,c,cb): pass
            async def stop_notify(self,c): pass
        original=asyncio.wait_for
        async def short_wait(awaitable,timeout):
            return await original(awaitable,timeout=.01 if timeout==5 else timeout)
        with patch("asyncio.wait_for",short_wait):
            out=asyncio.run(receive("00:00:00:00:00:00",5,confirmed=True,factory=Client))
        self.assertEqual(out["end_reason"],"duration_complete")
        self.assertTrue(out["connected_at_observation_end"])
        self.assertEqual(out["notification_chunks"],0)
        self.assertFalse(out["protocol_verified"])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    p.add_argument("--address")
    p.add_argument("--seconds",type=int,default=60)
    p.add_argument("--confirm-normal-rx",action="store_true",
                   help="Confirm selected TYT, normal KISS receive mode, automatic TX disabled, no PTT")
    p.add_argument("--output",type=Path,default=Path("ble-rx-report.json"))
    p.add_argument("--positions-output",type=Path,help="Optional local JSON with received callsigns and coordinates")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
        return
    if not a.address or not a.confirm_normal_rx:
        p.error("Select confirmed TYT BLE address and confirm normal receive-only conditions")
    try:
        from contextlib import ExitStack
        created = []
        collector = Collector() if a.positions_output else None
        try:
            with ExitStack() as stack:
                f = stack.enter_context(a.output.open("x",encoding="utf-8"))
                created.append(a.output)
                if a.positions_output:
                    pf = stack.enter_context(a.positions_output.open("x",encoding="utf-8"))
                    created.append(a.positions_output)
                report=asyncio.run(receive(a.address,a.seconds,confirmed=True,collector=collector))
                if collector is not None:
                    report["position_candidates"]=len(collector.positions)
                    report["unsupported_position_frames"]=collector.unsupported
                    report["invalid_ax25_frames"]=collector.invalid
                    report["duplicate_timestamp_positions"]=collector.duplicates
                    report["dropped_positions"]=collector.dropped
                    snapshot=collector.export()
                    snapshot["ble_observation"]=report
                    json.dump(snapshot,pf,indent=2,allow_nan=False)
                    pf.write("\n")
                json.dump(report,f,indent=2,allow_nan=False)
                f.write("\n")
        except BaseException:
            for path in created:
                path.unlink(missing_ok=True)
            raise
        print(json.dumps(report,indent=2))
    except Exception as e:
        p.exit(1,f"BLE observation stopped: {e}; no automatic retry\n")

if __name__=="__main__":
    main()
