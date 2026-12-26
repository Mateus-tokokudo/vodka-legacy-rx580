"""Group distinct exact SRVs in native PREP_FAST while preserving scalar semantics."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '729ca754fedc24ef887eaa6a75aac4897edd178e'
BASE_WRAPPER = '385dfae159929cf43b1b3438496c7036e18623a1'
BASE_MANIFEST_SHA = '73d517d46370cafef2d377c857700e9ab5ea8cad92a11cdeb9038a298b4e74d0'
PATCH = 'research/mesh-mixed-prep/mixed-prep.patch.gz'
PATCH_NAME = 'maintenance-mesh-mixed-prep.patch'
GZIP_SHA = 'a9126bba43cd1a3028f76d85e34e3c8422ddebeaa6a5585465ed66d134158ad7'
PATCH_SHA = '4a39e1cbf107196c19f09ae60746c66a24507a1b2460be62a98626b5c96e00cc'
TREE = '300cd2be180b192a916d74977c91274fa99824c2'
STAGE = 'isolated-mesh-mixed-prep'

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
