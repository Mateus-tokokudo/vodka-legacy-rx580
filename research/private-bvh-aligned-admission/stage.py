"""Resident BVH exact aligned index prefix and verified-input byte debit."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '1c68d25c8a00c17a66b68c01b5f1c4fa93cd0e9d'
BASE_WRAPPER = '395b1d28319245944be343e776ce873b27b17581'
BASE_MANIFEST_SHA = 'ef912d8c594535c8c81c7a48349f7308cfc1f089fcf16560540da2742ce5e973'
PATCH = 'research/private-bvh-aligned-admission/aligned-admission.patch.gz'
PATCH_NAME = 'private-bvh-aligned-admission.patch'
GZIP_SHA = '224ffbee328dad7707de7df94205ab8b952852c67ee04f9cd54d1cd6c961f2bb'
PATCH_SHA = 'ebe10f938046ee0d97f5ab2d7170f46137961b33f4733f3cb50b29eda10babf7'
TREE = '5d1ca06ac1599165d2396a357b7009ec07baa9ad'
STAGE = 'isolated-private-bvh-aligned-admission'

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
