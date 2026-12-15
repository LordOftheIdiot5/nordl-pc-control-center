import unittest
from unittest.mock import patch
import hardware, app
class Optional(unittest.TestCase):
    def test_nvidia(self):
        x=hardware.nvidia_rows('0, "GeForce", 65, 512, 8192, 55\n1, Other, N/A, N/A, N/A, N/A\n')[0]
        self.assertEqual(x["vramUsed"],512*1048576)
        self.assertEqual(x["utilization"],65)
        self.assertIsNone(hardware.nvidia_rows("1, X, N/A, N/A, N/A, N/A")[0]["vramTotal"])
    def test_invalid(self):
        for v in ("nan","inf",-1,"N/A",None): self.assertIsNone(hardware.number(v))
    def test_unknown(self):
        with patch.object(hardware.platform,"system",return_value="Other"):
            self.assertEqual(hardware.gpu()["state"],"unavailable")
            self.assertEqual(hardware.storage()["state"],"unavailable")
    def test_windows_disk(self):
        with patch.object(hardware.platform,"system",return_value="Windows"),patch.object(hardware,"powershell",return_value=[{"Name":"SSD","Health":"Healthy","Temperature":38,"Wear":2}]):
            d=hardware.storage()["devices"][0]
            self.assertEqual(d["temperature"],38)
            self.assertEqual(d["wear"],2)
    def test_smart(self):
        self.assertEqual(hardware.nvme_smart('{ "smart_status":{"passed":false},"temperature":{"current":40},"nvme_smart_health_information_log":{"percentage_used":120}}')["health"],"Failed")
        self.assertEqual(hardware.nvme_smart("bad"),{})
    def test_cache(self):
        m=app.Monitor()
        with patch.object(hardware,"gpu",return_value={"devices":[]}) as f:
            self.assertEqual(m.get_optional("gpu"),m.get_optional("gpu"))
            f.assert_called_once()
