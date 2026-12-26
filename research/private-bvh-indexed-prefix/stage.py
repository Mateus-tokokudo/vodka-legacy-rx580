"""Narrow Indexed 1070 Wine Xid 13 compatibility workaround."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '350901bb3fd977e6a56e5c95a7e53da2ad1fea6c'
BASE_WRAPPER = 'dd79a4eab4017a6909303b47a67a955655a044f4'
BASE_MANIFEST_SHA = '3799b20b5ded0602fd0f0e05e3d47ba700d8975cdf6763880dceb75936038dbf'
PATCH = 'research/private-bvh-indexed-prefix/indexed-prefix.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-indexed-prefix.patch'
GZIP_SHA = 'f1d07a87d9bbf8f6b403b4fa59a863325831d63ebf0143905918dadfa6d3dc03'
PATCH_SHA = 'e28b2af300c10768cd26cdccd84f49dc334084b22820aa4d7597c21e3025774f'
TREE = '5387b2a5ef01bbbfc9ea4c019c8164ddb037457e'
STAGE = 'isolated-private-bvh-indexed-prefix'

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
