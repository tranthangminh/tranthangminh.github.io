# UV Max Power - Layout tab, Check Padding: the places where two shells lie closer than the Shell
# padding (+ an offset), as UV vertices to select. Measured outline to outline: each border UV
# against the border edges of the other blocks, so two parallel edges close together are found
# too. Shells that overlap move as one block when "Overlapping shells move as one block" is on (as
# in Layout): their gaps are not checked; with it off, overlapping shells are reported.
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

import maya.cmds as cmds

from UVMaxPower.UVMaxPower_Shells import (_faces_of, _mesh_transforms, _plural, _read_all,
                                          _selected_meshes, build_clusters)


def _scope():
    """(meshes, shells filter) of the selection; nothing selected: every mesh of the scene."""
    meshes = _selected_meshes()
    if not meshes:
        shapes = cmds.ls(type="mesh", noIntermediate=True, long=True) or []
        return sorted(_mesh_transforms(shapes)), None
    selection = cmds.ls(selection=True, long=True) or []
    comps = [x for x in selection if "." in x]
    if not comps:
        return meshes, None
    picked = _faces_of(comps)
    whole = _mesh_transforms([x for x in selection if "." not in x])
    return meshes, lambda s: s.mesh in whole or any((s.mesh, f) in picked for f, _u in s.faces)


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


def check_padding(padding_px=8, offset_px=0, map_size=2048, auto=True):
    """'message' or 'message\\n<uv components>': the border UVs of a block (shell, or shells that
    overlap when auto) closer than padding_px + offset_px pixels of map_size to the border of
    another block, with the two UVs of that other border edge. Selection: those meshes / shells
    only (nothing selected: the scene)."""
    start = time.time()
    gap_px = float(padding_px) + float(offset_px)
    meshes, keep = _scope()
    if not meshes:
        return "No meshes to check."
    data, shells = _read_all(meshes)
    if keep is not None:
        shells = [s for s in shells if keep(s)]
    if len(shells) < 2:
        return "Select 2 or more UV shells (or meshes) to check."
    clusters = build_clusters(shells, data, groups=None, auto=bool(auto))
    hits = set()
    overlap = 0
    if not auto:
        # overlapping shells (Layout keeps them apart when the option is off): all their border UVs
        for cl in build_clusters(shells, data, groups=None, auto=True):
            if len(cl) > 1:
                overlap += len(cl)
                for s in cl:
                    for a, b in _border(s):
                        hits.add((s.mesh, a))
                        hits.add((s.mesh, b))
    t = gap_px / float(map_size)
    pairs = set()
    if t > 0 and len(clusters) > 1:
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
        if edges:
            lengths = sorted(math.hypot(e[6] - e[4], e[7] - e[5]) for e in edges)
            cell = max(t, lengths[len(lengths) // 2], 1e-6)
            grid = {}
            for i, e in enumerate(edges):
                x0, x1 = int(math.floor(min(e[4], e[6]) / cell)), int(math.floor(max(e[4], e[6]) / cell))
                y0, y1 = int(math.floor(min(e[5], e[7]) / cell)), int(math.floor(max(e[5], e[7]) / cell))
                for gx in range(x0, x1 + 1):
                    for gy in range(y0, y1 + 1):
                        grid.setdefault((gx, gy), []).append(i)
            # Maya UVs are float32: a gap of exactly the limit reads a hair under it
            tol = max(t - 0.01 / float(map_size), 0.0)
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
    seconds = time.time() - start
    if not hits:
        if t <= 0 and auto:
            return "Check Padding: Shell padding %g %+d px = %g px, no gap to check." % (
                float(padding_px), int(offset_px), gap_px)
        return "Check Padding: all shells at least %g px apart (%s, %.1f s)." % (gap_px, _plural(len(shells), "shell"), seconds)
    blocks = set(c for p in pairs for c in p)
    parts = []
    if pairs:
        parts.append("%s closer than %g px between %s" % (_plural(len(hits), "UV"), gap_px, _plural(len(blocks), "block")))
    if overlap:
        parts.append("%s overlap" % _plural(overlap, "shell"))
    msg = "Check Padding: %s (%.1f s)." % ("; ".join(parts), seconds)
    by_mesh = {}
    for m, uv in hits:
        by_mesh.setdefault(m, set()).add(uv)
    comps = ["%s.map[%s]" % (m, r) for m in sorted(by_mesh) for r in _ranges(by_mesh[m])]
    return msg + "\n" + " ".join(comps)
