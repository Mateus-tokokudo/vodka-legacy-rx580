"""Use the existing vendor-owned Wine probe for grouped mesh prep."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'b8ba5ccac9bdf587f39275c3d8f83a27ab8b0dfa'
BASE_WRAPPER = 'cf322eb57516c486a2c936b9f2c07e37851c9021'
BASE_MANIFEST_SHA = '851e7e3da8ac4b6d9603227d7765ba6cbf5eff65af5948d6cedd9f3f8919a602'
PATCH = 'research/mesh-vendor-policy/mesh-vendor-policy.patch.gz'
PATCH_NAME = 'maintenance-mesh-vendor-policy.patch'
GZIP_SHA = '5da3cccf8d15713641290a96f48ab36c9a3ad737cd30c9b3db4718d3129cbcbd'
PATCH_SHA = '42710141a8b2af1cbef40fef75b50373c7c0649b671a639083235a8fbd475d46'
TREE = '5ff80cdf591c70a953e3a6b2046ef965908bb08d'
STAGE = 'isolated-mesh-vendor-policy'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def tracked_bytes(path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + path])

def stage(wrapper, read=tracked_bytes):
    copied = (wrapper.resolve() / MANIFEST).resolve()
    if copied.is_relative_to(ROOT.resolve()):
        raise ValueError('refusing to mutate live wrapper or its files')
    raw = copied.read_bytes()
    if digest(raw) != BASE_MANIFEST_SHA:
        raise ValueError('copied cumulative manifest SHA256 mismatch')
    manifest = json.loads(raw)
    if manifest['source_tree'] != BASE or manifest['production_ready']:
        raise ValueError('wrong cumulative source')
    dest = copied.parent / PATCH_NAME
    if dest.exists() or any(p['name'] == PATCH_NAME for p in manifest['post_patches']):
        raise ValueError('duplicate patch')
    zipped = read(PATCH)
    if digest(zipped) != GZIP_SHA:
        raise ValueError('patch archive digest mismatch')
    patch = gzip.decompress(zipped)
    if digest(patch) != PATCH_SHA:
        raise ValueError('patch digest mismatch')
    dest.write_bytes(patch)
    manifest['post_patches'].append(dict(name=PATCH_NAME, sha256=PATCH_SHA, source_tree=TREE))
    manifest.update(source_tree=TREE, candidate=True, production_ready=False,
                    compact_experiment=False, maintenance_stage=STAGE,
                    hardware_test_base=BASE, hardware_test_wrapper=BASE_WRAPPER)
    copied.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(f'Isolated next source {TREE}')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--copied-wrapper', type=Path, required=True)
    stage(p.parse_args().copied_wrapper)
