# UV Max Power - Unwrap tab, Straighten. Straighten border (rectangle outline): a shell's / face region's outline as a rectangle.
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
from UVMaxPower.UVMaxPower_MeshData import _dag, _edges, _face_items, _is_seam, _picked_uvs, _uv_pieces, _uv_topology, _write
from UVMaxPower.Unwrap.AutoUnwrap_Unfold import _unfold_pinned


# ---------------------------------------------------------------- straighten border rectangle
# Any shell (not only a grid): its outer border becomes a rectangle, the inside is unfolded with that
# border pinned (_unfold_pinned). The 4 corners: the 4 UVs of the border selected by hand, else the
# 4 sharpest turns of the border as it lies in UV (spread apart). Each side is as long as its 3D
# length (opposite sides averaged), its points spaced by their 3D edge lengths. The rectangle keeps
# the shell's UV area and centre, its sides on U / V, the side nearest to U along U. Holes inside a
# shell stay free.
def _border_loops(face_uv, faces, info, pts, shell_of, keep, region=None):
    """{shell: [[(uv id, 3D length to the next), ...] per border loop]}; a shell whose border
    touches itself (a UV point on it twice) gets None. region: a set of face ids - the border of
    those faces (inside their shells) instead of the shells' borders."""
    nbrs = {}
    for e, (a, b, fs) in info.items():
        seam = len(fs) != 2 or _is_seam(face_uv, a, b, fs)
        if not seam and region is None:
            continue
        length = (pts[a] - pts[b]).length()
        for f in fs:
            if region is not None:
                if f not in region or (not seam and all(g in region for g in fs)):
                    continue
            ua, ub = face_uv.get((f, a), -1), face_uv.get((f, b), -1)
            if ua < 0 or ub < 0 or shell_of[ua] not in keep:
                continue
            nbrs.setdefault(ua, []).append((ub, length))
            nbrs.setdefault(ub, []).append((ua, length))
    out = {}
    seen = set()
    for start in sorted(nbrs):
        s = shell_of[start]
        if start in seen or out.get(s, []) is None:
            continue
        if any(len(nbrs[u]) != 2 for u in nbrs if shell_of[u] == s):
            out[s] = None
            continue
        loop, prev, cur = [], None, start
        while True:
            seen.add(cur)
            nxt = [n for n in nbrs[cur] if n[0] != prev] or nbrs[cur]
            loop.append((cur, nxt[0][1]))
            prev, cur = cur, nxt[0][0]
            if cur == start:
                break
        out.setdefault(s, []).append(loop)
    return out


