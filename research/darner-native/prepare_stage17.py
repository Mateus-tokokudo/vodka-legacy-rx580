"""Stage 17: exact native copied volume views, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage16 import stage16, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "a81edefe2ddd7f74b73d016400ee90361d59b03d"
RAW = "ef9be64076edb796e5c5d6d229b5a02980b8b9aa2042a349f907723a0ca69b13"
GZ = "66b7bbd494b2e1f1271e9f7102d3f6c3c4eb1edc1e91e12072895b009903d804"

def stage17(out):
    out = out.resolve()
    archive = (HERE / "stage17-title-volume-texture.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 17 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 17 patch mismatch")
    stage16(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 16 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 17 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-exact-copied-volume",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage17(parser.parse_args().out)
