"""Stage 16: exact native copied cube views, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage15 import stage15, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "95aa47c19c3eed4cfb32b02020894ea44533e1f6"
RAW = "057269aed7d37ebad3e0bda4e7350c9944ed67e5acf55b99caa6e08b5ee44f52"
GZ = "3f70f1e90065c2ebda8bc99cb9d8ed64b25177138c5187bc7463fbecf0756873"

def stage16(out):
    out = out.resolve()
    archive = (HERE / "stage16-title-cube-texture.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 16 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 16 patch mismatch")
    stage15(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 15 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 16 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-exact-copied-cube",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage16(parser.parse_args().out)
