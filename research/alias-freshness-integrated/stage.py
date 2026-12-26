"""Integrate the independently pixel-tested alias freshness repair."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '5ff80cdf591c70a953e3a6b2046ef965908bb08d'
BASE_WRAPPER = '3aa372615bf15951a4bf27be119ccc166591ded9'
BASE_MANIFEST_SHA = '2d8af4e5575436e7b525e0d9cf8859bd90575d18b2bc97799ab9874fb20b3555'
PATCH = 'research/alias-freshness-integrated/alias-freshness.patch.gz'
PATCH_NAME = 'maintenance-alias-freshness-integrated.patch'
GZIP_SHA = '80cf5d3f3edd5a569de57d3e2a7a6c31581027655b97a58d3d515dd90cc29df8'
PATCH_SHA = 'f71106a4f052e6dca1f962e69c82708e6c0db0c9bfe0b6c758004e27e57364b7'
TREE = '5e31978f3bfe441f75d0abfd0b28bf2b51e1b9b2'
STAGE = 'isolated-alias-freshness-integrated'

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
