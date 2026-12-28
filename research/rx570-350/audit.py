"""Read #350 launcher data; emit only allowlisted aggregate metrics."""
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

def summary(xs):
    return dict(n=len(xs), min=min(xs), median=statistics.median(xs), max=max(xs)) if xs else dict(n=0)

def fields(line, keys):
    return {k: float(m.group(1)) for k in keys
            if (m := re.search(r"\b" + re.escape(k) + r"=([0-9.-]+)(?!\d)", line))}

def read(path):
    raw = Path(path).read_bytes()
    lines = raw.decode("utf-8", errors="replace").splitlines()
    starts = [i for i, line in enumerate(lines) if 'INFO vodka: vodka build version=' in line]
    if not starts:
        raise ValueError("No build markers")
    last = lines[starts[-1]:]
    fpat = re.compile(r": ([0-9.]+) fps, ([0-9.]+) ms/frame \(([0-9.]+) ms preparing: copies [0-9.]+ ms [0-9.]+ MB; ([0-9.]+) ms on the GPU; ([0-9.]+) ms copying back [0-9.]+ MB\), (\d+) draws/frame; dropped per frame: (\d+) without a host pipeline \((\d+) being made\)")
    mesh_keys = ["direct", "indirect", "flushes", "arena_ovf", "avg_batch", "fast_direct", "fast_indirect", "indexed_unpack", "global_barriers"]
    mem_keys = ["card_mb", "budget_mb", "target_mb", "pc_ram_free_mb", "budget_samples", "over_target_samples", "at_budget_samples", "min_headroom_mb", "paged", "paging_refused", "compiling", "no_room"]
    mix_keys = ["dispatches_per_frame", "saved_dispatches_per_frame"]
    result = { "source_sha256": hashlib.sha256(raw).hexdigest(),
               "build_markers": len(starts), "last_session": {} }
    s = result["last_session"]
    fps, mes, mem, mixes, ratios = [], [], [], [], []
    declines = set()
    for line in last:
        if m := fpat.search(line):
            f, frame, prep, gpu, back, draws, drop, pending = map(float, m.groups())
            # 1000 draws is a coarse world-workload proxy, not visible world proof.
            if draws >= 1000:
                fps.append(dict(fps=f, frame_ms=frame, prep_ms=prep, gpu_ms=gpu,
                                copyback_ms=back, draws=draws, drops=drop, pending=pending))
        if "mesh_emu/frame:" in line:
            mes.append(fields(line, mesh_keys))
        if "card memory summary" in line:
            mem.append(fields(line, mem_keys))
        if "mesh mixed PREP_FAST actual dispatch reduction" in line:
            mixes.append(fields(line, mix_keys))
        if "shader: does not translate" in line and (m := re.search(r"hash=([0-9a-f]+)", line)):
            declines.add(m.group(1))
    s["dense_windows_all"] = {k: summary([v[k] for v in fps]) for k in fps[0]} if fps else {}
    stable = [v for v in fps if v["pending"] == v["drops"] == 0]
    s["dense_no_pending_or_drop"] = {k: summary([v[k] for v in stable]) for k in stable[0]} if stable else {}
    s["mesh_windows"] = {k: summary([v[k] for v in mes if k in v]) for k in mesh_keys}
    s["memory_windows"] = {k: summary([v[k] for v in mem if k in v]) for k in mem_keys}
    s["memory_last"] = mem[-1] if mem else {}
    s["mixed_prep_windows"] = {k: summary([v[k] for v in mixes if k in v]) for k in mix_keys}
    s["translation_refusals"] = sorted(declines)
    s["freeze_count"] = sum("WARN larp_gpu::stall::freeze: freeze:" in line for line in last)
    return result

if __name__ == "__main__":
    print(json.dumps(read(sys.argv[1]), indent=2))
