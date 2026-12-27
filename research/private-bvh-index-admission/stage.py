"""Admit only complete fixed-width index triples in an exact live piece."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = 'a950bc81fbefc529d65b5a28257650dcf81f9458'
BASE_WRAPPER = 'fb70c43b90c535a2a6d38497992ca6e1f0159e4b'
BASE_MANIFEST_SHA = '40f30827ce55da7eb904548b00a1c76184e535d66177b7055291502cb229ead8'
PATCH = 'research/private-bvh-index-admission/index-admission.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-index-admission.patch'
GZIP_SHA = 'f052682516d1b91f68c9ec37f17d18bb73fe0837ebdf0a41ddd0af1a49f00cab'
PATCH_SHA = '1208f7698001e3d548ec43dae7b8e94407c6cf0d812662ed9f3c4e9b22a61672'
TREE = '137ec8b4817d889f55e8ad861678bf54e6a563c1'
STAGE = 'isolated-private-bvh-index-admission'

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
