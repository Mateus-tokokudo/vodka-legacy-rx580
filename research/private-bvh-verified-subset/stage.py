"""Preserve independently verified opaque geometry subsets and exact GPU transforms."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'a5b5c42dcd4ba9a4b272040ddb77bd7c1bd4e141'
BASE_WRAPPER = 'd1d4566fcc8a558a785c8a0b11b03f5013b044f7'
BASE_MANIFEST_SHA = 'b373126f5c43788d1e90844a55b142fdd0614129ce00039daed9e3c390dc9b05'
PATCH = 'research/private-bvh-verified-subset/geometry-subset.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-verified-subset.patch'
GZIP_SHA = '7edeedc4bc2f8bd15446b4ccb60864309db3fefd53f5a6f1f10fba4a13535830'
PATCH_SHA = 'f3b012d12c7114a2cfeb82a1da7cad91811aac06bb610efff1e952d4b09bfd23'
TREE = '58c07e5fede65296e9c90c75e587159c95cf0386'
STAGE = 'isolated-private-bvh-verified-subset'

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
