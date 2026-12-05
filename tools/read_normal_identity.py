"""Normal application-mode identity query, based on TYT V3.0 section 5.2.
No firmware update commands, retries, reboot or configuration writes.
Bootloader mode must NOT be used. Unique identifiers are never printed.
"""
import argparse, json, re, time, unittest

REQUEST=bytes.fromhex("FE FE EE EF E0 D5 D6 CC AD B1 B5 D7 9F FD")
def encode_data(raw):
    out=bytearray()
    for b in raw:
        x=(b+128)&255
        out.extend((255,x&15) if x>249 else (x,))
    return bytes(out)
def decode_data(raw):
    out=bytearray();i=0
    while i<len(raw):
        b=raw[i];i+=1
        if b==255:
            if i>=len(raw) or not 10<=raw[i]<=15:raise ValueError("Invalid escape")
            b=240+raw[i];i+=1
        elif b>249:raise ValueError("Unescaped reserved byte")
        out.append((b+128)&255)
    return bytes(out)
def known_markers(data):
    """Offsets only for fixed public constants; no raw unknown bytes.
    A match is a hypothesis, not a verified field interpretation.
    """
    def offsets(token,start,end):
        return [i for i in range(start,min(end,len(data))-len(token)+1)
                if data[i:i+len(token)]==token]
    return {
        "firmware_3_09_21_offsets":offsets(b"3.09.21",0,32),
        "secondary_model_offsets":offsets(b"UVL-15W",32,64),
        "hardware_2_5_0_ascii_offsets":offsets(b"2.5.0",48,65),
        "hardware_2_5_0_binary_offsets":offsets(bytes((2,5,0)),48,65),
        "known_mcu_label_offsets":{
            name:loc for name in ("AT32F403A","AT32F403","AT32F407","AT32F435","AT32F437")
            if (loc:=offsets(name.encode("ascii"),0,len(data)))
        }
    }
def parse_reply(frame):
    # Require wakeup FE and direction-specific core header.
    if not re.fullmatch(rb'\xfe{2,}\xef\xee\xe1[\s\S]*\xfd',frame):raise ValueError("Not an E1 identity response")
    i=frame.index(b'\xef\xee\xe1')+3
    body=decode_data(frame[i:-1])
    if len(body)<62 or sum(body)&255:raise ValueError("Invalid identity length or checksum")
    data=body[:-1]
    # V3.0 names 71 bytes but its documented field offsets extend to byte 81.
    # Only interpret the unambiguous prefix; never expose UID or serial.
    if len(data) not in (71,81):
        # An undocumented length is a successful transport test, not a known
        # field layout. Report only structural facts and matches to known
        # public model/version strings; never dump raw bytes or unknown fields.
        return {
            "transport":"E1 response received",
            "checksum":"PASS",
            "layout":"undocumented_length",
            "response_payload_bytes":len(data),
            "response_frame_bytes":len(frame),
            "model_prefix_matches":data.startswith(b"UVL-15W"),
            "expected_firmware_3_09_21_present":b"3.09.21" in data[:32],
            "expected_prefix_separators_match":all(data[i]==95 for i in (7,9,20)),
            "known_hardware_2_5_0_at_documented_offset":data[52:61].rstrip(b"\0\xff ")==b"2.5.0",
            "hardware_version":"unverified layout",
            "public_marker_candidates":known_markers(data),
            "uid_and_serial":"omitted"
        }
    if data[:7]!=b'UVL-15W' or data[7]!=95 or data[9]!=95 or data[20]!=95:raise ValueError("Model or separators mismatch")
    def printable(value):
        return ''.join(chr(b) if 32<=b<=126 else '?' for b in value.rstrip(b'\0\xff ')) or "(empty)"
    return {"model":"UVL-15W","submodel":data[8],"firmware":printable(data[12:20]),"resource_version":'.'.join(map(str,data[21:24])),"bootloader_model":printable(data[36:52]),"hardware_version":printable(data[52:61]),"response_payload_bytes":len(data),"uid_and_serial":"omitted"}
