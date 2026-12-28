"""Verify the two adjacent recorded gathers and their temporal reader, offline."""
import argparse
import collections
import itertools
import json
import pathlib
import runpy

P = runpy.run_path(str(pathlib.Path(__file__).resolve().parents[1] / "continued-112/probe-lineage.py"))
PROGRAMS = ("compute:2dc364df5d3278b8", "compute:940c2635dc1312f4", P["TEMP"])
# title table indices and captured DXGI storage formats
CHANNELS = ((12, 11, 26), (14, 15, 42), (11, 6, 62))


def unique(items):
    items = list(items)
    if len(items) != 1:
        raise ValueError(f"expected one binding, found {len(items)}")
    return items[0]


def verify(group, channel, pixels):
    src, dst, fmt = channel
    if tuple(e["program"] for e in group) != PROGRAMS:
        raise ValueError("missing, extra or reordered execution")
    orders = [e["order"] for e in group]
    if len({order[:3] for order in orders}) != 1 or not (
        orders[0][3] + 1 == orders[1][3] == orders[2][3] - 1
    ):
        raise ValueError("expected consecutive positions in one submitted list")
    if len({e["record_frame"] for e in group}) != 1 or len({e["id"] for e in group}) != 3:
        raise ValueError("ambiguous recording")
    reader = unique(c for c in group[2]["copies"]
                    if c["role"] == "in" and c["place"] == f"compute t1+{dst} srv")
    if reader["format"] != fmt or reader["footprint"] != fmt:
        raise ValueError("unexpected storage format")
    if not all(int(reader[k], 16) for k in ("resource", "host")):
        raise ValueError("null resource")
    chain = []
    for event in group[:2]:
        for role in ("in", "out"):
            c = unique(c for c in event["copies"]
                       if c["role"] == role and c["place"] == f"compute t1+{src} uav")
            if any(c[k] != reader[k] for k in P["SHAPE"]):
                raise ValueError("resource or layout mismatch")
            if role == "out":
                unique(other for other in event["copies"] if other["role"] == "out"
                       and (other["host"] == c["host"] or other["resource"] == c["resource"]))
            chain.append(c)
    chain.append(reader)
    files = [c["outcome"] for c in chain]
    if not all(s.startswith("file ") for s in files) or len(set(files)) != 5:
        raise ValueError("missing, refused or reused readback")
    a, b, c, d, e = map(pixels, chain)
    if b != c or d != e:
        raise ValueError("byte discontinuity")
    step = P["audit"]["BPP"][fmt]

    def changed(x, y):
        return sum(x[i:i+step] != y[i:i+step] for i in range(0, len(x), step))

    return dict(status="continuous", first_changed=changed(a, b), second_changed=changed(c, d),
                pixels=len(e)//step, host=reader["host"], resource=reader["resource"])


def read_chain(folder, packs, group, channel):
    spans = collections.defaultdict(list)

    def pixels(copy):
        name = copy["outcome"][5:]
        path = P["audit"]["inside"](folder, name)
        if path.is_file():
            start, end = 0, path.stat().st_size
        else:
            if name not in packs:
                raise ValueError("missing readback")
            pack, start, size, *_ = packs[name]
            path = P["audit"]["inside"](folder, pack)
            end = start + size
        if any(start < right and left < end for left, right in spans[path]):
            raise ValueError("overlapping readback storage")
        spans[path].append((start, end))
        return P["plain_pixels"](folder, packs, copy)

    return verify(group, channel, pixels)


def inspect(folder):
    folder = folder.resolve()
    packs, events = P["read"](folder)
    rows = []
    for frame, events_in_frame in itertools.groupby(events, lambda e: e["frame"]):
        group = list(events_in_frame)
        for channel in CHANNELS:
            row = dict(frame=frame, gather=channel[0], temporal=channel[1],
                       executions=[e["id"] for e in group])
            try:
                row.update(read_chain(folder, packs, group, channel))
            except (ValueError, OSError) as exc:
                row.update(status="unverified", reason=str(exc))
            rows.append(row)
    return dict(rows=rows, counts=dict(collections.Counter(r["status"] for r in rows)),
                boundary="Recorded continuity only. Unchanged bytes do not exclude a write.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=pathlib.Path)
    print(json.dumps(inspect(parser.parse_args().capture), indent=2))
