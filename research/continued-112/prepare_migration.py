"""Reconstruct the real Continued 1.1.2 / verified Legacy common-base merge.

Audit only until all conflicts and semantic integrations are reviewed.
No upstream scripts, downloaded executables, mods, game files or saves run.
"""
import argparse
import hashlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tarfile
import tempfile

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PINS=json.loads((HERE/"pins.json").read_text())
STAGES=(
    "maintenance-5","maintenance-6","maintenance-7","maintenance-8",
    "raw-fault-crash-snapshot","native-bvh-global-cas","native-bvh-raw-order",
    "private-bvh-ssgi","private-bvh-cpu-registration","private-bvh-gpu-input",
    "gpu-community-perf","streaming-compaction-332","private-bvh-geometry-selection",
    "private-bvh-vertex-formats","private-bvh-resident","mesh-private-root-perf",
    "private-bvh-card-local","mesh-root-warp-pso-fix","private-bvh-verified-subset",
    "gpu-packed-readback-prep","mesh-mixed-prep","private-bvh-gpu-builder",
    "mesh-vendor-policy","alias-freshness-integrated","vega-j1-profile",
    "private-bvh-locality","private-bvh-live-input","pascal-wine-xid13",
    "private-bvh-indexed-prefix","pascal-cache-pin","pascal-autofocus",
    "private-bvh-prefix-admission","private-bvh-index-admission","feng-shui-337",
)
ENV=dict(os.environ,GIT_AUTHOR_NAME="Migration fixture",GIT_AUTHOR_EMAIL="migration@example.invalid",
    GIT_COMMITTER_NAME="Migration fixture",GIT_COMMITTER_EMAIL="migration@example.invalid",
    GIT_AUTHOR_DATE="2026-12-27T00:00:00Z",GIT_COMMITTER_DATE="2026-12-27T00:00:00Z",
    GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull)
def git(root,*args,data=None,check=True):
    return subprocess.run(["git","-C",str(root),"-c","core.autocrlf=false","-c","core.hooksPath=/dev/null",
        "-c","merge.renames=true","-c","merge.conflictStyle=diff3",*args],input=data,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=check,env=ENV)
def output(root,*args):
    return git(root,*args).stdout
def rev(root,ref):
    return output(root,"rev-parse",ref).decode().strip()
def require(condition,label):
    if not condition:raise ValueError(label)
def digest(data):
    return hashlib.sha256(data).hexdigest()
def legacy_source(work):
    base=work/"legacy-original";base.mkdir();git(base,"init","-q")
    for tag in ("v0.9.2","v0.8.1"):
        git(base,"fetch","--depth=1",PINS["original_url"],f"refs/tags/{tag}:refs/tags/{tag}")
    require(rev(base,"v0.9.2^{}")==PINS["original_commit"],"original tag changed")
    wrapper=work/"fixed092";wrapper.mkdir()
    original=PINS["legacy_wrapper_base"]
    if git(ROOT,"cat-file","-e",original+"^{commit}",check=False).returncode:
        git(ROOT,"fetch","--depth=1","origin",original)
    data=output(ROOT,"archive","--format=tar",original,"tools","larp/shaders/replace")
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:") as archive:
        archive.extractall(wrapper,filter="data")
    # These are our already-reviewed, exact source stage scripts, not
    # source-tree instructions supplied by the new upstream.
    for stage in STAGES:
        subprocess.run([sys.executable,str(ROOT/"research"/stage/"stage.py"),"--copied-wrapper",str(wrapper)],
            cwd=ROOT,check=True)
    source=work/"legacy-source"
    subprocess.run([sys.executable,str(wrapper/"tools/prepare-vodka092.py"),"--vodka",str(base),"--out",str(source),
        "--ledger",str(work/"legacy-ledger.json")],cwd=ROOT,check=True)
    require(rev(source,"HEAD^{tree}")==PINS["legacy_source_tree"],"legacy source tree mismatch")
    return base,source
