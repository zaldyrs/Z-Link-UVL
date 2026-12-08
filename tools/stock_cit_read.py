"""Stock TYT CI-T readback only. No tune, PTT, write, bootloader or retry."""
import argparse
import json
import time
import unittest

def request(command):
    if command not in (3, 4):
        raise ValueError("Only read frequency and mode are supported")
    return bytes((0xfe, 0xfe, 0xa4, 0xe0, command, 0xfd))

def decode_frame(frame, command):
    if frame[:2] != b"\xfe\xfe" or frame[-1:] != b"\xfd":
        return None
    body = frame[2:-1].lstrip(b"\xfe")
    if body[:2] != b"\xe0\xa4":
        return None  # echo or unsolicited traffic
    if body == b"\xe0\xa4\xfa":
        raise ValueError("Radio returned CI-V NG")
    if body[2:3] != bytes((command,)):
        return None
    data = body[3:]
    if command == 3:
        if len(data) != 5 or any(x >> 4 > 9 or x & 15 > 9 for x in data):
            raise ValueError("Unexpected frequency BCD")
        hz = sum(((x >> 4)*10+(x & 15))*100**i for i,x in enumerate(data))
        if not 0 < hz <= 999999999:
            raise ValueError("Frequency out of expected encoding range")
        return {"frequency_hz": hz}
    if len(data) != 2 or data[1] not in (1,2,3):
        raise ValueError("Unexpected mode response data length=%d hex=%s" % (len(data), data[:8].hex(" ")))
    return {"mode_code": data[0], "filter_code": data[1]}

def read_one(serial_port, command):
    serial_port.reset_input_buffer()
    serial_port.write(request(command))
    serial_port.flush()
    buf = bytearray()
    deadline = time.monotonic() + 3
    count = 0
    while time.monotonic() < deadline and count < 512:
        byte = serial_port.read(1)
        if not byte:
            continue
        count += 1
        if byte == b"\xfd":
            buf.extend(byte)
            result = decode_frame(bytes(buf), command)
            if result is not None:
                return result
            buf.clear()
        else:
            buf.extend(byte)
    raise TimeoutError("No matching readback; no retry sent")

def query(port, baud, mode):
    import serial
    from serial.tools import list_ports
    candidates = [p for p in list_ports.comports()
                  if p.device.upper() == port.upper()
                  and p.vid == 0x2e3c and p.pid == 0x9900]
    if len(candidates) != 1:
        raise ValueError("Port does not match TYT USB VID/PID")
    # USB VID/PID alone does NOT prove normal mode; operator must check.
    s = serial.Serial(port=None, baudrate=baud, timeout=.1, write_timeout=1,
                      rtscts=False, dsrdtr=False)
    s.dtr = False
    s.rts = False
    s.port = port
    with s:
        out = read_one(s, 3)
        if mode:
            try:
                out.update(read_one(s, 4))
            except (ValueError, TimeoutError) as e:
                out["mode_readback"] = "unsupported_or_unconfirmed"
                out["mode_error"] = str(e)
    return out

class Tests(unittest.TestCase):
    def test_read_only(self):
        self.assertEqual(request(3), bytes.fromhex("FE FE A4 E0 03 FD"))
        self.assertEqual(request(4), bytes.fromhex("FE FE A4 E0 04 FD"))
        for n in (0, 1, 5, 6, 0x1c):
            with self.assertRaises(ValueError):
                request(n)
    def test_frequency(self):
        self.assertEqual(decode_frame(bytes.fromhex("FE FE E0 A4 03 50 62 50 45 01 FD"), 3), {"frequency_hz":145506250})
        self.assertIsNone(decode_frame(request(3), 3))
        with self.assertRaises(ValueError):
            decode_frame(bytes.fromhex("FE FE E0 A4 03 FF 00 00 45 01 FD"), 3)
    def test_mode(self):
        self.assertEqual(decode_frame(bytes.fromhex("FE FE E0 A4 04 05 02 FD"),4), {"mode_code":5,"filter_code":2})
        with self.assertRaises(ValueError):
            decode_frame(bytes.fromhex("FE FE E0 A4 FA FD"),4)
        self.assertIsNone(decode_frame(bytes.fromhex("FE FE E0 A4 03 00 00 50 45 01 FD"),4))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true")
    p.add_argument("--port")
    p.add_argument("--baud", type=int)
    p.add_argument("--confirm-normal-cit", action="store_true")
    p.add_argument("--mode", action="store_true")
    a = p.parse_args()
    if a.test:
        unittest.main(argv=["test"])
    elif a.port and a.baud and a.baud > 0 and a.confirm_normal_cit:
        try:
            print(json.dumps(query(a.port, a.baud, a.mode), indent=2))
        except (ValueError, TimeoutError, OSError) as e:
            print(json.dumps({"error": str(e), "retry_sent": False, "flash_allowed": False}))
            raise SystemExit(1)
    else:
        p.error("Specify observed normal-mode CI-T port and baud, plus --confirm-normal-cit")
