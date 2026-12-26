"""Narrow Indexed 1070 Wine Xid 13 compatibility workaround."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '5387b2a5ef01bbbfc9ea4c019c8164ddb037457e'
BASE_WRAPPER = '57820c5f536c76c34891aa0d57705461faaf77f3'
BASE_MANIFEST_SHA = '9776a1c92e14ca50588c51f17f27548ce3697dcaf6593ed586047c887f12c374'
PATCH = 'research/pascal-cache-pin/cache-pin.patch.gz'
PATCH_NAME = 'maintenance-pascal-cache-pin.patch'
GZIP_SHA = 'e3742a486a28852c0ae5e134d266a357f749f687a471b9a7e5fa42ed47b5fc5e'
PATCH_SHA = '51638b7abea627c5d4606f06438dbfdc266a8e427759fee9dca1971cdb6ee8b6'
TREE = 'a7e853716365ec1ce3905df7dc40ca4a90dc22dd'
STAGE = 'isolated-pascal-cache-pin'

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