def prepare(out,base,source,ledger):
    require(not out.exists(),"destination must be new")
    out.mkdir(parents=True)
    git(out,"init","-q")
    git(out,"fetch","--depth=1",PINS["upstream_url"],
        "refs/tags/"+PINS["upstream_tag"]+":refs/tags/"+PINS["upstream_tag"])
    git(out,"fetch","--depth=1",str(base),"refs/tags/v0.9.2:refs/tags/original-v0.9.2")
    git(out,"fetch","--depth=1",str(source),"HEAD")
    original=rev(out,"original-v0.9.2^{}");continued=rev(out,PINS["upstream_tag"]+"^{}");legacy=rev(out,"FETCH_HEAD")
    require(original==PINS["original_commit"] and rev(out,original+"^{tree}")==PINS["original_tree"],"wrong original tree")
    require(continued==PINS["upstream_commit"] and rev(out,continued+"^{tree}")==PINS["upstream_tree"],"wrong Continued tree")
    require(rev(out,legacy+"^{tree}")==PINS["legacy_source_tree"],"wrong Legacy tree")
    c=git(out,"commit-tree",continued+"^{tree}","-p",original,data=b"Pinned Continued 1.1.2 tree\n").stdout.decode().strip()
    l=git(out,"commit-tree",legacy+"^{tree}","-p",original,data=b"Pinned verified Legacy 0.9.2 tree\n").stdout.decode().strip()
    require(c==PINS["synthetic_continued_commit"] and l==PINS["synthetic_legacy_commit"],"synthetic source roots changed")
    git(out,"update-ref","refs/heads/continued-pinned",c)
    git(out,"update-ref","refs/heads/legacy-pinned",l)
    git(out,"checkout","-b","migration-merge",c)
    merge=git(out,"merge","--no-ff","--no-commit",l,check=False)
    require(merge.returncode==1,"expected audited conflict state, not a buildable tree")
    require(digest(output(out,"ls-files","-u"))==PINS["initial_unmerged_stage_sha256"],"initial conflict fingerprints changed")
    subprocess.run([sys.executable,str(HERE/"apply_resolutions_01.py"),str(out)],check=True)
    require(output(out,"diff","--name-only","--diff-filter=U").decode()==(HERE/"remaining-01.txt").read_text(),"stage01 conflict list changed")
    require(digest(output(out,"ls-files","-s"))==PINS["stage01_index_sha256"],"stage01 source index changed")
    require(digest(output(out,"ls-files","-u"))==PINS["stage01_remaining_sha256"],"stage01 conflict stage changed")
    subprocess.run([sys.executable,str(HERE/"apply_resolutions_02.py"),str(out)],check=True)
    for step in ("02","03","04","05","06","07","08","09","10","11","12"):
        require(output(out,"diff","--name-only","--diff-filter=U").decode()==(HERE/f"remaining-{step}.txt").read_text(),f"stage{step} conflict list changed")
        require(digest(output(out,"ls-files","-s"))==PINS[f"stage{step}_index_sha256"],f"stage{step} source index changed")
        require(digest(output(out,"ls-files","-u"))==PINS[f"stage{step}_remaining_sha256"],f"stage{step} conflict stage changed")
        subprocess.run([sys.executable,str(HERE/f"apply_resolutions_{int(step)+1:02}.py"),str(out)],check=True)
    remaining=output(out,"diff","--name-only","--diff-filter=U").decode()
    require(remaining==(HERE/"remaining-13.txt").read_text(),"remaining conflicts changed")
    require(digest(output(out,"ls-files","-u"))==PINS["remaining_stage_sha256"],"remaining stage identity changed")
    require(digest(output(out,"ls-files","-s"))==PINS["stage13_index_sha256"],"stage13 source index changed")
    require(not remaining, "source still has conflicts")
    require(output(out,"write-tree").decode().strip()==PINS["stage13_source_tree"],"stage13 tree changed")
    subprocess.run([sys.executable,str(HERE/"apply_resolutions_14.py"),str(out)],check=True)
    require(digest(output(out,"ls-files","-s"))==PINS["partial_index_sha256"],"stage14 source index changed")
    merged=output(out,"write-tree").decode().strip()
    require(merged==PINS["merged_source_tree"],"merged source tree changed")
    subprocess.run([sys.executable,str(HERE/"verify_candidate_version.py"),str(out),PINS["candidate_version"]],check=True)
    # A standalone reproducible root exposes just the verified source tree
    # to the build runners, not the wrapper, user data, credentials or caches.
    build_root=git(out,"commit-tree",merged,data=b"Verified Continued merge source for compile checks\n").stdout.decode().strip()
    git(out,"update-ref","refs/heads/continued-ci-source",build_root)
    info=dict(PINS,remaining_paths=remaining.splitlines(),source_index_sha256=PINS["partial_index_sha256"],build_source_commit=build_root,
              production_ready=False,build_attempted=False,stage="continued112-three-way-14-no-experimental-bvh")
    ledger.write_text(json.dumps(info,indent=2)+"\n")
    print(json.dumps({k:info[k] for k in ("stage","upstream_commit","legacy_source_tree","initial_conflict_paths","resolved_conflict_paths","remaining_conflict_paths","source_index_sha256","production_ready")}))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--ledger",type=pathlib.Path,required=True)
    p.add_argument("--legacy-base",type=pathlib.Path)
    p.add_argument("--legacy-source",type=pathlib.Path)
    a=p.parse_args()
    if bool(a.legacy_base)!=bool(a.legacy_source):p.error("provide both legacy paths or neither")
    if a.legacy_base:
        prepare(a.out.resolve(),a.legacy_base.resolve(),a.legacy_source.resolve(),a.ledger.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix="continued112-") as d:
            base,source=legacy_source(pathlib.Path(d))
            prepare(a.out.resolve(),base,source,a.ledger.resolve())
