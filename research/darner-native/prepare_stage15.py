"""Stage 15: exact native copied texture array views, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage14 import stage14, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "1dc789d378d7f4d99eabc335977bca86e4846b15"
RAW = "3128ab3b9fb7234a33d14683157706801af1e5eb789c90aea9f838259bec3cda"
GZ = "18d0c3359f7975aebaf32e6f27f5a94af7c93c20d6daf13173d69dad40663d91"

def stage15(out):
    out = out.resolve()
    archive = (HERE / "stage15-title-texture-array.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 15 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 15 patch mismatch")
    stage14(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 14 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 15 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-exact-copied-texture-array",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage15(parser.parse_args().out)
