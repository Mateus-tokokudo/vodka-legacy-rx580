"""Build independently proved title opaque BLAS trees entirely on GPU and join their private headers."""
import argparse, gzip, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'tools/vodka092_candidate/manifest.json'
BASE = '300cd2be180b192a916d74977c91274fa99824c2'
BASE_WRAPPER = 'a04ff0f9cf9b0a8614b1adedf4cbb717d1129cae'
BASE_MANIFEST_SHA = '8f89acd0f8c8227015718bf897c63029ce3967f3412cb6d9a91fa35bb664626b'
PATCH = 'research/private-bvh-gpu-builder/resident-gpu-blas.patch.gz'
PATCH_NAME = 'maintenance-private-bvh-gpu-builder.patch'
GZIP_SHA = '9c2c795b72241ecee4bf23a4f673e8189d24d2d6035e17949a30e96ca6d62c81'
PATCH_SHA = '369860525b21398ee20b52397b6ceabc08e5f332b304387d0527effe7213a2a4'
TREE = 'b8ba5ccac9bdf587f39275c3d8f83a27ab8b0dfa'
STAGE = 'isolated-private-bvh-gpu-builder'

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
