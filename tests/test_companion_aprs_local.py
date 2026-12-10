import http.client
import json
import sys
import threading
import unittest
from pathlib import Path
from http.server import HTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from companion_aprs_local import Store,handler,static_assets,ENDPOINT

class Tests(unittest.TestCase):
    def test_loopback_contract(self):
        store=Store(True)
        assets=static_assets()
        self.assertIn("/companion/aprs-local.js",assets)
        server=HTTPServer(("127.0.0.1",0),handler(store,assets,"127.0.0.1:8766"))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        def req(path,method="GET",headers=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
            c.request(method,path,headers={"Host":"127.0.0.1:8766",**(headers or {})})
            r=c.getresponse();body=r.read();status=r.status
            self.assertEqual(r.getheader("Cache-Control"),"no-store")
            self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))
            c.close()
            return status,body
        try:
            self.assertEqual(req(ENDPOINT)[0],403)
            headers={"X-ZLink-Local":"1","Sec-Fetch-Site":"same-origin"}
            code,body=req(ENDPOINT,headers=headers)
            self.assertEqual(code,200)
            self.assertEqual(json.loads(body)["phase"],"ready")
            store.publish("receiving",[],{"notification_chunks":3})
            self.assertEqual(json.loads(req(ENDPOINT,headers=headers)[1])["stats"]["notification_chunks"],3)
            self.assertEqual(req(ENDPOINT,headers={**headers,"Host":"attacker.invalid"})[0],403)
            self.assertEqual(req(ENDPOINT,headers={**headers,"Origin":"https://other.invalid"})[0],403)
            self.assertEqual(req(ENDPOINT,headers={**headers,"Sec-Fetch-Site":"cross-site"})[0],403)
            self.assertEqual(req(ENDPOINT,"POST",headers)[0],405)
            self.assertEqual(req("/companion/../private.json")[0],404)
            self.assertEqual(req("/companion/aprs.html")[0],200)
        finally:
            server.shutdown();server.server_close();thread.join()

if __name__=="__main__":
    unittest.main()
