# UV Max Power - the Info tab: numbers of the shells that are selected, as they lie now (same
# rows as the Result of a Layout). Whole objects -> all their shells; UVs / faces / shells -> the
# whole shells they touch. Python 2 and 3: numpy when Maya has it (2022+), else the same measures in
# plain Python on a coarser grid (Maya 2018-2021: + Padding and Gap shown there too, 15/12).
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

from UVMaxPower.UVMaxPower_Shells import (_faces_of, _mesh_transforms, _plural, _poly_area, _read_all,
                                 _selected_meshes, _triangles, _unique_shells, build_clusters,
                                 texel_density, texel_text)

FINE = 2048        # cells across the tile when drawing the shells (capped: 8192 maps use 2048 too)


def _selected_clusters():
    """(clusters, shells) of the selection; stacks of overlapping shells are one cluster."""
    meshes = _selected_meshes()
    if not meshes:
        return None, None, None
    data, shells = _read_all(meshes)
    if not shells:
        return data, [], []
    selection = cmds.ls(selection=True, long=True) or []
    comps = [x for x in selection if "." in x]
    if comps:
        picked = _faces_of(comps)
        whole = _mesh_transforms([x for x in selection if "." not in x])
        shells = [s for s in shells
                  if s.mesh in whole or any((s.mesh, f) in picked for f, _u in s.faces)]
    clusters = build_clusters(shells, data, groups=None, auto="overlap")
    return data, clusters, shells


def _fill(tris, grid):
    """Boolean grid x grid mask of the 0-1 tile: cells whose centre is inside a triangle (all
    triangles at once: one horizontal span per triangle and row, summed up row by row)."""
    import numpy as np
    mask = np.zeros((grid, grid), dtype=bool)
    if not len(tris):
        return mask
    t = tris * grid
    y = t[:, :, 1]
    r0 = np.maximum(np.ceil(y.min(axis=1) - 0.5), 0).astype(np.int64)
    r1 = np.minimum(np.floor(y.max(axis=1) - 0.5), grid - 1).astype(np.int64)
    counts = np.maximum(r1 - r0 + 1, 0)
    total = int(counts.sum())
    if not total:
        return mask
    idx = np.repeat(np.arange(len(t)), counts)
    starts = np.cumsum(counts) - counts
    rows = r0[idx] + (np.arange(total) - starts[idx])
    yc = rows + 0.5
    xl = np.full(total, np.inf)
    xr = np.full(total, -np.inf)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        xa, ya = t[idx, a, 0], t[idx, a, 1]
        xb, yb = t[idx, b, 0], t[idx, b, 1]
        hit = ((ya <= yc) & (yc < yb)) | ((yb <= yc) & (yc < ya))
        with np.errstate(divide="ignore", invalid="ignore"):
            x = xa + (yc - ya) * (xb - xa) / (yb - ya)
        xl = np.where(hit, np.minimum(xl, x), xl)
        xr = np.where(hit, np.maximum(xr, x), xr)
    ok = xr > xl
    rows, xl, xr = rows[ok], xl[ok], xr[ok]
    c0 = np.clip(np.ceil(xl - 0.5), 0, grid).astype(np.int64)
    c1 = np.clip(np.ceil(xr - 0.5), 0, grid).astype(np.int64)
    keep = c1 > c0
    rows, c0, c1 = rows[keep], c0[keep], c1[keep]
    diff = np.zeros((grid, grid + 1), dtype=np.int32)
    np.add.at(diff, (rows, c0), 1)
    np.add.at(diff, (rows, c1), -1)
    return np.cumsum(diff[:, :grid], axis=1) > 0


def _grow_round(mask, r):
    """Mask grown by a disc of radius r cells: each row of the disc is the mask widened by that
    row's half width (widened step by step, so every width costs two shifts)."""
    import numpy as np
    if r <= 0:
        return mask
    h, w = mask.shape
    ri = int(math.floor(r))
    halves = [int(math.floor(math.sqrt(max(0.0, r * r - dy * dy)))) for dy in range(ri + 1)]
    wide = {0: mask}
    cur = mask
    for k in range(1, max(halves) + 1):
        cur = cur.copy()
        cur[:, k:] |= mask[:, :-k]
        cur[:, :-k] |= mask[:, k:]
        wide[k] = cur
    out = np.zeros_like(mask)
    for dy in range(-ri, ri + 1):
        row = wide[halves[abs(dy)]]
        if dy >= 0:
            out[dy:] |= row[:h - dy]
        else:
            out[:dy] |= row[-dy:]
    return out


QUICK_GAP = 120    # pieces: above this, updates on selection leave Gap out (about 0.3 s per 300)


# ---------------------------------------------------------------- without numpy (Maya 2018-2021)
# Same measures in plain Python: the tile as rows of covered spans (no cell array), on a coarser
# grid (PY_FINE: 4 px cells for a 2048 map), so the numbers may differ from numpy's by a few tenths.
PY_FINE = 512


