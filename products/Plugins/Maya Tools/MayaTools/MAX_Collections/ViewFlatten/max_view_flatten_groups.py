# MAX View Flatten - groups: which points are near each other on the screen (Multi Point).
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _sys.path.insert(0, _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ViewFlatten")
    import max_view_flatten as _tool
    _tool.open_view_flatten()

import math

from max_view_flatten_base import FlattenError

JUMP = 2.5          # auto: the gap between groups is at least this many times the gaps inside them
MOST = 3000         # auto: more points than this would take too long


def _links(flat):
    """The shortest lines that join all points: [(length, i, j)], shortest first."""
    left = dict((i, (float('inf'), 0)) for i in range(1, len(flat)))
    out, now = [], 0
    while left:
        x, y = flat[now]
        best = None
        for i, (d, j) in left.items():
            e = math.hypot(flat[i][0] - x, flat[i][1] - y)
            if e < d:
                d, j = e, now
                left[i] = (d, j)
            if best is None or d < best[0]:
                best = (d, j, i)
        out.append(best)
        now = best[2]
        del left[now]
    return sorted(out)


def _auto(flat):
    """The lines inside the groups: up to the biggest jump in length. Points on the same place (seen in
    depth) say nothing about the gaps."""
    if len(flat) > MOST:
        raise FlattenError('too many points to find the groups, type a Group distance.')
    links = _links(flat)
    size = max(max(f[i] for f in flat) - min(f[i] for f in flat) for i in (0, 1))
    same = max(1e-5, 1e-6 * size)
    jumps = [(links[i + 1][0] / links[i][0], i) for i in range(len(links) - 1) if links[i][0] > same]
    if not jumps or max(jumps)[0] < JUMP:
        raise FlattenError('the points are spaced too evenly to find groups, type a Group distance.')
    return links[:max(jumps)[1] + 1]


def _within(flat, dist):
    """Lines between all points closer than dist."""
    cells = {}
    for i, (x, y) in enumerate(flat):
        cells.setdefault((int(math.floor(x / dist)), int(math.floor(y / dist))), []).append(i)
    for (x, y), here in cells.items():
        for near in ((x, y), (x + 1, y), (x - 1, y + 1), (x, y + 1), (x + 1, y + 1)):
            for i in here:
                for j in cells.get(near, ()):
                    d = math.hypot(flat[i][0] - flat[j][0], flat[i][1] - flat[j][1])
                    if i != j and d <= dist:
                        yield d, i, j


def _join(items, pairs):
    """Lists of items: 2 items of a pair (also through others) end up in the same list."""
    top = dict((i, i) for i in items)

    def find(i):
        while top[i] != i:
            top[i] = top[top[i]]
            i = top[i]
        return i
    for i, j in pairs:
        top[find(i)] = find(j)
    out = {}
    for i in items:
        out.setdefault(find(i), []).append(i)
    return list(out.values())


def groups(flat, dist=0.0):
    """Lists of point numbers, a point near nobody is a list of 1. dist: cm, 0 = found from the gaps."""
    return _join(range(len(flat)), ((i, j) for _, i, j in (_within(flat, dist) if dist > 0 else _auto(flat))))


def edge_pieces(fn, edge_ids):
    """Edges sharing a point are one piece: [sorted vertex numbers] per piece. fn: the MFnMesh."""
    pairs = [fn.getEdgeVertices(e) for e in set(edge_ids)]
    return [sorted(p) for p in _join(sorted(set(v for ab in pairs for v in ab)), pairs)]
