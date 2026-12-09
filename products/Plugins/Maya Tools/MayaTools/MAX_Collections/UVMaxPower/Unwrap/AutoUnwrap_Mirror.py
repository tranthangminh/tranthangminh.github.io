# UV Max Power - Unwrap tab, Auto Unwrap. Step 9: the two halves of a symmetric mesh share (stack) UVs.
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
from UVMaxPower.UVMaxPower_MeshData import _dag, _edges, _is_seam, _uv_topology


# ---------------------------------------------------------------- mirror (step 9 of Auto Unwrap)
# A mesh whose two halves are mirror images (local X, Y or Z plane through the middle of its
# bounding box, else the world axes): the negative half gets exactly the UVs of the positive half,
# so both halves lie on top of each other in UV (one texture for both sides; the negative half is
# mirrored by itself, no extra flip). Every vertex needs its mirror vertex and every face its
# mirror face, and the middle must be an edge loop on the plane; otherwise the mesh is left as it
# is (reported).
TOL = 1e-4          # of the bounding box diagonal


def _mirror_map(points, faces, axis, centre, tol):
    """{vertex: mirror vertex} and {face: mirror face} for this plane, or None."""
    cell = tol * 4.0
    grid = {}
    for i, p in enumerate(points):
        grid.setdefault((int(round(p[0] / cell)), int(round(p[1] / cell)), int(round(p[2] / cell))), []).append(i)
    vmap = {}
    for i, p in enumerate(points):
        q = list(p)
        q[axis] = 2.0 * centre - q[axis]
        key = (int(round(q[0] / cell)), int(round(q[1] / cell)), int(round(q[2] / cell)))
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        d = (points[j][0] - q[0]) ** 2 + (points[j][1] - q[1]) ** 2 + (points[j][2] - q[2]) ** 2
                        if d <= tol * tol and (best is None or d < best[0]):
                            best = (d, j)
        if best is None:
            return None
        vmap[i] = best[1]
    by_verts = dict((frozenset(vs), f) for f, vs in enumerate(faces))
    fmap = {}
    for f, vs in enumerate(faces):
        g = by_verts.get(frozenset(vmap[v] for v in vs))
        if g is None:
            return None
        fmap[f] = g
    return vmap, fmap


def _mirror_one(mesh):
    """Mirror the UVs of one mesh. Returns the axis name used, or the reason it was left alone."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    pts = [(p.x, p.y, p.z) for p in fn.getPoints(om.MSpace.kObject)]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    tol = max(1e-6, TOL * math.sqrt(sum((hi[i] - lo[i]) ** 2 for i in range(3))))
    face_uv, faces = _uv_topology(path, uv_set)
    found = None
    why = "not symmetric"
    for space, points in (("local", pts), ("world", [(p.x, p.y, p.z) for p in fn.getPoints(om.MSpace.kWorld)])):
        wlo = [min(p[i] for p in points) for i in range(3)]
        whi = [max(p[i] for p in points) for i in range(3)]
        for axis in range(3):
            if whi[axis] - wlo[axis] <= tol:
                continue
            centre = (wlo[axis] + whi[axis]) / 2.0
            maps = _mirror_map(points, faces, axis, centre, tol)
            if not maps:
                continue
            vmap, fmap = maps
            side = [0 if abs(p[axis] - centre) <= tol else (1 if p[axis] > centre else -1) for p in points]
            # face side: +1 / -1, or 0 for a face that is its own mirror (a cylinder cap across the
            # middle: it keeps its UVs, cut away from both halves). A face across the middle that is
            # not its own mirror: this plane does not split the mesh, try the next one.
            fside = []
            for f, vs in enumerate(faces):
                s = set(side[v] for v in vs) - set([0])
                if len(s) == 1:
                    fside.append(s.pop())
                elif fmap[f] == f:
                    fside.append(0)
                else:
                    fside = None
                    break
            if fside is None:
                why = "faces cross the middle (no edge loop on the mirror plane)"
                continue
            if -1 not in fside:
                why = "nothing on one side to mirror"
                continue
            found = (space, axis, vmap, fmap, side, fside)
            break
        if found:
            break
    if not found:
        return None, why
    space, axis, vmap, fmap, side, fside = found
    by_pair, einfo = _edges(path)
    name = "%s %s" % (space, "XYZ"[axis])
    # 1. cut between the parts: + half / - half / faces that are their own mirror
    cut = [e for e, (a, b, fs) in einfo.items()
           if len(fs) == 2 and fside[fs[0]] != fside[fs[1]] and not _is_seam(face_uv, a, b, fs)]
    if cut:
        cmds.polyMapCut(["%s.e[%d]" % (mesh, e) for e in cut])
        face_uv, faces = _uv_topology(path, uv_set)
    # 2. seams of the - half = mirror of the seams of the + half
    to_cut, to_sew = [], []
    for e, (a, b, fs) in einfo.items():
        if not fs or any(fside[f] != -1 for f in fs) or len(fs) != 2:
            continue
        m = by_pair.get((min(vmap[a], vmap[b]), max(vmap[a], vmap[b])))
        if m is None:
            continue
        ma, mb, mfs = einfo[m]
        want = _is_seam(face_uv, ma, mb, mfs)
        have = _is_seam(face_uv, a, b, fs)
        if want and not have:
            to_cut.append(e)
        elif have and not want:
            to_sew.append(e)
    if to_cut:
        cmds.polyMapCut(["%s.e[%d]" % (mesh, e) for e in to_cut])
    if to_sew:
        cmds.polyMapSew(["%s.e[%d]" % (mesh, e) for e in to_sew])
    if to_cut or to_sew:
        face_uv, faces = _uv_topology(path, uv_set)
    # 3. every uv of the - half takes the position of its mirror uv in the + half
    us, vs = fn.getUVs(uv_set)
    new, old = {}, {}
    for f, verts in enumerate(faces):
        if fside[f] != -1:
            continue
        g = fmap[f]
        for v in verts:
            uv = face_uv.get((f, v), -1)
            src = face_uv.get((g, vmap[v]), -1)
            if uv < 0 or src < 0:
                continue
            new[uv] = (us[src], vs[src])
            old[(mesh, uv)] = (us[uv], vs[uv])
    if new:
        from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
        apply_uvs({mesh: new}, old)
    return name, None


def mirror_uvs(meshes):
    """Mirror step of Auto Unwrap on each mesh (see above). Returns 'mirrored skipped' as text;
    the meshes left alone are listed in the Script Editor."""
    done, skipped = [], []
    for mesh in meshes:
        try:
            axis, why = _mirror_one(mesh)
        except RuntimeError as exc:
            axis, why = None, str(exc)
        short = mesh.split("|")[-1]
        if axis:
            done.append("%s (%s)" % (short, axis))
        else:
            skipped.append("%s: %s" % (short, why))
    if done:
        print("UV Max Power: Unwrap: mirrored UVs: " + ", ".join(done))
    if skipped:
        print("UV Max Power: Unwrap: no mirror: " + "; ".join(skipped))
    return "%d %d" % (len(done), len(skipped))
