# UV Max Power - Unwrap tab, Auto Unwrap. Step 4: close slits that dead-end inside one piece.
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
from UVMaxPower.UVMaxPower_MeshData import _dag, _faces, _step
from UVMaxPower.Unwrap.AutoUnwrap_Unfold import _unfold, _unfold_warn


# ---------------------------------------------------------------- close slits (step 4 of Auto Unwrap)
# A seam the tree left cut can dead-end inside ONE piece (its two sides meet at a tip point). The
# edges that must stay cut are found first: hard edges (needed for baking), seams between two
# pieces, and inside a piece only what keeps it a flat sheet. Every other cut edge of a piece is
# sewn (like UV shell > contained edges > sew, then cutting the kept edges again), then the mesh is
# unfolded again. The kept edges come from a zip, one edge at a time from a tip: an edge is sewn
# only when its two sides already share one end (the tip) and the tip has no other open edge (no
# pinch), so the piece stays a flat sheet (never a tube: no shared end; never closed: both ends
# shared). No angle limit (limit=None); with a limit (radians) the angles missing / too many around
# the tips are added up along the slit and the zip stops before the sum passes it.


def _slit_edges(mesh, limit=None):
    """Edge ids of the slits of a mesh to sew (see above), in zip order."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    _count, shell_of_uv = fn.getUvShellsIds(uv_set)
    points = fn.getPoints(om.MSpace.kObject)
    face_uv = {}
    face_shell = {}
    nbr = {}            # uv -> {uv: number of face sides between them}; 1 = open (border) side
    angle = {}          # uv -> sum of the 3D corner angles of its corners
    for f, (verts, uvs) in enumerate(_faces(fn, uv_set)):
        n = len(verts)
        if not uvs:                     # a face without UVs: never sewn
            continue
        face_shell[f] = shell_of_uv[uvs[0]]
        for k in range(n):
            face_uv[(f, verts[k])] = uvs[k]
            a, b = uvs[k], uvs[(k + 1) % n]
            if a != b:
                nbr.setdefault(a, {})[b] = nbr.setdefault(a, {}).get(b, 0) + 1
                nbr.setdefault(b, {})[a] = nbr.setdefault(b, {}).get(a, 0) + 1
            p = points[verts[k]]
            d1, d2 = points[verts[k - 1]] - p, points[verts[(k + 1) % n]] - p
            if d1.length() > 1e-12 and d2.length() > 1e-12:
                angle[uvs[k]] = angle.get(uvs[k], 0.0) + d1.angle(d2)
    todo = []
    ite = om.MItMeshEdge(path)
    while not ite.isDone():
        faces = ite.getConnectedFaces()
        if len(faces) == 2 and ite.isSmooth:
            f1, f2 = faces
            v1, v2 = ite.vertexId(0), ite.vertexId(1)
            s1 = (face_uv.get((f1, v1)), face_uv.get((f1, v2)))
            s2 = (face_uv.get((f2, v1)), face_uv.get((f2, v2)))
            if None not in s1 + s2 and s1 != s2 and face_shell.get(f1) == face_shell.get(f2):
                todo.append((ite.index(), s1, s2))
        _step(ite)

    parent = {}

    def find(a):
        while parent.get(a, a) != a:
            a = parent[a]
        return a

    curve = {}          # tip uv -> curvature added so far along its slit
    out = []
    changed = True
    while changed and todo:
        changed = False
        rest = []           # not sewn in this pass, same order (no list.remove: O(n) each)
        for item in todo:
            e, (a1, b1), (a2, b2) = item
            a1, b1, a2, b2 = find(a1), find(b1), find(a2), find(b2)
            if a1 == a2 and b1 != b2:
                tip, x, y = a1, b1, b2
            elif b1 == b2 and a1 != a2:
                tip, x, y = b1, a1, a2
            else:
                rest.append(item)
                continue
            open_sides = [u for u, c in nbr.get(tip, {}).items() if c == 1]
            if len(open_sides) != 2 or set(open_sides) != set((x, y)) or y in nbr.get(x, {}):
                rest.append(item)
                continue
            total = curve.get(tip, 0.0) + 2.0 * math.pi - angle.get(tip, 0.0)
            if limit is not None and abs(total) > limit:
                rest.append(item)
                continue
            parent[y] = x                                   # y joins x
            angle[x] = angle.get(x, 0.0) + angle.pop(y, 0.0)
            for u, c in nbr.pop(y, {}).items():
                nbr[u].pop(y, None)
                nbr[u][x] = nbr[u].get(x, 0) + c
                nbr.setdefault(x, {})[u] = nbr.setdefault(x, {}).get(u, 0) + c
            curve[x] = total
            out.append(e)
            changed = True
        todo = rest
    return out


def close_slits(meshes):
    """Step 4: the slits left inside a piece are sewn (see above), then each mesh that got a slit
    sewn is unfolded again (same Unfold as step 3). Returns 'slit edges sewn'."""
    sewn = 0
    results = {}
    for mesh in meshes:
        edges = _slit_edges(mesh)
        if not edges:
            continue
        cmds.polyMapSew(["%s.e[%d]" % (mesh, e) for e in edges])
        results[mesh] = _unfold(mesh)
        sewn += len(edges)
    _unfold_warn(results)
    return "%d" % sewn
