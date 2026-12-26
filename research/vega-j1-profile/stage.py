"""Narrow native Vega J1 candidate defaults based on real community measurements."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '5e31978f3bfe441f75d0abfd0b28bf2b51e1b9b2'
BASE_WRAPPER = '0a7a9e590bc3ac01c1f1b85d5f225f2005003c0e'
BASE_MANIFEST_SHA = '7f40a56598c3bce214ed8ac7f1a4d85e71c69612b91e8733a1449fff8b8393f2'
PATCH = 'research/vega-j1-profile/j1.patch.gz'
PATCH_NAME = 'maintenance-vega-j1-profile.patch'
GZIP_SHA = '6ac71ff53dfd357d558630220d032746564d2cedf229b6fe9a98aa0274c4c573'
PATCH_SHA = '5600b27fd99393c38abadfae9b81b9b8357aadaa7c979d38fc8affecf4860c7a'
TREE = '690cf3956c024fb85856064d746d9cead22ffc9c'
STAGE = 'isolated-vega-j1-profile'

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
