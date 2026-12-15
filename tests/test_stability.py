"""Accelerated retention stress; this is not a real-world multi-hour soak."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import app
class Stability(unittest.TestCase):
    def test_7200_measured_samples_bounded(self):
        m=app.Monitor()
        clock=[1700000000]
        def now():return clock[0]
        with patch.object(app.time,'time',side_effect=now),patch.object(app.time,'monotonic',side_effect=now),patch.object(app.psutil,'cpu_percent',return_value=25),patch.object(app.psutil,'virtual_memory',return_value=SimpleNamespace(total=1024,available=512)):
            for _ in range(7200):
                m.get_sample()
                clock[0]+=5
            self.assertEqual(len(m.history),1200)
            self.assertEqual(len(m.minutes),60)
            self.assertEqual(m.history[-1]['epoch'],clock[0]-5)
    def test_optional_history_bound(self):
        m=app.Monitor()
        clock=[10000]
        with patch.object(app.time,'monotonic',side_effect=lambda:clock[0]),patch.object(app.hardware,'gpu',return_value={'devices':[]}):
            for _ in range(1000):
                m.get_optional('gpu')
                clock[0]+=15
            self.assertEqual(len(m.hardware_history),120)
