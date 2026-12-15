# UV Max Power - Layout tab, Check Padding: the places where two shells lie closer than the Shell
# padding (+ an offset), as UV vertices to select. Measured outline to outline: each border UV
# against the border edges of the other blocks, so two parallel edges close together are found
# too. Shells of a group are checked against each other (they need the padding too).
# Shells that overlap (15/12, whatever the check boxes at the top of the panel say):
#  - laid on each other on purpose (build_clusters auto: the same shape stacked, or a shell wholly
#    inside a bigger one): fine;
#  - the same shape lying exactly on each other (a stack, mirror copies too): fine, one block;
#  - the same shape within 1% of the box but not exactly on each other: "stack not aligned" (Stack
#    Similar puts each UV exactly on its pair);
#  - anything else (other shapes, or a copy moved more than that): "overlap", always reported.
# The same shape = UVMaxPower_Similar.match, the one test Stack Similar uses too.
# Python 2 and 3, no numpy needed.
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put MAX_Collections on sys.path
    # (UVMaxPower is a package there), then load the whole tool and open it (UVMaxPowerLib.mel).
    # Imported as a module: skipped.
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections"
    if _root not in _sys.path:
        _sys.path.append(_root)
    _mel.eval('source "' + _root + '/UVMaxPower/UVMaxPowerLib.mel"')

import math
import time

from UVMaxPower.UVMaxPower_Blocks import scope
from UVMaxPower.UVMaxPower_Shells import _plural, _read_all, _triangles, build_clusters, shells_overlap
from UVMaxPower.UVMaxPower_Similar import STACK_TOL, Shape, in_place, match

ALIGNED_PX = 0.1   # a stack whose paired UVs are this close (pixels of the map) lies exactly on itself


def _shape(s, data):
    _fn, us, vs = data[s.mesh]
    return Shape([uvs for _f, uvs in s.faces], lambda u: (us[u], vs[u]))


def sort_overlaps(cluster, data, map_size):
    """Shells lying on each other (one cluster of build_clusters auto): (stacks not aligned, shells
    that overlap another shape). A stack = shells of the same shape within 1% of the box of the first
    one; aligned when every paired UV is within ALIGNED_PX."""
    kinds = []                         # [first Shape, [shell, ...], aligned]
    for s in cluster:
        shape = _shape(s, data)
        for kind in kinds:
            m = match(shape, kind[0])
            if m is not None:
                d = in_place(m, shape, kind[0])
                if d <= STACK_TOL * kind[0].size:
                    kind[1].append(s)
                    if d > ALIGNED_PX / float(map_size):
                        kind[2] = False
                    break
        else:
            kinds.append([shape, [s], True])
    loose = [k for k in kinds if len(k[1]) > 1 and not k[2]]
    other = [s for k in kinds for s in k[1]] if len(kinds) > 1 else []
    return loose, other


def _border(shell):
    """Border edges (uv a, uv b) of a shell: edges used by one face only."""
    count = {}
    for _f, uvs in shell.faces:
        n = len(uvs)
        for i in range(n):
            a, b = uvs[i], uvs[(i + 1) % n]
            if a != b:
                k = (a, b) if a < b else (b, a)
                count[k] = count.get(k, 0) + 1
    return [k for k, c in count.items() if c == 1]


def _dist2(px, py, ax, ay, bx, by):
    """Squared distance from point p to segment ab."""
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy
    t = 0.0 if ll <= 0.0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / ll))
    ex, ey = ax + t * dx - px, ay + t * dy - py
    return ex * ex + ey * ey


def _ranges(ids):
    out, ids = [], sorted(ids)
    i = 0
    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
            j += 1
        out.append("%d" % ids[i] if i == j else "%d:%d" % (ids[i], ids[j]))
        i = j + 1
    return out


