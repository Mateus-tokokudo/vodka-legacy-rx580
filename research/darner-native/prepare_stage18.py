"""Stage 18: actual native private indirect mesh pair, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage17 import stage17, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "7d2637f8c601a8c5f966b3ea1ae7b4189c041832"
RAW = "7509eb22cf2cf9b060014935630d454d096d549d59969472ea39729f3449d768"
GZ = "328ceba4414289e87e110a77cc97526cd1b0ddf8c52280aa14d33ca4322dabb6"

def stage18(out):
    out = out.resolve()
    archive = (HERE / "stage18-native-indirect-pair.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 18 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 18 patch mismatch")
    stage17(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 17 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 18 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-private-indirect-pair",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage18(parser.parse_args().out)
