import pathlib
import struct

files = sorted(pathlib.Path('.').glob('be9c-*.dxil'))
assert len(files) == 2
for p in files:
    data = p.read_bytes()
    n = struct.unpack_from('<I', data, 28)[0]
    parts = [data[o:o + 4] for o in struct.unpack_from('<' + 'I' * n, data, 32)]
    assert data[:4] == b'DXBC' and b'DXIL' in parts and b'RTS0' not in parts
    print(p, parts)