def close_uvs(clusters, data, t, slack):
    """(hits, pairs): the border UVs (mesh, uv) of a cluster closer than t (UV units, less the slack)
    to the border of another one, with the two UVs of that other edge; the pairs of cluster
    numbers they are between."""
    hits, pairs = set(), set()
    edges, points = [], []
    for cid, cl in enumerate(clusters):
        for s in cl:
            _fn, us, vs = data[s.mesh]
            ends = set()
            for a, b in _border(s):
                edges.append((cid, s.mesh, a, b, us[a], vs[a], us[b], vs[b]))
                ends.add(a)
                ends.add(b)
            for a in ends:
                points.append((cid, s.mesh, a, us[a], vs[a]))
    if not edges or t <= 0:
        return hits, pairs
    lengths = sorted(math.hypot(e[6] - e[4], e[7] - e[5]) for e in edges)
    cell = max(t, lengths[len(lengths) // 2], 1e-6)
    grid = {}
    for i, e in enumerate(edges):
        x0, x1 = int(math.floor(min(e[4], e[6]) / cell)), int(math.floor(max(e[4], e[6]) / cell))
        y0, y1 = int(math.floor(min(e[5], e[7]) / cell)), int(math.floor(max(e[5], e[7]) / cell))
        for gx in range(x0, x1 + 1):
            for gy in range(y0, y1 + 1):
                grid.setdefault((gx, gy), []).append(i)
    tol = max(t - slack, 0.0)
    tt = tol * tol
    for cid, mesh, a, px, py in points:
        gx, gy = int(math.floor(px / cell)), int(math.floor(py / cell))
        seen = set()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in grid.get((gx + dx, gy + dy), ()):
                    if i in seen:
                        continue
                    seen.add(i)
                    e = edges[i]
                    if e[0] == cid:
                        continue
                    if _dist2(px, py, e[4], e[5], e[6], e[7]) < tt:
                        hits.add((mesh, a))
                        hits.add((e[1], e[2]))
                        hits.add((e[1], e[3]))
                        pairs.add((min(cid, e[0]), max(cid, e[0])))
    return hits, pairs


def find_padding(data, shells, gap_px, map_size):
    """What Check Padding finds, for check_padding and the Check tab (one place): {'near': border
    UVs (mesh, uv) closer than gap_px to another block, 'pairs': block pairs, 'overlap': [Shell]
    lying on another shape, 'loose': [[Shell]] stacks not exactly on each other, 't': gap in UV}.
    Shells lying on each other are one block; a stack is fine, other shapes on top are reported
    (the panel's check boxes no longer change this: 15/12)."""
    clusters = build_clusters(shells, data, groups=None, auto="overlap")
    overlap, loose = [], []
    for cl in clusters:
        if len(cl) < 2:
            continue
        # laid on purpose (stacks, a shell inside a bigger one): one block; its stacks of the same
        # shape must still lie exactly on each other
        blocks = build_clusters(cl, data, groups=None, auto=True)
        for b in blocks:
            if len(b) > 1:
                loose.extend(k[1] for k in sort_overlaps(b, data, map_size)[0])
        if len(blocks) < 2:
            continue
        # shells of two different blocks lying on each other: a slip, reported
        owner = dict((id(s), k) for k, b in enumerate(blocks) for s in b)
        tris = [_triangles(s, data[s.mesh][1], data[s.mesh][2]) for s in cl]
        hit = set()
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                if owner[id(cl[i])] != owner[id(cl[j])] and shells_overlap(tris[i], cl[i].bbox, tris[j], cl[j].bbox):
                    hit.update((i, j))
        overlap.extend(cl[i] for i in sorted(hit))
    t = float(gap_px) / float(map_size)
    near, pairs = set(), set()
    if t > 0 and len(clusters) > 1:
        # Maya UVs are float32: a gap of exactly the limit reads a hair under it
        near, pairs = close_uvs(clusters, data, t, 0.01 / float(map_size))
    return {"near": near, "pairs": pairs, "overlap": overlap, "loose": loose, "t": t}


def check_padding(padding_px=8, offset_px=0, map_size=2048, auto=True):
    """'message' or 'message\\n<uv components>': the border UVs of a block (shell, or shells lying
    on each other) closer than padding_px + offset_px pixels of map_size to the border of another
    block, with the two UVs of that other border edge; plus the border UVs of shells that overlap
    another shape and of stacks not exactly on each other (sort_overlaps). auto: not used any more
    (kept for old calls). Selection: those meshes / shells only (nothing selected: the scene)."""
    start = time.time()
    gap_px = float(padding_px) + float(offset_px)
    meshes, keep = scope()
    if not meshes:
        return "No meshes to check."
    data, shells = _read_all(meshes)
    if keep is not None:
        shells = [s for s in shells if keep(s)]
    if len(shells) < 2:
        return "Select 2 or more UV shells (or meshes) to check."
    found = find_padding(data, shells, gap_px, map_size)
    pairs, t = found["pairs"], found["t"]
    overlap, loose = len(found["overlap"]), len(found["loose"])
    hits = set(found["near"])
    for s in found["overlap"] + [s for k in found["loose"] for s in k]:
        for a, b in _border(s):
            hits.add((s.mesh, a))
            hits.add((s.mesh, b))
    seconds = time.time() - start
    if not hits:
        if t <= 0:
            return "Check Padding: Shell padding %g %+d px = %g px, no gap to check." % (
                float(padding_px), int(offset_px), gap_px)
        return "Check Padding: all shells at least %g px apart (%s, %.1f s)." % (gap_px, _plural(len(shells), "shell"), seconds)
    blocks = set(c for p in pairs for c in p)
    parts = []
    if pairs:
        parts.append("%s closer than %g px between %s" % (_plural(len(hits), "UV"), gap_px, _plural(len(blocks), "block")))
    if overlap:
        parts.append("%s partly overlap another shell (not stacked, not inside it)" % _plural(overlap, "shell"))
    if loose:
        parts.append("%s not exactly on each other (Stack Similar aligns them)" % _plural(loose, "stack"))
    msg = "Check Padding: %s (%.1f s)." % ("; ".join(parts), seconds)
    by_mesh = {}
    for m, uv in hits:
        by_mesh.setdefault(m, set()).add(uv)
    comps = ["%s.map[%s]" % (m, r) for m in sorted(by_mesh) for r in _ranges(by_mesh[m])]
    return msg + "\n" + " ".join(comps)