def _spans(tris, grid):
    """{row: [(c0, c1), ...]} of the 0-1 tile: cells whose centre is inside a triangle (as _fill)."""
    rows = {}
    for tri in tris:
        t = [(p[0] * grid, p[1] * grid) for p in tri[:3]]
        ys = [p[1] for p in t]
        r0 = max(int(math.ceil(min(ys) - 0.5)), 0)
        r1 = min(int(math.floor(max(ys) - 0.5)), grid - 1)
        for row in range(r0, r1 + 1):
            yc = row + 0.5
            xl, xr = float("inf"), float("-inf")
            for a, b in ((0, 1), (1, 2), (2, 0)):
                (xa, ya), (xb, yb) = t[a], t[b]
                if (ya <= yc < yb) or (yb <= yc < ya):
                    x = xa + (yc - ya) * (xb - xa) / (yb - ya)
                    xl, xr = min(xl, x), max(xr, x)
            if xr <= xl:
                continue
            c0 = min(max(int(math.ceil(xl - 0.5)), 0), grid)
            c1 = min(max(int(math.ceil(xr - 0.5)), 0), grid)
            if c1 > c0:
                rows.setdefault(row, []).append((c0, c1))
    return rows


def _merged_length(spans):
    """Cells covered by spans that may overlap (each cell counted once)."""
    total, end = 0, None
    for c0, c1 in sorted(spans):
        if end is None or c0 > end:
            total += c1 - c0
            end = c1
        elif c1 > end:
            total += c1 - end
            end = c1
    return total


def _coverage_py(tris, grid, r, band):
    """(coverage, with padding) as coverage(): spans grown by a disc of r cells, plus the border band."""
    rows = _spans(tris, grid)
    cov = sum(_merged_length(s) for s in rows.values())
    ri = int(math.floor(r)) if r > 0 else 0
    halves = [int(math.floor(math.sqrt(max(0.0, r * r - dy * dy)))) for dy in range(ri + 1)]
    grown = {}
    for row, spans in rows.items():
        for dy in range(-ri, ri + 1):
            y = row + dy
            if 0 <= y < grid:
                h = halves[abs(dy)]
                grown.setdefault(y, []).extend((max(c0 - h, 0), min(c1 + h, grid)) for c0, c1 in spans)
    padded = 0
    for y in range(grid):
        if y < band or y >= grid - band:
            padded += grid
            continue
        spans = grown.get(y, [])
        if band > 0:
            spans = spans + [(0, band), (grid - band, grid)]
        padded += _merged_length(spans)
    area = float(grid * grid)
    return cov / area, padded / area


def _seg_dist_py(points, segs):
    """Smallest distance from any of the points to any segment ((ax, ay), (bx, by))."""
    best = float("inf")
    for (ax, ay), (bx, by) in segs:
        ex, ey = bx - ax, by - ay
        ee = max(ex * ex + ey * ey, 1e-30)
        for px, py in points:
            s = min(max(((px - ax) * ex + (py - ay) * ey) / ee, 0.0), 1.0)
            dx, dy = px - ax - s * ex, py - ay - s * ey
            d = dx * dx + dy * dy
            if d < best:
                best = d
    return math.sqrt(best)


