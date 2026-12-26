"""Opt-in exact live input admission and waste-free resident TLAS capture."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '483d3835bb38df45cb95ccb5ca9fa71b813af547'
BASE_WRAPPER = '6c17fcfd58e0c9f2e2fc1c998d2ac55133b51e6a'
BASE_MANIFEST_SHA = '4d73889fa34cc25935bf9061b4e3150483d628df16fae30a04f077f31c28b22a'
PATCH = 'research/private-bvh-live-input/live-input.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-live-input.patch'
GZIP_SHA = '387cf983d645b38d6912f9927e76b278902c3d10daba33d8a53dfb32a507e4b6'
PATCH_SHA = 'dd92faad6f00c5c05d935356a01bf742b05eb3587c66d171981df86149888c7e'
TREE = '9f213af65af9e90b7b4e22a9a4bdb2433ffeb2a6'
STAGE = 'isolated-private-bvh-live-input'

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
