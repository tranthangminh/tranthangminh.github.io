# UV Max Power - Unwrap tab, Straighten. Straighten grid shells (rectangle / any shape) = step 5 of Auto Unwrap; lone triangles / n-gons
# and the rest of a face region are unfolded around the grid.
# Python 2 (Maya 2018) and 3. Part of the UVMaxPower package (MAX_Collections/UVMaxPower).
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
import maya.cmds as cmds
import maya.api.OpenMaya as om
from UVMaxPower.UVMaxPower_MeshData import _dag, _face_items, _picked_uvs, _shell_data, _uv_pieces, _uv_ranges, _write
from UVMaxPower.Unwrap.AutoUnwrap_Unfold import _unfold_pinned


# ---------------------------------------------------------------- straighten grids (step 5)
# A shell whose faces form a full rectangle of n x m cells (every inner UV point in 4 cells, the
# border in 2, 4 corners in 1) is laid as a straight grid. A cell is a quad, or two triangles of a
# split quad: the triangle's diagonal is the edge facing its biggest 3D angle, two triangles sharing
# that edge and both choosing it make one cell. Any other triangle or n-gon: the shell is left as is.
#  1. straighten: column widths / row heights = mean 3D length of their edges, the grid's sides on
#     U / V nearest to how the shell lay, same UV area, same centre;
#  2. Unfold along one direction only (polyOptUvs -optimizeAxis: 1 = V, 2 = U), along the shell's
#     long side, so the points slide to less stretch;
#  3. straighten again: each grid line at the mean of its points. A shell about square
#     (sides within 25%) gets 2 and 3 along V, then along U.
GRID_SQUARE = 1.25


# Extras (all 3 users: step 5, both buttons): a lone triangle (not half of a split quad) or an n-gon
# does not stop the shell any more. The grid is the biggest connected piece of cells; when it holds
# at least GRID_MIN_COVER of the shell's 3D area it is straightened as above, and the other UVs
# (extras, smaller pieces of cells) are unfolded with the grid pinned: right after the first
# straight grid, and again at the end (_unfold_pinned).
# Any shape (the "Straighten grid shells (any shape)" button): a tapered or bent strip cannot keep
# every cell's 3D size on one width per column / one height per row, so the widths / heights are
# fitted in log space half to each cell's area, half to its own width / height (GRID_FIT_SHAPE:
# 1 = sizes only, 0 = area only). The Unfold along one direction is kept only when it lowers the
# area distortion (else the first straight grid stays), shell by shell.
GRID_FIT_SHAPE = 0.5


GRID_MIN_COVER = 0.6


def _grid_cells(faces, pts):
    """([[4 uv ids]] cells of a shell (quads, split quads joined), [faces left over: lone
    triangles, n-gons, degenerate triangles])."""
    cells, tris, extra = [], [], []
    for verts, uvs in faces:
        if len(uvs) == 4:
            cells.append(list(uvs))
        elif len(uvs) == 3:
            best, k_best = -1.0, 0
            for k in range(3):
                a = om.MVector(pts[verts[(k + 1) % 3]] - pts[verts[k]])
                b = om.MVector(pts[verts[(k + 2) % 3]] - pts[verts[k]])
                if a.length() < 1e-12 or b.length() < 1e-12:
                    best = None
                    break
                ang = a.angle(b)
                if ang > best:
                    best, k_best = ang, k
            if best is None:
                extra.append((verts, uvs))
            else:
                tris.append((verts, uvs, k_best))
        else:
            extra.append((verts, uvs))
    diag = {}
    for t, (_v, uvs, k) in enumerate(tris):
        key = frozenset((uvs[(k + 1) % 3], uvs[(k + 2) % 3]))
        diag.setdefault(key, []).append(t)
    for key, ts in diag.items():
        if len(ts) != 2:
            extra.extend((tris[t][0], tris[t][1]) for t in ts)
            continue
        (_v1, u1, k1), (_v2, u2, k2) = tris[ts[0]], tris[ts[1]]
        p, q, r = u1[k1], u1[(k1 + 1) % 3], u1[(k1 + 2) % 3]
        cells.append([p, q, u2[k2], r])           # the diagonal q-r gives way to q-s-r
    return cells, extra


def _cell_pieces(cells):
    """Cell indices grouped by connection (cells sharing an edge), biggest first."""
    by_edge = {}
    for c, cell in enumerate(cells):
        for k in range(4):
            by_edge.setdefault(frozenset((cell[k], cell[(k + 1) % 4])), []).append(c)
    seen, pieces = set(), []
    for start in range(len(cells)):
        if start in seen:
            continue
        piece, todo = [], [start]
        seen.add(start)
        while todo:
            c = todo.pop()
            piece.append(c)
            cell = cells[c]
            for k in range(4):
                for nb in by_edge[frozenset((cell[k], cell[(k + 1) % 4]))]:
                    if nb not in seen:
                        seen.add(nb)
                        todo.append(nb)
        pieces.append(sorted(piece))
    return sorted(pieces, key=len, reverse=True)


