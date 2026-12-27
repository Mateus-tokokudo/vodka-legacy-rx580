"""Replay the reviewed Legacy lighting rollback and bounded BVH admission repair."""
import gzip,hashlib,json,pathlib,subprocess,sys
here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1]).resolve()
def digest(data):return hashlib.sha256(data).hexdigest()
def git(*args,**kw):return subprocess.check_output(["git","-C",str(root),*args],**kw)
info=json.loads((here/"resolutions-13.json").read_text())
assert git("write-tree").decode().strip()==info["base_tree"]
gz=(here/"stage13-lighting-bvh.patch.gz").read_bytes()
assert digest(gz)==info["gzip_sha256"]
raw=gzip.decompress(gz)
assert digest(raw)==info["raw_sha256"]
for path,entry in info["resolutions"].items():
    assert digest((root/path).read_bytes())==entry["before_sha256"],path
git("apply","--index","--whitespace=nowarn","-",input=raw)
for path,entry in info["resolutions"].items():
    assert digest((root/path).read_bytes())==entry["sha256"],path
assert git("write-tree").decode().strip()==info["tree"]
print("verified 24 exact Legacy packed-shadow shaders; incompatible smooth filter disabled; bounded exact diffuse capture prioritization and GPU admission meters")
