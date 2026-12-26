"""Batch exact GPU input readbacks and group same-source native PREP_FAST dispatches."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '58c07e5fede65296e9c90c75e587159c95cf0386'
BASE_WRAPPER = 'a60f6815cf8cbd9b875fd4afb129353a27f23ed4'
BASE_MANIFEST_SHA = '1c7998b76876e5343f3a4fe064692a07fa4a45b1bfd09ef75d29c402a1de9661'
PATCH = 'research/gpu-packed-readback-prep/packed-readback-prep.patch.gz'
PATCH_NAME = 'maintenance-gpu-packed-readback-prep.patch'
GZIP_SHA = 'b0226393de914280d7137873afa944948a403bed5e395822552c8d1b6e3dd22e'
PATCH_SHA = '2360752cb67560af9fe5d34e64fcf3f6db2a4f41a852d9318ac1d35d4028da46'
TREE = '729ca754fedc24ef887eaa6a75aac4897edd178e'
STAGE = 'isolated-gpu-packed-readback-prep'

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
