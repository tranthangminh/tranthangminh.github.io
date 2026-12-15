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

from UVMaxPower.UVMaxPower_MeshData import _shell_data


# ---------------------------------------------------------------- stack similar (step 10)
# Maya's Stack Similar (polyUVStackSimilarShells) turns a shell to fit its twin (a box's back face
# ends upside down) and has no flag against it, and Match UV merges points that lie close. So shells
# are stacked here by MOVING only: inside one mesh, a shell that is the same shape as one before it
# (UVMaxPower_Similar.match: the faces paired one to one along the mesh, every point within 1% of the
# box after the move) is put on it, and since 15/12 each of its UVs goes EXACTLY onto the paired UV
# (no point left a hair off). scale (check box "Stack Similar: scale to fit"): a shell up to 10%
# bigger / smaller is scaled onto it too. The up direction set in step 7 stays; turned or
# mirror-image shapes (left / right) do not match by a move and stay apart, unless mirror (check box
# "Stack Similar: mirrored too"): then a mirror image is flipped onto its twin (each UV on its pair).
from UVMaxPower.UVMaxPower_Similar import STACK_TOL, Shape, match

def picked_uvs(meshes):
    """{mesh: set of the uv ids of the whole shells its selected components touch}, for the meshes
    (transform paths, as UVMP_UnwrapMeshes gives them) that have components selected (shells, UVs,
    faces, edges, vertices). A mesh selected as an object, or only through a parent, is left out:
    all its shells. Stack Similar works on these shells only."""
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


LAST = {}     # {mesh: uv ids} of the shells the last stack_similar stacked (each one and its twin)


def stack_similar(meshes, picked=None, scale=False, mirror=False):
    """Step 10, inside each mesh: stack similar shells by moving only (packed in step 12), each UV
    exactly on its pair. picked ({mesh: uv ids}, picked_uvs): only those shells of those meshes,
    stacked among themselves. scale: sizes up to 10% apart are scaled to fit. mirror: mirror images
    are flipped onto their twin too. Returns 'stacked'."""
    stacked = 0
    LAST.clear()
    for mesh in meshes:
        shells, us, vs, _pts = _shell_data(mesh)
        only = (picked or {}).get(mesh)
        new, old = {}, {}
        firsts = []                                   # one Shape per kind, the one the others go on
        for uv_ids, faces in shells:
            if only is not None and uv_ids[0] not in only:
                continue
            shape = Shape([uvs for _v, uvs in faces], lambda u: (us[u], vs[u]))
            hit = None
            for first in firsts:
                hit = match(shape, first, scale=bool(scale), mirror=bool(mirror))
                if hit is not None:
                    break
            if hit is None:
                firsts.append(shape)
                continue
            stacked += 1
            LAST.setdefault(mesh, set()).update(shape.uvs)
            LAST[mesh].update(first.uvs)
            for u, t in hit.pairs.items():
                p = first.pos[t]
                if abs(p[0] - us[u]) > 1e-9 or abs(p[1] - vs[u]) > 1e-9:
                    new.setdefault(mesh, {})[u] = p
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
