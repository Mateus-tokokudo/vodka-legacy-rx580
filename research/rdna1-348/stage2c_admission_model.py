"""Independent integer model of the published Stage 2C v2 admission rules.
No imported contributor code, no game or GPU execution.
"""
from dataclasses import dataclass

MIB = 1 << 20
ARENA = 192 * MIB
HEADER = 4096
STRIDE = 4096

def aligned(n):
    return (n + 255) & ~255

@dataclass(frozen=True)
class Draw:
    hwm: int
    actual: int

    def estimated_bytes(self):
        if self.hwm == 0:
            return min(aligned(64 * STRIDE), 512 << 10, ARENA // 2)
        return min(aligned(self.hwm * STRIDE), ARENA // 2)

    def capacity(self):
        return min((ARENA // 2) // STRIDE, 65535)

    def reserved_bound(self):
        return aligned(self.capacity() * STRIDE)

def check(name, draws):
    estimate = HEADER + sum(d.estimated_bytes() for d in draws)
    actual = HEADER + sum(aligned(min(d.actual, d.capacity()) * STRIDE)
                          for d in draws)
    assert estimate <= ARENA < actual
    cursor = HEADER
    lost_groups = 0
    for d in draws:
        requested = min(d.actual, d.capacity())
        fit = min(requested, max(ARENA - cursor, 0) // STRIDE)
        lost_groups += requested - fit
        cursor += aligned(requested * STRIDE)
    assert lost_groups > 0
    # A reservation is a proof only if it covers every permitted command.
    hard_bound = HEADER + sum(d.reserved_bound() for d in draws)
    assert hard_bound >= actual
    assert hard_bound > ARENA
    print(f"{name}: estimated={estimate} required={actual} "
          f"arena={ARENA} lost_groups={lost_groups}; hard bound rejects")

def assert_safe_bound():
    # A bound-admitted one-draw batch plus header is always safe for this ABI.
    d = Draw(0, 65535)
    assert HEADER + d.reserved_bound() <= ARENA
    for n in (0, 1, 63, 64, 4096, d.capacity(), 65535):
        assert aligned(min(n, d.capacity()) * STRIDE) <= d.reserved_bound()

if __name__ == "__main__":
    check("cold", [Draw(0, 4096)] * 16)
    check("warm growth", [Draw(64, 4096)] * 16)
    assert_safe_bound()
