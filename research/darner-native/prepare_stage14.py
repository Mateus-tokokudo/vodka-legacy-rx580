"""Stage 14: exact native typed float textures, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage13 import stage13, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "c100ff7d3a0300ef989e62a106b39f0bfe67856d"
RAW = "d88d772fc980c3dace4bda0289e1ff8b7b5b72883725d6bf7e5b8c266137eff8"
GZ = "d6167874f5f6b20da7ff5f84aa7168e2f1f42113bd27eee0ae67e7951ea9bc3c"

def stage14(out):
    out = out.resolve()
    archive = (HERE / "stage14-title-float-textures.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 14 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 14 patch mismatch")
    stage13(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 13 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 14 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-exact-typed-float-textures",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage14(parser.parse_args().out)
