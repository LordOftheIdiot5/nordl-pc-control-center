import unittest
from unittest.mock import patch
import app,hardware
class ReleaseCandidate(unittest.TestCase):
    def test_wddm_identity(self):
        a={(0,99):{"name":"AMD Radeon","vramTotal":8*app.GIB}}
        key="luid_0x00000000_0x00000063_phys_0"
        rows=hardware.windows_rows(a,[{"Name":key,"DedicatedUsage":2*app.GIB},
            {"Name":"pid_1_"+key+"_eng_0_engtype_3D","UtilizationPercentage":30},
            {"Name":"pid_2_"+key+"_eng_0_engtype_3D","UtilizationPercentage":40},
            {"Name":"pid_3_"+key+"_eng_1_engtype_Copy","UtilizationPercentage":20}])
        self.assertEqual(rows[0]["utilization"],70)
        self.assertEqual(rows[0]["vramTotal"],8*app.GIB)
        self.assertEqual(rows[0]["vramUsed"],2*app.GIB)
        self.assertNotIn("pid_",str(rows))
    def test_wddm_missing(self):
        rows=hardware.windows_rows({(0,1):{"name":"Intel","vramTotal":0}},[])
        self.assertIsNone(rows[0]["utilization"])
        self.assertIsNone(rows[0]["vramUsed"])
    def test_multi_node(self):
        key="luid_0x0_0x1_phys_"
        r=hardware.windows_rows({(0,1):{"name":"GPU","vramTotal":100}},[{"Name":key+"0","DedicatedUsage":10},{"Name":key+"1","DedicatedUsage":10}])
        self.assertTrue(all(d["vramTotal"] is None for d in r))
    def test_advice_requires_repeated_pressure(self):
        d={"devices":[dict(id="X",name="GPU",vramUsed=95,vramTotal=100)]}
        self.assertEqual(app.gpu_advice([d]*9),[])
        self.assertEqual(app.gpu_advice([d]*10)[0]["level"],"review")
    def test_disk_rate_cache(self):
        m=app.Monitor()
        from types import SimpleNamespace
        with patch.object(app.psutil,"disk_io_counters",side_effect=[SimpleNamespace(read_bytes=100,write_bytes=200),SimpleNamespace(read_bytes=400,write_bytes=500)]),patch.object(app.time,"monotonic",side_effect=[10,11,15]):
            self.assertIsNone(m.disk_rates()["read"])
            self.assertIsNone(m.disk_rates()["read"])
            self.assertEqual(m.disk_rates()["read"],60)
