"""Narrow GTX 1070 Wine Xid 13 compatibility workaround."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '9f213af65af9e90b7b4e22a9a4bdb2433ffeb2a6'
BASE_WRAPPER = 'e4cf4faa2781cb2168f7293c3413892a349ac51a'
BASE_MANIFEST_SHA = 'ef626b236398824c18edaeeab3f0d4cda09c1e1ae4c923ee2f8c9b6e3fc9c3dc'
PATCH = 'research/pascal-wine-xid13/xid13.patch.gz'
PATCH_NAME = 'maintenance-pascal-wine-xid13.patch'
GZIP_SHA = 'f8867e3df504d4a6a1fd6182b0e04d93307ae3cecbc599f93a1982f4c381f3df'
PATCH_SHA = '83300bb5ecd1ac8f682dd884e3059f3edd793e1747efed0d4fb6736d571570af'
TREE = '350901bb3fd977e6a56e5c95a7e53da2ad1fea6c'
STAGE = 'isolated-pascal-wine-xid13'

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
