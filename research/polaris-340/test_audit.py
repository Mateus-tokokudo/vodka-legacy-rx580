import unittest
from audit import audit

class Audit(unittest.TestCase):
    def test_allowlist_and_coverage(self):
        raw = b'''Runtime 0.9.2 (build test)
Current launch settings: {"rt":"hardware","secret":"not public"}
Latest attempt: #5 Play, started 24 h 00 min before this report, ran 23 h 58 min, stopped from the launcher
[stderr] larp_gpu::host: 20.0 fps, 50.0 ms/frame (3.0 ms preparing: copies 1.8 ms 4.8 MB; 0.0 ms on the GPU; 0.0 ms copying back 0.0 MB), 343 draws/frame; dropped per frame: 0 without a host pipeline (0 being made), 0 indirect executions
[stderr] times between presents over 102 frames: shortest 50.0 ms, median 50.0, 95th percentile 50.0, 99th 50.0, longest 50.0
[stderr] card memory summary card_mb=7488 budget_mb=7367 min_headroom_mb=-141 budget_samples=900 at_budget_samples=900
'''
        data=audit(raw)
        self.assertEqual(data["attempt"]["elapsed_minutes"],1438)
        self.assertEqual(data["fps_samples"][0]["draws"],343)
        self.assertEqual(data["cadence_samples"][0]["frames"],102)
        self.assertEqual(data["memory_samples"][0]["min_headroom_mb"],-141)
        self.assertNotIn("secret",str(data))
    def test_missing_rows_not_invented(self):
        data=audit(b'')
        self.assertEqual(data["fps_samples"],[])
        self.assertEqual(data["memory_samples"],[])
        self.assertIsNone(data["attempt"])
if __name__=="__main__": unittest.main()
