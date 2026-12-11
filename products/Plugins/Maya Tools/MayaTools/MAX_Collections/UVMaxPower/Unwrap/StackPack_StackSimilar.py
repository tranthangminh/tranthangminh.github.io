# UV Max Power - Unwrap tab, Stack / Pack. Stack Similar = step 10 of Auto Unwrap (moved only), and the stacks of a mesh.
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
from UVMaxPower.UVMaxPower_MeshData import _shell_data


# ---------------------------------------------------------------- stack similar (step 10)
# Maya's Stack Similar (polyUVStackSimilarShells) turns a shell to fit its twin (a box's back face
# ends upside down) and has no flag against it. So shells are stacked here by MOVING only: inside
# one mesh, shells with the same face / UV count and the same box are compared point by point
# after moving one centre onto the other; when every point lands on a point of the other (within
# 1% of the box), it is stacked. The up direction set in step 7 stays; mirror-image shapes (left /
# right) do not match by a move and stay apart.
STACK_TOL = 0.01


def _all_near(pts, targets, tol):
    """True when every point of pts has a point of targets within tol on both U and V. The
    targets go in a grid of tol cells, so each point looks at 3 x 3 cells only (a dense shell of
    thousands of points was compared with every point of the other: minutes per mesh)."""
    grid = {}
    for a, b in targets:
        grid.setdefault((int(math.floor(a / tol)), int(math.floor(b / tol))), []).append((a, b))
    for x, y in pts:
        i, j = int(math.floor(x / tol)), int(math.floor(y / tol))
        if not any(abs(x - a) <= tol and abs(y - b) <= tol
                   for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b in grid.get((i + di, j + dj), ())):
            return False
    return True


def picked_uvs(meshes):
    """{mesh: set of the uv ids of the whole shells its selected components touch}, for the meshes
    (transform paths, as UVMP_UnwrapMeshes gives them) that have components selected (shells, UVs,
    faces, edges, vertices). A mesh selected as an object, or only through a parent, is left out:
    all its shells. The Stack / Pack buttons work on these shells only."""
    import maya.cmds as cmds
    import maya.api.OpenMaya as om
    from UVMaxPower.UVMaxPower_Shells import _dag
    key = {}
    for m in meshes:
        try:
            key[_dag(m).fullPathName()] = m
        except RuntimeError:
            pass
    comps, whole = {}, set()
    for item in cmds.ls(selection=True, long=True) or []:
        try:
            path = _dag(item.split(".")[0]).fullPathName()
        except RuntimeError:
            continue
        mesh = key.get(path)
        if mesh is None:
            continue
        if "." in item:
            comps.setdefault(mesh, []).append(item)
        else:
            whole.add(mesh)
    out = {}
    for mesh, items in comps.items():
        if mesh in whole:
            continue
        ids = set()
        for c in cmds.ls(cmds.polyListComponentConversion(items, toUV=True) or [], flatten=True) or []:
            ids.add(int(c.rsplit("[", 1)[1].rstrip("]")))
        fn = om.MFnMesh(_dag(mesh))
        _n, shell_of = fn.getUvShellsIds(fn.currentUVSetName())
        want = set(shell_of[i] for i in ids if i < len(shell_of))
        out[mesh] = set(i for i, s in enumerate(shell_of) if s in want)
    return out


def stack_similar(meshes, picked=None):
    """Step 10, inside each mesh: stack similar shells by moving only (packed in step 12).
    picked ({mesh: uv ids}, picked_uvs): only those shells of those meshes, stacked among
    themselves. Returns 'stacked'."""
    stacked = 0
    for mesh in meshes:
        shells, us, vs, _pts = _shell_data(mesh)
        only = (picked or {}).get(mesh)
        new, old = {}, {}
        pieces = []                                   # [[target info, target points]]
        for uv_ids, faces in shells:
            if only is not None and uv_ids[0] not in only:
                continue
            uu = [us[u] for u in uv_ids]
            vv = [vs[u] for u in uv_ids]
            cu, cv = (min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0
            w, h = max(uu) - min(uu), max(vv) - min(vv)
            item = (uv_ids, faces, cu, cv, w, h)
            tol = STACK_TOL * max(w, h, 1e-9)
            pts = [(us[u] - cu, vs[u] - cv) for u in uv_ids]
            match = None
            for piece in pieces:
                t_ids, t_faces, tcu, tcv, tw, th = piece[0]
                if len(t_ids) != len(uv_ids) or len(t_faces) != len(faces):
                    continue
                if abs(tw - w) > tol or abs(th - h) > tol:
                    continue
                if _all_near(pts, piece[1], tol):
                    match = piece
                    break
            if match is None:
                pieces.append([item, pts])
                continue
            du, dv = match[0][2] - cu, match[0][3] - cv
            stacked += 1
            if abs(du) < 1e-12 and abs(dv) < 1e-12:
                continue
            for u in uv_ids:
                new.setdefault(mesh, {})[u] = (us[u] + du, vs[u] + dv)
                old[(mesh, u)] = (us[u], vs[u])
        if new:
            from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
            apply_uvs(new, old)
    return "%d" % stacked


def _stacks(shells, us, vs):
    """Stacks of a mesh: [[shell index, ...]] of 2+ shells with the same face / UV count lying on
    each other (same box centre and size within STACK_TOL), plus the lone shells as [[index]]."""
    info = []
    for uv_ids, faces in shells:
        uu = [us[u] for u in uv_ids]
        vv = [vs[u] for u in uv_ids]
        info.append(((min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0,
                     max(uu) - min(uu), max(vv) - min(vv), len(uv_ids), len(faces)))
    groups = []
    for i, (cu, cv, w, h, nu, nf) in enumerate(info):
        tol = STACK_TOL * max(w, h, 1e-9)
        for g in groups:
            tu, tv, tw, th, tnu, tnf = info[g[0]]
            if (tnu == nu and tnf == nf and abs(tu - cu) <= tol and abs(tv - cv) <= tol
                    and abs(tw - w) <= tol and abs(th - h) <= tol):
                g.append(i)
                break
        else:
            groups.append([i])
    return groups
