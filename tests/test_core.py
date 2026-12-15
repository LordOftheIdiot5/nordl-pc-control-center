import threading
import time
import unittest
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError
import json
from unittest.mock import patch

import app

class Core(unittest.TestCase):
    def test_readings_and_cache(self):
        mon = app.Monitor()
        a = mon.get_sample()
        self.assertTrue(0 <= a["cpuPercent"] <= 100)
        self.assertTrue(0 <= a["ramPercent"] <= 100)
        self.assertGreater(a["memoryTotal"], 0)
        self.assertEqual(a, mon.get_sample())
        self.assertEqual(len(mon.history), 1)
        self.assertEqual(len(mon.minutes), 1)
        self.assertEqual(mon.overview()["version"], app.VERSION)

    def test_history_bounds(self):
        mon = app.Monitor()
        for i in range(1300):
            mon.history.append({"epoch": i})
            mon.minutes.append({"epoch": i})
        self.assertEqual(len(mon.history), 1200)
        self.assertEqual(len(mon.minutes), 60)

    def test_advisor(self):
        s = {"ramPercent": 95, "memoryTotal": 32*app.GIB}
        d = [{"mount":"C:", "total":1000*app.GIB, "free":90*app.GIB}]
        a = app.advise(s, [{"ramPercent": 95, "cpuPercent": 10}]*12, d)
        self.assertEqual(a[0]["part"], "Memory")
        self.assertEqual(a[0]["level"], "high")
        self.assertIn("64 GB", a[0]["action"])
        self.assertEqual(next(x for x in a if x["part"].startswith("Storage"))["level"], "high")
        b = app.advise(s, [], [])
        self.assertEqual(b[0]["level"], "review")
        self.assertEqual(next(x for x in b if x["part"]=="Graphics")["level"], "unknown")

    def test_local_provider_filter(self):
        from collections import namedtuple
        D = namedtuple("Disk", "device mountpoint fstype opts")
        with patch.object(app.platform,"system",return_value="Linux"),patch.object(app.psutil,"disk_partitions",return_value=[D("server:/share","/mnt/share","nfs",""),D("/dev/sda1","/","ext4","")]),patch.object(app.psutil,"disk_usage") as usage:
            usage.return_value=type("U",(),dict(total=1000,free=500,percent=50.0))()
            r=app.local_partitions()
            self.assertEqual(len(r),1)
            usage.assert_called_once_with("/")

    def test_process_privacy(self):
        d=app.process_groups()
        self.assertLessEqual(len(d["groups"]),25)
        self.assertLessEqual(d["examined"],400)
        self.assertIsInstance(d["partial"],bool)
        for x in d["groups"]:
            self.assertEqual(set(x),{"name","count","rssBytes"})

    def test_http_boundaries(self):
        with app.make_server(0) as server:
            th=threading.Thread(target=server.serve_forever,daemon=True)
            th.start()
            base=f"http://127.0.0.1:{server.server_port}"
            opener=build_opener(ProxyHandler({}))
            try:
                with opener.open(base+"/",timeout=5) as r:
                    self.assertIn(b"Hardware upgrade advisor",r.read())
                    self.assertIn("script-src 'self'",r.headers["Content-Security-Policy"])
                for path in ("/api/overview","/api/identity","/api/processes","/api/sensors","/api/gpu","/api/storage-health","/api/disk-rates"):
                    with opener.open(base+path,timeout=20) as r:
                        self.assertIsInstance(json.load(r),dict)
                for req,status in [(Request(base+"/api/overview",headers={"Host":"example.com"}),403),
                                   (Request(base+"/api/overview",headers={"Sec-Fetch-Site":"cross-site"}),403),
                                   (Request(base+"/api/overview",headers={"Origin":"https://example.com"}),403),
                                   (Request(base+"/api/overview",data=b"{}",method="POST"),405),
                                   (Request(base+"/../LICENSE"),404)]:
                    with self.subTest(method=req.get_method(), path=req.selector, status=status):
                        with self.assertRaises(HTTPError) as ex:
                            opener.open(req,timeout=5)
                        self.assertEqual(ex.exception.code,status)
            finally:
                server.shutdown()
                th.join(5)

if __name__ == "__main__":
    unittest.main()
