"""Stage 12: native copied-only texture SRV, no game assets."""
import argparse, gzip, hashlib, json
from pathlib import Path
from prepare import git
from prepare_stage11 import stage11, TREE as BASE
HERE = Path(__file__).resolve().parent
TREE = "3b769384b04482759f1a7c967db106c54e072184"
RAW = "cdaf0eeb40c3746d993ac7a5b4d4d770f2511f05ffe796bd1d2a5857e99ee1de"
GZ = "03db9da4fd3b9684dd0d4ac86dc75b59c7620bb587a4fde2a050376f911e7775"

def stage12(out):
    out = out.resolve()
    archive = (HERE / "stage12-title-texture.patch.gz").read_bytes()
    if hashlib.sha256(archive).hexdigest() != GZ:
        raise ValueError("stage 12 archive mismatch")
    patch = gzip.decompress(archive)
    if hashlib.sha256(patch).hexdigest() != RAW:
        raise ValueError("stage 12 patch mismatch")
    stage11(out)
    if git(out, "write-tree") != BASE:
        raise ValueError("stage 11 mismatch")
    git(out, "apply", "--index", "--whitespace=error-all", "-", data=patch)
    if git(out, "write-tree") != TREE:
        raise ValueError("stage 12 source tree mismatch")
    print(json.dumps({"source_tree": TREE, "stage": "native-title-copied-only-texture2d",
                      "production_ready": False}))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage12(parser.parse_args().out)
