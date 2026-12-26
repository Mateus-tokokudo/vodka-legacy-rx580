"""Extend exact GTX 1070 Wine workaround to separately reported autofocus fault."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'a7e853716365ec1ce3905df7dc40ca4a90dc22dd'
BASE_WRAPPER = 'fdcc47a3c4397d97a12573db102327901d0a3f29'
BASE_MANIFEST_SHA = 'f0038a79c8c481beccaeade1351c55d1f4f51b4b93945c8800a981463ace8e33'
PATCH = 'research/pascal-autofocus/autofocus.patch.gz'
PATCH_NAME = 'maintenance-pascal-autofocus.patch'
GZIP_SHA = 'd30e4debb67d0455ea940a2f309d0acaa3deb11cce28ca9e640667fee26b54d2'
PATCH_SHA = 'd372c4c7a8b36dbef9ea8881c16519583a25543ad2833867dba94caefea3ee51'
TREE = '4e178fceedeb07b899300fbfb42b1404fd97a272'
STAGE = 'isolated-pascal-autofocus'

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
