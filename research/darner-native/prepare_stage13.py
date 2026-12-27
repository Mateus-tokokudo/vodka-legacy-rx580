"""Stage 13: immutable exact native sampler runs, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage12 import stage12, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "ab8e35449baa7c5eeeb84793416f5de4f50ff6f4"
RAW = "3890b72fc2923e1c3a32fb59a64e4c488c93bdcde10596ffc167ea44947daa11"
GZ = "cfeae74101f20c5f01cce2bb9f8cee7892d750974edbbcc700d0c36c6d1ec45e"

def stage13(out):
    out = out.resolve()
    archive = (HERE / "stage13-title-samplers.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 13 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 13 patch mismatch")
    stage12(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 12 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 13 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-immutable-sampler-runs",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage13(parser.parse_args().out)