def _gap_stats_py(clusters, pos, reach_uv):
    """Layout_MaxTighten.gap_stats without numpy: (smallest gap, median nearest gap) in UV."""
    from UVMaxPower import UVMaxPower_Shells as core
    outl = []
    for shells in clusters:
        segs, pts = [], set()
        for s in core._unique_shells(shells, pos):
            for a, b in core._boundary_edges(s):
                pa, pb = pos[(s.mesh, a)], pos[(s.mesh, b)]
                segs.append((pa, pb))
                pts.add(pa)
                pts.add(pb)
        if not pts:
            continue
        us, vs = [p[0] for p in pts], [p[1] for p in pts]
        outl.append((segs, list(pts), (min(us), min(vs), max(us), max(vs))))
    nearest = []
    for i, (segs_i, pts_i, bi) in enumerate(outl):
        best = float("inf")
        for j, (segs_j, pts_j, bj) in enumerate(outl):
            if j == i or (bj[0] > bi[2] + reach_uv or bj[2] < bi[0] - reach_uv
                          or bj[1] > bi[3] + reach_uv or bj[3] < bi[1] - reach_uv):
                continue
            best = min(best, _seg_dist_py(pts_i, segs_j), _seg_dist_py(pts_j, segs_i))
        if best <= reach_uv:
            nearest.append(best)
    if not nearest:
        return None, None
    nearest.sort()
    return nearest[0], nearest[len(nearest) // 2]


def _current_uvs(clusters):
    """{mesh: (us, vs)} of the meshes of these clusters, read now (after a Layout: the new UVs)."""
    import maya.api.OpenMaya as om
    from UVMaxPower.UVMaxPower_Shells import _dag
    out = {}
    for cl in clusters:
        for s in cl:
            if s.mesh not in out:
                fn = om.MFnMesh(_dag(s.mesh))
                out[s.mesh] = fn.getUVs(fn.currentUVSetName())
    return out


def coverage(clusters, padding_px, margin_px, map_size, uvs=None):
    """(coverage, with padding) of these shells as they lie now, 0-1 (without numpy: _coverage_py).
    Coverage = part of the 0-1 tile under the shells (drawn on a grid: a stack or an overlap
    counts once, the part out of the tile does not count). With padding = the same with each
    shell grown by half the shell padding (round) plus the tile padding border. The Result of a
    Layout and the Info tab both use this, so their numbers match."""
    uvs = uvs or _current_uvs(clusters)
    tris = []
    for cl in clusters:
        for s in cl:
            us, vs = uvs[s.mesh]
            tris.extend(t[:3] for t in _triangles(s, us, vs))
    try:
        import numpy as np
    except ImportError:
        grid = int(min(int(map_size), PY_FINE))
        cell_px = float(map_size) / grid
        return _coverage_py(tris, grid, padding_px / 2.0 / cell_px, int(round(margin_px / cell_px)))
    tris = np.asarray(tris, dtype=float).reshape(-1, 3, 2)
    grid = int(min(int(map_size), FINE))
    cell_px = float(map_size) / grid
    mask = _fill(tris, grid)
    padded = _grow_round(mask, padding_px / 2.0 / cell_px)
    band = int(round(margin_px / cell_px))
    if band > 0:
        padded[:band] = True
        padded[-band:] = True
        padded[:, :band] = True
        padded[:, -band:] = True
    return float(mask.mean()), float(padded.mean())


def coverage_rows(clusters, padding_px, margin_px, map_size, uvs=None, measured=None):
    """[('Coverage', ...), ('+ Padding', ...)] for the Result / Info rows.
    measured: coverage() already done."""
    cov, padded = measured or coverage(clusters, padding_px, margin_px, map_size, uvs)
    if cov is None:
        return []
    return [("Coverage", "%.1f%%  (UV shell)" % (cov * 100.0)),
            ("+ Padding", "%.1f%%  (shell %g, tile %g px)" % (padded * 100.0, padding_px, margin_px))]


def info(padding_px=8, margin_px=4, map_size=2048, quick=False):
    """Rows 'Label<TAB>value' for the Info tab (nothing selected: no values; no shells: a 'Note').
    quick (updates on selection): Gap is measured only up to QUICK_GAP pieces."""
    start = time.time()
    data, clusters, shells = _selected_clusters()
    # values short: each row is one line in the panel (UVMP_ShowRows)
    if data is None:
        return "Shells\t"           # nothing selected: the rows' names only, no values
    if not shells:
        return "Note\tNo UV shells selected"
    stacks = sum(1 for c in clusters if len(c) > 1)
    rows = [("Shells", "%d  (%s, %s)" % (len(shells), _plural(len(clusters), "piece"),
                                         _plural(stacks, "stack")))]
    pos = {}
    for s in shells:
        fn, us, vs = data[s.mesh]
        for uv in s.uvs:
            pos[(s.mesh, uv)] = (us[uv], vs[uv])
    outside = 0
    for cl in clusters:
        for s in cl:
            fn, us, vs = data[s.mesh]
            u = [us[uv] for uv in s.uvs]
            v = [vs[uv] for uv in s.uvs]
            if min(u) >= 1.0 or max(u) <= 0.0 or min(v) >= 1.0 or max(v) <= 0.0:
                outside += 1
    uvs = dict((m, (d[1], d[2])) for m, d in data.items())
    rows.extend(coverage_rows(clusters, padding_px, margin_px, map_size, uvs))
    ids = list(range(len(clusters)))
    pad_uv = float(padding_px) / map_size
    reach = max(4.0 * pad_uv, 4.0 / map_size)
    if quick and len(ids) > QUICK_GAP:
        rows.append(("Gap", "click Get"))
    elif len(ids) > 1:
        try:
            from UVMaxPower.Layout import Layout_MaxTighten as tighten
            gmin, gmed = tighten.gap_stats(clusters, pos, ids, [], reach)
        except ImportError:                          # no numpy: plain Python
            gmin, gmed = _gap_stats_py(clusters, pos, reach)
        if gmin is not None:
            rows.append(("Gap", "min %.1f, typical %.1f px" % (gmin * map_size, gmed * map_size)))
    rows.append(("Texel", texel_text(texel_density(clusters, map_size))))
    # always shown (15/12): "0" says it was checked, not that the row went missing
    rows.append(("Outside", "%s (not in Coverage)" % _plural(outside, "shell") if outside else "0"))
    rows.append(("Time", "%.2f s" % (time.time() - start)))
    return "\n".join("%s\t%s" % r for r in rows)