def _grid_coords(cells, n_uvs, any_shape=False, filled=None):
    """{uv: (i, j)} with (0, 0) at a corner when the cells make a full rectangle, else None.
    any_shape: any shape of cells on the square lattice (L, steps, a bent strip, a frame with a
    hole), as long as every UV point gets one lattice point and no two share one.
    filled: uv ids of the extra faces; a rectangle may miss a cell whose 4 corners are all in
    them (a quad split into a fan of triangles), not a real hole."""
    if not cells:
        return None
    edge_cells = {}
    for c, cell in enumerate(cells):
        if len(set(cell)) != 4:
            return None
        for k in range(4):
            edge_cells.setdefault(frozenset((cell[k], cell[(k + 1) % 4])), []).append(c)
    if any(len(cs) > 2 for cs in edge_cells.values()):
        return None
    coords = {}
    first = cells[0]
    for uv, ij in zip(first, ((0, 0), (1, 0), (1, 1), (0, 1))):
        coords[uv] = ij
    done = set([0])
    todo = [0]
    while todo:
        c = todo.pop()
        cell = cells[c]
        cx = sum(coords[u][0] for u in cell) / 4.0
        cy = sum(coords[u][1] for u in cell) / 4.0
        for k in range(4):
            x, y = cell[k], cell[(k + 1) % 4]
            for nb in edge_cells[frozenset((x, y))]:
                if nb in done:
                    continue
                n = cells[nb]
                m = [t for t in range(4) if set((n[t], n[(t + 1) % 4])) == set((x, y))]
                if not m:
                    return None
                m = m[0]
                a, b, c2, d = n[m], n[(m + 1) % 4], n[(m + 2) % 4], n[(m + 3) % 4]
                pa, pb = coords[a], coords[b]
                ex, ey = pb[0] - pa[0], pb[1] - pa[1]
                px, py = -ey, ex
                if px * ((pa[0] + pb[0]) / 2.0 - cx) + py * ((pa[1] + pb[1]) / 2.0 - cy) < 0:
                    px, py = -px, -py
                for uv, ij in ((c2, (pb[0] + px, pb[1] + py)), (d, (pa[0] + px, pa[1] + py))):
                    if coords.setdefault(uv, ij) != ij:
                        return None
                done.add(nb)
                todo.append(nb)
    if len(done) != len(cells) or len(coords) != n_uvs:
        return None
    if len(set(coords.values())) != len(coords):
        return None
    i0 = min(i for i, j in coords.values())
    j0 = min(j for i, j in coords.values())
    coords = dict((u, (i - i0, j - j0)) for u, (i, j) in coords.items())
    if any_shape:
        return coords
    ni = max(i for i, j in coords.values())
    nj = max(j for i, j in coords.values())
    if (ni + 1) * (nj + 1) != len(coords):
        return None
    if ni * nj != len(cells):
        have = set((min(coords[u][0] for u in c), min(coords[u][1] for u in c)) for c in cells)
        at = dict((ij, u) for u, ij in coords.items())
        for i in range(ni):
            for j in range(nj):
                if (i, j) not in have and not all(at[p] in (filled or ()) for p in
                                                  ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    return None
    return coords


def _grid_place(g, steps_i, steps_j):
    """{uv: (u, v)} of grid g with these column widths / row heights, scaled to g's area."""
    at_i = [0.0]
    for s in steps_i:
        at_i.append(at_i[-1] + s)
    at_j = [0.0]
    for s in steps_j:
        at_j.append(at_j[-1] + s)
    w, h = at_i[-1], at_j[-1]
    if g.get("cells_ij") is not None:                 # any shape: the area of its own cells
        placed = sum(steps_i[i] * steps_j[j] for i, j in g["cells_ij"])
    else:
        placed = w * h
    sc = math.sqrt(g["area"] / placed) if placed > 0 else 1.0
    (aiu, aiv), (aju, ajv) = g["ai"], g["aj"]
    cu, cv = g["centre"]
    out = {}
    for u, (i, j) in g["coords"].items():
        x, y = (at_i[i] - w / 2.0) * sc, (at_j[j] - h / 2.0) * sc
        out[u] = (cu + x * aiu + y * aju, cv + x * aiv + y * ajv)
    return out


def _grid_snap(g, pos):
    """Steps of the grid lines from the points now (each line at the mean of its points along its
    axis), or None when the lines are out of order."""
    steps = []
    for k, axis in ((0, g["ai"]), (1, g["aj"])):
        sums = {}
        for u, ij in g["coords"].items():
            t = pos[u][0] * axis[0] + pos[u][1] * axis[1]
            s = sums.setdefault(ij[k], [0.0, 0])
            s[0] += t
            s[1] += 1
        means = [sums[n][0] / sums[n][1] for n in range(len(sums))]
        d = [b - a for a, b in zip(means, means[1:])]
        if any(x <= 1e-12 for x in d):
            return None
        steps.append(d)
    return steps


def _grid_shell(uv_ids, faces, us, vs, pts, any_shape=False):
    """The grid data of a shell, or None when it is not a full rectangle of cells (any_shape: not a
    lattice of cells of any shape, see _grid_coords)."""
    all_cells, extra = _grid_cells(faces, pts)
    if not all_cells:
        return None
    cells = [all_cells[c] for c in _cell_pieces(all_cells)[0]]
    vert = {}
    for verts, uvs in faces:
        for v, u in zip(verts, uvs):
            vert[u] = v
    # the grid must hold most of the shell (3D area), else the shell is left as it is

    def area3(vs_):
        return sum((om.MVector(pts[vs_[i]] - pts[vs_[0]]) ^ om.MVector(pts[vs_[i + 1]] - pts[vs_[0]])).length() / 2.0
                   for i in range(1, len(vs_) - 1))
    total = sum(area3(verts) for verts, _u in faces)
    grid_area = sum(area3([vert[u] for u in c]) for c in cells)
    if total <= 0 or grid_area < GRID_MIN_COVER * total:
        return None
    lattice = set(u for c in cells for u in c)
    coords = _grid_coords(cells, len(lattice), any_shape, set(u for _v, uvs in extra for u in uvs))
    if coords is None:
        return None
    at = dict((ij, u) for u, ij in coords.items())
    ni = max(i for i, j in at)
    nj = max(j for i, j in at)
    cells_ij = None
    cell_area = None
    if any_shape:
        # column widths / row heights fitted to the cells (see GRID_FIT_SHAPE): each cell's 3D
        # width / height (mean of its 2 opposite edges) and area, fitted in log space
        cells_ij, cell_area, data = [], [], []
        for c in cells:
            corner = dict((coords[u], u) for u in c)
            i0 = min(p[0] for p in corner)
            j0 = min(p[1] for p in corner)
            a, b, c2, d = (corner[(i0, j0)], corner[(i0 + 1, j0)], corner[(i0 + 1, j0 + 1)],
                           corner[(i0, j0 + 1)])
            pa, pb, pc, pd = pts[vert[a]], pts[vert[b]], pts[vert[c2]], pts[vert[d]]
            w = (pa.distanceTo(pb) + pd.distanceTo(pc)) / 2.0
            h = (pa.distanceTo(pd) + pb.distanceTo(pc)) / 2.0
            if w <= 1e-12 or h <= 1e-12:
                return None
            cells_ij.append((i0, j0))
            area3 = (om.MVector(pb - pa) ^ om.MVector(pc - pa)).length() / 2.0 + \
                (om.MVector(pc - pa) ^ om.MVector(pd - pa)).length() / 2.0
            cell_area.append(((a, b, c2, d), area3))
            data.append((i0, j0, math.log(w), math.log(h)))
        by_i = [[x for x in data if x[0] == i] for i in range(ni)]
        by_j = [[x for x in data if x[1] == j] for j in range(nj)]
        if not all(by_i) or not all(by_j):
            return None
        lw = [sum(x[2] for x in col) / len(col) for col in by_i]
        lh = [sum(x[3] for x in row) / len(row) for row in by_j]
        k = GRID_FIT_SHAPE
        for _ in range(30):
            lw = [sum((x[2] + x[3] - lh[x[1]]) * (1.0 - k) + x[2] * k for x in col) / len(col)
                  for col in by_i]
            lh = [sum((x[2] + x[3] - lw[x[0]]) * (1.0 - k) + x[3] * k for x in row) / len(row)
                  for row in by_j]
        steps_i = [math.exp(x) for x in lw]
        steps_j = [math.exp(x) for x in lh]
    else:
        def mean_len(a_of, n_lines, n_along):
            out = []
            for a in range(n_lines):
                ls = [pts[vert[at[a_of(a, b)[1]]]].distanceTo(pts[vert[at[a_of(a, b)[0]]]])
                      for b in range(n_along + 1)]
                out.append(sum(ls) / len(ls))
            return out

        steps_i = mean_len(lambda a, b: ((a, b), (a + 1, b)), ni, nj)
        steps_j = mean_len(lambda a, b: ((b, a), (b, a + 1)), nj, ni)
    if not steps_i or not steps_j or min(steps_i + steps_j) <= 1e-12:
        return None
    # the grid's i / j directions as the shell lies now, turned to the nearest U / V
    ei = [0.0, 0.0]
    ej = [0.0, 0.0]
    for (i, j), u in at.items():
        if (i + 1, j) in at:
            n = at[(i + 1, j)]
            ei[0] += us[n] - us[u]
            ei[1] += vs[n] - vs[u]
        if (i, j + 1) in at:
            n = at[(i, j + 1)]
            ej[0] += us[n] - us[u]
            ej[1] += vs[n] - vs[u]
    raw = math.atan2(ei[1], ei[0])
    a = round(raw / (math.pi / 2.0)) * (math.pi / 2.0)
    ai = (round(math.cos(a)), round(math.sin(a)))
    flip = 1.0 if ei[0] * ej[1] - ei[1] * ej[0] >= 0 else -1.0
    aj = (-ai[1] * flip, ai[0] * flip)
    area = 0.0
    for cell in cells:
        for k in range(4):
            a1, b1 = cell[k], cell[(k + 1) % 4]
            area += us[a1] * vs[b1] - us[b1] * vs[a1]
    uu = [us[u] for u in uv_ids]
    vv = [vs[u] for u in uv_ids]
    return {"coords": coords, "ai": ai, "aj": aj, "area": abs(area) / 2.0,
            "centre": ((min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0),
            "steps": (steps_i, steps_j), "cells_ij": cells_ij, "cell_area": cell_area,
            "free": sorted(set(uv_ids) - lattice), "uvs": sorted(uv_ids), "turn": a - raw}


def _grid_area_error(g, pos):
    """Area distortion of grid g at {uv: (u, v)}: area-weighted mean |ln(UV area / 3D area)|, the
    shell's overall scale taken out (lower = closer to 3D)."""
    rows = []
    for (a, b, c, d), area3 in g["cell_area"]:
        s = 0.0
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            s += pos[p][0] * pos[q][1] - pos[q][0] * pos[p][1]
        rows.append((area3, abs(s) / 2.0))
    t3 = sum(r[0] for r in rows)
    tu = sum(r[1] for r in rows)
    if t3 <= 0 or tu <= 0:
        return float("inf")
    k = tu / t3
    return sum(r[0] * abs(math.log(max(r[1], 1e-30) / (r[0] * k))) for r in rows) / t3


def _grid_axes(g):
    """Unfold directions for a grid: [1] (V), [2] (U), or both, long side first."""
    si, sj = sum(g["steps"][0]), sum(g["steps"][1])
    along_u, along_v = (si, sj) if abs(g["ai"][0]) > 0.5 else (sj, si)
    if max(along_u, along_v) <= GRID_SQUARE * min(along_u, along_v):
        return [1, 2]
    return [1] if along_v > along_u else [2]


def straighten_grids(meshes):
    """Step 5: every grid shell straightened, unfolded along one direction, straightened again.
    Returns 'straightened'."""
    return "%d" % _straighten(meshes)[0]


def _straighten(meshes, any_shape=False, picked=None, count_skipped=False, region=None):
    """(straightened, skipped): the grid shells of the meshes straightened (step 5 above).
    picked: {mesh: set of uv ids} - only the shells holding one of them. count_skipped: count the
    shells looked at that are not a grid. region: {mesh: set of face ids} - only those faces of
    each shell make the grid; the rest of the shell is unfolded around it (like the extras)."""
    done = skipped = 0
    for mesh in meshes:
        shells, us, vs, pts = _shell_data(mesh, with_ids=True)
        grids = []
        want = None if picked is None else picked.get(mesh)
        mine = (region or {}).get(mesh)
        for shell_uvs, faces, fids in shells:
            if want is not None and not want.intersection(shell_uvs):
                continue
            parts = [faces]
            if mine is not None:
                sel = [(f, fc) for fc, f in zip(faces, fids) if f in mine]
                if not sel:
                    continue
                by_id = dict(sel)
                # each separate piece of the selected faces makes its own grid
                parts = [[by_id[f] for f in piece] for piece in _uv_pieces([(f, fc[1]) for f, fc in sel])]
            mine_grids = []
            for part in parts:
                uv_ids = shell_uvs if mine is None else sorted(set(u for _v, uvs in part for u in uvs))
                g = _grid_shell(uv_ids, part, us, vs, pts, any_shape)
                if g is not None:
                    g["shell"] = list(shell_uvs)
                    g["free"] = sorted(set(shell_uvs) - set(g["coords"]))
                    mine_grids.append(g)
                elif count_skipped:
                    skipped += 1
            if len(mine_grids) > 1:
                # several pieces of one shell: they turn together round the shell's centre (like
                # turning the whole shell), so the faces between them are not sheared
                turn = sum(g["turn"] for g in mine_grids) / len(mine_grids)
                su = [us[u] for u in shell_uvs]
                sv = [vs[u] for u in shell_uvs]
                ou, ov = (min(su) + max(su)) / 2.0, (min(sv) + max(sv)) / 2.0
                c, s = math.cos(turn), math.sin(turn)
                for g in mine_grids:
                    x, y = g["centre"][0] - ou, g["centre"][1] - ov
                    g["centre"] = (ou + x * c - y * s, ov + x * s + y * c)
            grids.extend(mine_grids)
        if not grids:
            continue
        # 1. straighten
        table = {}
        first = {}                                        # any shape: the first straight grid
        for g in grids:
            placed = _grid_place(g, g["steps"][0], g["steps"][1])
            table.update(placed)
            if any_shape:
                first[id(g)] = placed
        _write(mesh, table)
        loose = [g for g in grids if g["free"]]          # extras: unfolded around the straight grid

        def relax():
            if loose:
                _unfold_pinned(mesh, sorted(set(u for g in loose for u in g["shell"])),
                               sorted(set(u for g in loose for u in g["coords"])))
        relax()
        # 2. + 3. unfold along V (then U), straighten again
        for axis in (1, 2):
            todo = [g for g in grids if axis in _grid_axes(g)]
            if not todo:
                continue
            ids = [u for g in todo for u in g["uvs"]]
            try:
                cmds.polyOptUvs(_uv_ranges(mesh, ids), constructionHistory=True, globalBlend=0.0,
                                globalMethodBlend=0.5, iterations=5000, optimizeAxis=axis,
                                pinSelected=False, pinUvBorder=False, stoppingThreshold=0.001,
                                useScale=False)
            except (RuntimeError, AttributeError) as exc:
                print("UV Max Power: Unwrap: unfold along one direction skipped (%s)" % exc)
                continue
            fn = om.MFnMesh(_dag(mesh))
            nu, nv = fn.getUVs(fn.currentUVSetName())
            pos = dict((u, (nu[u], nv[u])) for u in ids)
            table = {}
            for g in todo:
                steps = _grid_snap(g, pos)
                if steps is None:                 # folded: back to the first straight grid
                    steps = g["steps"]
                g["steps"] = steps
                table.update(_grid_place(g, steps[0], steps[1]))
            _write(mesh, table)
        if any_shape:
            # keep the Unfold along one direction only where it lowered the area distortion
            fn = om.MFnMesh(_dag(mesh))
            nu, nv = fn.getUVs(fn.currentUVSetName())
            table = {}
            for g in grids:
                now = dict((u, (nu[u], nv[u])) for u in g["coords"])
                if _grid_area_error(g, first[id(g)]) < _grid_area_error(g, now):
                    table.update(first[id(g)])
            if table:
                _write(mesh, table)
        relax()
        done += sum(1 for g in grids if len(g["coords"]) > 4)     # one-cell shells not counted
    return done, skipped


def straighten_selected(any_shape=False):
    """The 'Straighten grid shells' buttons (Unwrap frame): selected meshes -> all their grid
    shells, selected faces -> only those faces make the grid (the rest of their shell is unfolded
    around it), other components (UVs, edges, vertices) -> the whole shells holding them. any_shape: grids of any shape
    (see _grid_coords), else full rectangles only, like step 5. Returns a message."""
    meshes, picked = _picked_uvs()
    if not meshes:
        return "Select meshes, or faces / UVs of the shells to straighten."
    whole = [m for m in meshes if m not in picked]
    done, skipped = _straighten(whole, any_shape, None, True) if whole else (0, 0)
    if picked:
        region = _face_items(cmds.filterExpand(selectionMask=34, expand=False) or [])
        d2, s2 = _straighten([m for m in meshes if m in picked], any_shape, picked, True, region)
        done += d2
        skipped += s2
    kind = "grid shells" if any_shape else "rectangle grid shells"
    msg = "%d %s straightened" % (done, kind)
    if skipped:
        msg += ", %d shells skipped (%s)" % (skipped, "not a quad grid" if any_shape
                                             else "not a full rectangle of quads")
    if not done and not skipped:
        msg = "No %s in the selection." % kind
    return msg + "."
