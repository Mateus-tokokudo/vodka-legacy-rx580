"""Replay the isolated non-RT production-path integration after stage 13."""
import gzip
import hashlib
import json
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1]).resolve()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def git(*args, **kwargs):
    return subprocess.check_output(["git", "-C", str(root), *args], **kwargs)

info = json.loads((here / "resolutions-14.json").read_text())
assert git("write-tree").decode().strip() == info["base_tree"]
for patch in info["patches"]:
    raw_gz = (here / patch["file"]).read_bytes()
    assert digest(raw_gz) == patch["gzip_sha256"], patch["file"]
    raw = gzip.decompress(raw_gz)
    assert digest(raw) == patch["raw_sha256"], patch["file"]
    git("apply", "--index", "--whitespace=nowarn", "-", input=raw)
    assert git("write-tree").decode().strip() == patch["result_tree"], patch["file"]
assert git("write-tree").decode().strip() == info["tree"]
# A disabled switch would not satisfy this removal boundary. Keep native
# hardware BVH imports, but require that the experimental capture/planner,
# private input and shader hooks no longer occur in production sources.
assert not (root / "crates/larp-gpu/src/ambient_native_bvh.hlsl").exists()
assert not (root / "crates/larp-gpu/src/rt/private_gpu_inputs.rs").exists()
assert not (root / "crates/larp-gpu/src/bvh/resident_blas_build.hlsl").exists()
check = subprocess.run(["git", "-C", str(root), "grep", "-nE",
    "LARP_(PRIVATE_BVH|TITLE_BVH|AMBIENT_SSGI_BVH)|private_bvh|native_ssgi_requested|SSGI_BVH_REQUESTS|ambient_native_bvh|software_bvh",
    "--", "crates", "apps", "launcher", "shaders"], capture_output=True)
assert check.returncode == 1, check.stdout.decode(errors="replace")
native = git("show", "continued-pinned:crates/larp-gpu/src/bvh.rs")
assert (root / "crates/larp-gpu/src/bvh.rs").read_bytes() == native

print("Verified Continued: experimental BVH path removed; independently reviewed community corrections retained")
