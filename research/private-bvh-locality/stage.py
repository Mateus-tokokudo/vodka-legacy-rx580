"""Opt-in tile-local Morton sorting of actual GPU BLAS leaf references."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '690cf3956c024fb85856064d746d9cead22ffc9c'
BASE_WRAPPER = 'd1051d390bb36b970c083280f56ecb96ac8c7ecf'
BASE_MANIFEST_SHA = '88202a319d4a96b7d577861cdff41cd4cbb64d1f34a057390b3416315e419208'
PATCH = 'research/private-bvh-locality/locality.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-locality.patch'
GZIP_SHA = 'f38b614fb780eb9658e43b3b1a07e9e7178d720a26cc85b4afb55b8477d7d82b'
PATCH_SHA = 'fe6a40d3d0aa5e0d938a121ebdfc8df5073337a65c8c23927b9c6667dc795471'
TREE = 'c9c00e20b7cfbf6512c90840c16ea9d0b1aeb30b'
STAGE = 'isolated-private-bvh-locality'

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