def query(port):
    import serial
    from serial.tools import list_ports
    matches=[p for p in list_ports.comports() if p.device.casefold()==port.casefold() and p.vid==0x2e3c and p.pid==0x9900]
    if len(matches)!=1:raise ValueError("Port does not match TYT VID/PID")
    # VID/PID alone cannot distinguish bootloader. Require the caller's explicit normal-mode confirmation.
    s=serial.Serial(port=None,baudrate=115200,bytesize=8,parity='N',stopbits=1,timeout=0.2,write_timeout=1,rtscts=False,dsrdtr=False)
    s.dtr=False;s.rts=False;s.port=port
    with s:
        s.write(REQUEST);s.flush()
        buf=bytearray();end=time.monotonic()+3
        while time.monotonic()<end and len(buf)<512:
            b=s.read(1)
            if b:
                buf.extend(b)
                # FD can appear as an escape nibble? encoded payload never uses FD directly.
                if b==b'\xfd':return parse_reply(bytes(buf))
    raise TimeoutError("No complete identity response; no retry sent")
class Tests(unittest.TestCase):
    def test_reference(self):
        raw=b'UVL-15W'
        self.assertEqual(bytes.fromhex("FE FE EE EF E0")+encode_data(raw+bytes((-sum(raw)&255,)))+b'\xfd',REQUEST)
    def test_escape(self):
        self.assertEqual(decode_data(encode_data(bytes(range(256)))),bytes(range(256)))
        for x in (b'\xff',b'\xff\x09',b'\xfd'):
            with self.assertRaises(ValueError):decode_data(x)
    def test_unknown_layout(self):
        for size in (62,70,72,80,82,84,96,112):
            d=bytearray(size);d[:10]=b'UVL-15W_\x01_';d[12:20]=b'3.09.21 ';d[20]=95
            d[24:36]=b'PRIVATE_UID!';d[52:61]=b'2.5.0    '
            f=bytes.fromhex("FE FE EF EE E1")+encode_data(d+bytes((-sum(d)&255,)))+b'\xfd'
            result=parse_reply(f)
            self.assertEqual(result["response_payload_bytes"],size)
            self.assertEqual(result["layout"],"undocumented_length")
            self.assertEqual(result["checksum"],"PASS")
            self.assertTrue(result["known_hardware_2_5_0_at_documented_offset"])
            self.assertNotIn("PRIVATE_UID",json.dumps(result))
            self.assertEqual(result["hardware_version"],"unverified layout")
            with self.assertRaises(ValueError):parse_reply(f[:-2]+bytes(((f[-2]+1)%249,))+f[-1:])
    def test_84_marker_candidates(self):
        d=bytearray(84);d[:10]=b'UVL-15W_\x01_';d[12:20]=b'3.09.21 ';d[20]=95
        d[24:36]=b'PRIVATE_UID!';d[39:46]=b'UVL-15W'
        d[55:58]=bytes((2,5,0));d[70:84]=b'PRIVATE_SERIAL'
        f=bytes.fromhex("FE FE EF EE E1")+encode_data(d+bytes((-sum(d)&255,)))+b'\xfd'
        result=parse_reply(f)
        m=result["public_marker_candidates"]
        self.assertEqual(m["firmware_3_09_21_offsets"],[12])
        self.assertEqual(m["secondary_model_offsets"],[39])
        self.assertEqual(m["hardware_2_5_0_binary_offsets"],[55])
        self.assertEqual(m["hardware_2_5_0_ascii_offsets"],[])
        self.assertEqual(result["hardware_version"],"unverified layout")
        self.assertNotIn("PRIVATE",json.dumps(result))
    def test_reply(self):
        for size in (71,81):
            d=bytearray(size);d[:10]=b'UVL-15W_\x01_';d[12:20]=b'3.09.21 ';d[20]=95;d[21:24]=bytes((1,1,0));d[24:36]=b'PRIVATE_UID!';d[36:52]=b'UVL-15W         ';d[52:61]=b'2.5.0    '
            f=bytes.fromhex("FE FE EF EE E1")+encode_data(d+bytes((-sum(d)&255,)))+b'\xfd'
            result=parse_reply(f)
            self.assertEqual(result['hardware_version'],'2.5.0')
            self.assertEqual(result['firmware'],'3.09.21')
            self.assertNotIn('PRIVATE_UID',json.dumps(result))
            with self.assertRaises(ValueError):parse_reply(f[:-2]+bytes(((f[-2]+1)%249,))+f[-1:])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--port");p.add_argument("--confirm-normal-mode",action="store_true");a=p.parse_args()
    if a.test:unittest.main(argv=["test"])
    elif a.port and a.confirm_normal_mode:print(json.dumps(query(a.port),indent=2))
    else:p.error("Normal application mode only. Specify --port and --confirm-normal-mode or --test")
