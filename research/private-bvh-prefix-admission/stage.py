"""Admit oversized indexed geometry only with a bounded exact live prefix."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '4e178fceedeb07b899300fbfb42b1404fd97a272'
BASE_WRAPPER = 'a83f70804d2271ae53951122a24f88db53316e26'
BASE_MANIFEST_SHA = 'cf0123930eea5a4cb251fc076eb353ad3e2c856842240197ddd756fa428a666d'
PATCH = 'research/private-bvh-prefix-admission/prefix-admission.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-prefix-admission.patch'
GZIP_SHA = 'a83c597620a7b1fb6c34fcddcd2ba9f484db33e18ec512ec297fd7898a8a0730'
PATCH_SHA = 'a0701ade86a3af004ebf237b8047534d6f2c28a012585f5b187cce0fa1384cc9'
TREE = 'a950bc81fbefc529d65b5a28257650dcf81f9458'
STAGE = 'isolated-private-bvh-prefix-admission'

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
