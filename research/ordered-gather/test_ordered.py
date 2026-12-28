import json
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest

from ordered import PROGRAMS


class TestCLI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = pathlib.Path(directory.name)
        lines = []
        for i, program in enumerate(PROGRAMS):
            lines.append(f"exec {i+1} frame 9 submission 2 list-in-submission 0 list 6 pos {i} "
                         f"recorded-at-frame 9 program {program} what dispatch 1x1x1")
            for j in range(2 if i < 2 else 1):
                n = i*2+j
                place = "t1+12 uav" if i < 2 else "t1+11 srv"
                role = "out" if j else "in"
                lines.append(f"  copy file {n}.prb role {role} place compute {place} resource 0x1 "
                             "host 0x2 format 26 footprint 26 size 2x1x1 box 0,0,2,1 pitch 256 rows 1 state 0x8")
                header = b"PRB1" + struct.pack("<5I", 2, 1, 26, 256, 1)
                payload = struct.pack("<II", int(n >= 3), 0) + bytes([n])*248
                (self.root/f"{n}.prb").write_bytes(header + payload)
        self.index = "\n".join(lines)

    def run_cli(self, text):
        (self.root/"index.txt").write_text(text, encoding="utf8")
        cli = pathlib.Path(__file__).with_name("ordered.py")
        return json.loads(subprocess.check_output([sys.executable, cli, self.root]))["rows"][0]

    def test_first_unchanged_second_changed_padding_ignored(self):
        row = self.run_cli(self.index)
        self.assertEqual((row["first_changed"], row["second_changed"]), (0, 1))

    def test_fail_closed(self):
        for old, new in [("pos 2", "pos 3"), ("file 2.prb", "same-as exec 1"),
                         ("file 2.prb", "file 1.prb"), ("file 2.prb", "refused cap"),
                         ("host 0x2", "host 0x3"), ("resource 0x1", "resource 0x4"),
                         ("box 0,0", "box 1,0"), ("recorded-at-frame 9", "recorded-at-frame 8"),
                         ("submission 2", "submission 1"), ("format 26", "format 42")]:
            with self.subTest(old=old, new=new):
                self.assertEqual(self.run_cli(self.index.replace(old,new,1))["status"], "unverified")

    def test_distinct_names_same_packed_storage(self):
        (self.root / "pack.bin").write_bytes(bytes(256))
        (self.root / "packs.txt").write_text(
            "x pack.bin 0 256 2 1 26 256 1\ny pack.bin 0 256 2 1 26 256 1\n")
        row = self.run_cli(self.index.replace("0.prb", "x").replace("1.prb", "y"))
        self.assertEqual(row["reason"], "overlapping readback storage")

    def test_broken_bridge_or_reader(self):
        for n in (2,4):
            p = self.root/f"{n}.prb"
            original = p.read_bytes()
            p.write_bytes(original[:24]+b"\xff"+original[25:])
            self.assertEqual(self.run_cli(self.index)["status"], "unverified")
            p.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
