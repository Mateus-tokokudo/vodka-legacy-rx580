import unittest
from audit import analyze, FIELDS

def row(**kwargs):
    d = dict.fromkeys(FIELDS, 0)
    d.update(card_mb=6400, budget_mb=7000, target_mb=6397,
             stream_target_mb=6397, budget_samples=900, over_target_samples=900)
    d.update(kwargs)
    return "card memory summary " + " ".join(f"{k}={v}" for k, v in d.items())

class AuditTest(unittest.TestCase):
    def test_process_boundary_and_terminal_counters(self):
        log = "\n".join(["vodka build version=0.9.2", row(moved=5, no_room=2),
                         row(moved=7, no_room=3), "vodka build version=0.9.2",
                         row(moved=1, no_room=0)])
        out = analyze(log.encode())
        a, b = out["processes"]
        self.assertEqual(a["last_compaction_moved"], 7)
        self.assertEqual(b["last_compaction_moved"], 1)
        self.assertEqual(a["budget_samples"], 1800)
        self.assertEqual(b["budget_samples"], 900)
        self.assertIsNone(a["max_budget_refused_total"])

    def test_burst_threshold_and_invalid_rows(self):
        log = "\n".join([row(card_mb=6100), row(card_mb=6400),
                         row(card_mb=5800), "card memory summary moved=99",
                         row(at_budget_samples=901)])
        out = analyze(log.encode())
        self.assertEqual(out["skipped_incomplete_rows"], 2)
        self.assertEqual(out["processes"][0]["legacy_only_approx_snapshots"], 1)

if __name__ == "__main__":
    unittest.main()
