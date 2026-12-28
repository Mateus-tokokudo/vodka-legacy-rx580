"""Extract only selected non-identifying metrics from the #340 public diagnostics."""
import hashlib
import json
import re
import sys
from pathlib import Path

def audit(raw):
    lines = raw.decode("utf-8-sig").splitlines()
    def one(prefix):
        return next((line[len(prefix):] for line in lines if line.startswith(prefix)), None)
    def num(line, key):
        m = re.search(r"(?<!\w)" + re.escape(key) + r"=(-?\d+(?:\.\d+)?)", line)
        if not m:
            return None
        return float(m[1]) if "." in m[1] else int(m[1])
    source = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes":len(raw), "lines":len(lines)}
    runtime = one("Runtime ")
    settings = json.loads(one("Current launch settings: ") or "{}")
    failure = json.loads(one("Last Play failure (current session, attempt #4): ") or "{}")
    attempt = re.search(r"^Latest attempt: #(\d+) Play, started (\d+) h (\d+) min before this report, ran (\d+) h (\d+) min, (.+)$", "\n".join(lines), re.M)
    fps = []
    cadence=[]
    mesh=[]
    memory=[]
    for line in lines:
        if m := re.search(r"larp_gpu::host: ([\d.]+) fps, ([\d.]+) ms/frame \(([\d.]+) ms preparing: copies ([\d.]+) ms ([\d.]+) MB; ([\d.]+) ms on the GPU; .*?\), (\d+) draws/frame; dropped per frame: (\d+) without a host pipeline .*?, (\d+) indirect executions", line):
            fps.append(dict(zip(("fps","frame_ms","prepare_ms","copies_ms","copies_mb","gpu_ms","draws","pipeline_drops","indirect_drops"),[float(v) for v in m.groups()])))
        if m := re.search(r"times between presents over (\d+) frames: shortest ([\d.]+) ms, median ([\d.]+), 95th percentile ([\d.]+), 99th ([\d.]+), longest ([\d.]+)", line):
            cadence.append(dict(zip(("frames","min_ms","median_ms","p95_ms","p99_ms","max_ms"),[float(v) for v in m.groups()])))
        if "mesh_emu/frame:" in line:
            mesh.append({k:num(line,k) for k in ("direct","indirect","flushes","arena_ovf","fast_direct","fast_indirect","fast_wide","indexed_unpack")})
        if "card memory summary" in line:
            memory.append({k:num(line,k) for k in ("card_mb","budget_mb","target_mb","stream_target_mb","budget_samples","over_target_samples","at_budget_samples","min_headroom_mb","pc_ram_free_mb","pc_commit_free_mb","paged","paging_refused","moved","moved_mb","dropped","no_room","evicted_held","window_refused")})
    return {
      "source":source, "runtime":runtime, "gpu":one("GPU: "), "vram_mib":int(one("VRAM (MiB): ") or 0), "driver":one("Driver: "),
      "launch_settings":{k:settings.get(k) for k in ("console","asyncCompute","gpuCrashDiagnostics","rt","resolution","vsync","cardBudget","streamBudget")},
      "attempt":{"number":int(attempt[1]),"elapsed_minutes":int(attempt[4])*60+int(attempt[5]),"stopped_from_launcher":attempt[6]=="stopped from the launcher"} if attempt else None,
      "prior_failure":{"id":failure.get("id"),"exit_code":failure.get("exitCode"),"faulting_offset":failure.get("faultingOffset"),"confidence":failure.get("confidence")},
      "fps_samples":fps,"cadence_samples":cadence,"mesh_samples":mesh,"memory_samples":memory,
      "limitations":"A launcher diagnostic excerpt, not a full telemetry log or matched FSR/TAAU run. Settings are requests, not proof of actual hardware RT/upscaler. FPS is capped; no sustained gameplay throughput or full-session crash rate can be inferred."
    }
if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1]).read_bytes()),indent=2,sort_keys=True))
