#!/usr/bin/env python3
"""Summarize per-process card-memory evidence, without copying paths or raw logs."""
import argparse
import hashlib
import json
import re
from statistics import median

FIELDS = ("card_mb", "budget_mb", "target_mb", "stream_target_mb", "kept_mb",
          "moved", "moved_mb", "no_room", "budget_samples", "over_target_samples",
          "at_budget_samples", "refused", "paging_refused", "window_refused")
HOST = ("budget_refused_total", "space_refused_total", "paging_refused_total")

def summarize(rows, reports):
    if not rows:
        return {"summaries": 0, "streaming_reports": len(reports)}
    # A log reports MiB rounded down. Use integer thirty-seconds of MiB and
    # exclude the ~3 MiB uncertain interval around either threshold.
    def legacy_only(d):
        budget, used, target = (d[x] for x in ("budget_mb", "card_mb", "target_mb"))
        room = max(256 * 32, min(1024 * 32, budget * 2))
        base = budget * 32 - max(budget, 160 * 32)
        x = used * 32 + room
        return x >= target * 32 + 96 and x < base - 96
    out = {
        "summaries": len(rows),
        "streaming_reports": len(reports),
        "median_card_mib": median(d["card_mb"] for d in rows),
        "median_target_mib": median(d["target_mb"] for d in rows),
        "kept_at_most_1_mib": sum(d["kept_mb"] <= 1 for d in rows),
        "legacy_only_approx_snapshots": sum(legacy_only(d) for d in rows),
        "last_compaction_moved": rows[-1]["moved"],
        "last_compaction_moved_mib": rows[-1]["moved_mb"],
        "last_compaction_room_refused": rows[-1]["no_room"],
        "max_refused": max(d["refused"] for d in rows),
        "max_paging_refused": max(d["paging_refused"] for d in rows),
        "max_window_refused": max(d["window_refused"] for d in rows),
    }
    for k in ("budget_samples", "over_target_samples", "at_budget_samples"):
        out[k] = sum(d[k] for d in rows)
    for k in HOST:
        out["max_" + k] = max((d[k] for d in reports), default=None)
    return out

def analyze(data):
    runs = []
    skipped = 0
    for line in data.decode("utf-8", errors="replace").splitlines():
        if "vodka build version=" in line or re.search(r"\blarp: larp build version=", line):
            runs.append(([], []))
        if "card memory summary" in line or "streaming memory level=" in line:
            if not runs:
                runs.append(([], []))
            card = "card memory summary" in line
            keys = FIELDS if card else HOST
            d = {k: int(v) for k, v in re.findall(r"\b([\w]+)=(-?\d+)\b", line)}
            if not all(k in d and d[k] >= 0 for k in keys):
                skipped += 1
                continue
            if card and not (d["at_budget_samples"] <= d["budget_samples"] and
                             d["over_target_samples"] <= d["budget_samples"]):
                skipped += 1
                continue
            runs[-1][0 if card else 1].append(d)
    return {"sha256": hashlib.sha256(data).hexdigest(), "skipped_incomplete_rows": skipped,
            "processes": [summarize(*r) for r in runs]}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=argparse.FileType("rb"))
    args = p.parse_args()
    print(json.dumps(analyze(args.log.read()), indent=2))