def _corners(loop, us, vs, chosen):
    """4 indices in the loop (in loop order): the chosen UVs when exactly 4 of them are on it, else
    the 4 sharpest left turns, at least n / 8 apart."""
    n = len(loop)
    picked = [i for i, (u, _l) in enumerate(loop) if u in chosen]
    if len(picked) == 4:
        return picked
    k = max(1, n // 32)
    score = []
    for i in range(n):
        a, b, c = loop[(i - k) % n][0], loop[i][0], loop[(i + k) % n][0]
        d1 = (us[b] - us[a], vs[b] - vs[a])
        d2 = (us[c] - us[b], vs[c] - vs[b])
        score.append((math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1]), i))
    gap = max(1, n // 8)
    out = []
    for _sc, i in sorted(score, reverse=True):
        if all(min(abs(i - j), n - abs(i - j)) >= gap for j in out):
            out.append(i)
        if len(out) == 4:
            break
    return sorted(out) if len(out) == 4 else None


def _rectangle(mesh, loop, corners, us, vs, area):
    """{uv: (u, v)} of the border loop laid on a rectangle of this UV area (see above)."""
    n = len(loop)
    sides = []
    for c in range(4):
        i, j = corners[c], corners[(c + 1) % 4]
        idx = [(i + t) % n for t in range(((j - i) % n) + 1)]
        sides.append(idx)
    lengths = [sum(loop[t][1] for t in idx[:-1]) for idx in sides]
    # which corner starts the side nearest to +U
    def angle(c):
        a, b = loop[corners[c]][0], loop[corners[(c + 1) % 4]][0]
        return abs(math.atan2(vs[b] - vs[a], us[b] - us[a]))
    first = min(range(4), key=angle)
    w = (lengths[first] + lengths[(first + 2) % 4]) / 2.0
    h = (lengths[(first + 1) % 4] + lengths[(first + 3) % 4]) / 2.0
    if w <= 0 or h <= 0:
        return None
    s = math.sqrt(area / (w * h)) if area > 0 else 1.0 / max(w, h)
    w, h = w * s, h * s
    ids = [u for u, _l in loop]
    cu = (min(us[u] for u in ids) + max(us[u] for u in ids)) / 2.0
    cv = (min(vs[u] for u in ids) + max(vs[u] for u in ids)) / 2.0
    box = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    table = {}
    for c in range(4):
        side = sides[(first + c) % 4]
        p0, p1 = box[c], box[(c + 1) % 4]
        total = lengths[(first + c) % 4] or 1.0
        run = 0.0
        for t, i in enumerate(side):
            f = run / total if t < len(side) - 1 else 1.0
            table[loop[i][0]] = (cu + p0[0] + (p1[0] - p0[0]) * f, cv + p0[1] + (p1[1] - p0[1]) * f)
            run += loop[i][1]
    return table


def straighten_border_rect():
    """The 'Straighten border (rectangle)' button. Returns a message."""
    meshes, picked = _picked_uvs()
    if not meshes:
        return "Select meshes, or faces / UVs of the shells to straighten."
    chosen = {}
    for item in cmds.filterExpand(selectionMask=35, expand=True, fullPath=True) or []:
        node, idx = item.split(".map[")
        shape = node if cmds.objectType(node, isAType="mesh") else None
        mesh = cmds.listRelatives(shape, parent=True, fullPath=True)[0] if shape else node
        chosen.setdefault(mesh, set()).add(int(idx.rstrip("]")))
    regions = _face_items(cmds.filterExpand(selectionMask=34, expand=False) or [])
    done, skipped, legacy = 0, [], []
    for mesh in meshes:
        region = regions.get(mesh)
        path = _dag(mesh)
        fn = om.MFnMesh(path)
        uv_set = fn.currentUVSetName()
        _n, shell_of = fn.getUvShellsIds(uv_set)
        face_uv, faces = _uv_topology(path, uv_set)
        used = set(u for u in face_uv.values() if u >= 0)
        keep = set(shell_of[u] for u in picked[mesh]) if mesh in picked else set(shell_of[u] for u in used)
        _by_pair, info = _edges(path)
        pts = fn.getPoints(om.MSpace.kObject)
        us, vs = fn.getUVs(uv_set)
        table, border, target = {}, [], []
        # one job per shell, or per separate piece of the selected faces (each its own rectangle)
        if region is None:
            loops = _border_loops(face_uv, faces, info, pts, shell_of, keep)
            jobs = [(s, None, loops) for s in sorted(keep)]
        else:
            jobs = []
            mine = [(f, [face_uv.get((f, v), -1) for v in faces[f]]) for f in sorted(region) if f < len(faces)]
            for piece in _uv_pieces([(f, ids) for f, ids in mine if ids and min(ids) >= 0]):
                s = shell_of[face_uv[(piece[0], faces[piece[0]][0])]]
                if s in keep:
                    jobs.append((s, set(piece), _border_loops(face_uv, faces, info, pts, shell_of, set([s]), set(piece))))
        for s, piece, loops in jobs:
            shell_loops = loops.get(s)
            if not shell_loops:
                skipped.append("border touches itself" if s in loops else "no border")
                continue

            def loop_area(loop):
                return sum(us[a] * vs[b] - us[b] * vs[a]
                           for (a, _l), (b, _m) in zip(loop, loop[1:] + loop[:1])) / 2.0
            outer = max(shell_loops, key=lambda lp: abs(loop_area(lp)))
            if loop_area(outer) < 0:
                outer = [(outer[0][0], outer[-1][1])] + [(outer[i][0], outer[i - 1][1])
                                                         for i in range(len(outer) - 1, 0, -1)]
            if len(outer) < 4:
                skipped.append("fewer than 4 border points")
                continue
            corners = _corners(outer, us, vs, chosen.get(mesh, set()))
            if not corners:
                skipped.append("no 4 corners")
                continue
            shell_ids = [u for u in used if shell_of[u] == s]
            area = 0.0
            for f, verts in enumerate(faces):
                ids = [face_uv.get((f, v), -1) for v in verts]
                if not ids or ids[0] < 0 or shell_of[ids[0]] != s or (piece is not None and f not in piece):
                    continue
                for i in range(1, len(ids) - 1):
                    area += abs((us[ids[i]] - us[ids[0]]) * (vs[ids[i + 1]] - vs[ids[0]])
                                - (us[ids[i + 1]] - us[ids[0]]) * (vs[ids[i]] - vs[ids[0]])) / 2.0
            rect = _rectangle(mesh, outer, corners, us, vs, area)
            if not rect:
                skipped.append("a side of length 0")
                continue
            table.update(rect)
            border.extend(rect)
            target.extend(shell_ids)
            done += 1
        if table:
            _write(mesh, table)
            if not _unfold_pinned(mesh, sorted(set(target)), sorted(set(border))):
                legacy.append(mesh.split("|")[-1])
    if not done and not skipped:
        return "No UV shell in the selection."
    msg = "%d %s straightened to a rectangle border" % (
        done, ("shell" if done == 1 else "shells") if not regions else ("piece" if done == 1 else "pieces"))
    if skipped:
        why = sorted(set(skipped))
        msg += ", %d skipped (%s)" % (len(skipped), ", ".join(why))
    if legacy:
        msg += ". Legacy Unfold used on: " + ", ".join(legacy)
    return msg + "."
