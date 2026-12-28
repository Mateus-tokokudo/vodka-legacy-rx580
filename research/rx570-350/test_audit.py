import tempfile
import unittest
from pathlib import Path
from audit import read

class AuditTest(unittest.TestCase):
    def test_last_session_and_no_pending_selection(self):
        lines = [
            'INFO vodka: vodka build version="0.10.0"',
            ': 60.0 fps, 16.7 ms/frame (1.0 ms preparing: copies 0.0 ms 0.0 MB; 1.0 ms on the GPU; 0.0 ms copying back 0.0 MB), 1500 draws/frame; dropped per frame: 0 without a host pipeline (0 being made)',
            'INFO vodka: vodka build version="0.10.0"',
            ': 50.0 fps, 20.0 ms/frame (1.0 ms preparing: copies 0.0 ms 0.0 MB; 1.0 ms on the GPU; 0.0 ms copying back 0.0 MB), 1 draws/frame; dropped per frame: 0 without a host pipeline (0 being made)',
            ': 5.0 fps, 200.0 ms/frame (20.0 ms preparing: copies 3.0 ms 1.0 MB; 160.0 ms on the GPU; 40.0 ms copying back 0.0 MB), 3500 draws/frame; dropped per frame: 0 without a host pipeline (0 being made)',
            ': 4.0 fps, 250.0 ms/frame (20.0 ms preparing: copies 3.0 ms 1.0 MB; 190.0 ms on the GPU; 50.0 ms copying back 0.0 MB), 3500 draws/frame; dropped per frame: 1 without a host pipeline (2 being made)',
            'mesh_emu/frame: direct=2000 indirect=17000 flushes=1000 arena_ovf=500',
            'card memory summary card_mb=4500 budget_mb=3433 min_headroom_mb=-1200',
            'mesh mixed PREP_FAST actual dispatch reduction dispatches_per_frame=2500 saved_dispatches_per_frame=9000',
            'shader: does not translate stage="compute" hash=abc123 error=synthetic',
            'unrelated C:\\Users\\PRIVATE\\path',
        ]
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "log.txt"
            p.write_text("\n".join(lines), encoding="utf-8")
            result = read(p)
        self.assertEqual(result["build_markers"], 2)
        s = result["last_session"]
        self.assertEqual(s["dense_windows_all"]["fps"]["n"], 2)
        self.assertEqual(s["dense_no_pending_or_drop"]["fps"]["median"], 5)
        self.assertEqual(s["memory_last"]["min_headroom_mb"], -1200)
        self.assertEqual(s["mixed_prep_windows"]["saved_dispatches_per_frame"]["median"], 9000)
        self.assertEqual(s["translation_refusals"], ["abc123"])
        self.assertNotIn("PRIVATE", str(result))

    def test_missing_build_refuses(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "log.txt"
            p.write_text("unknown")
            with self.assertRaises(ValueError):
                read(p)

if __name__ == "__main__":
    unittest.main()
