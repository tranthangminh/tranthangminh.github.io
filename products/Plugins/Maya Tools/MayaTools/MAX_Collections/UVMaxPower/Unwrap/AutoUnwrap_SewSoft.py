# UV Max Power - Unwrap tab, Auto Unwrap. Steps 2-3: sew the soft edges back as a tree (no closed loops).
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

import maya.cmds as cmds
import maya.api.OpenMaya as om
from UVMaxPower.UVMaxPower_MeshData import _Union, _dag, _faces, _step
from UVMaxPower.Unwrap.AutoUnwrap_Unfold import pieces_report


# UV Max Power - Unwrap tab: sew the soft edges back after Automatic Mapping + cut on hard edges,
# without ever closing a loop. Python 2 and 3, no numpy.
#
# Automatic Mapping leaves many small UV pieces. Sewing EVERY soft edge would close loops: a
# cylinder side becomes a tube, a sphere a closed ball, and neither can lie flat. So the pieces are
# joined like a tree (Kruskal): each run of soft edges shared by two pieces is one "seam"; seams are
# taken longest first, and a seam is sewn only when its two pieces are not joined yet. A seam that
# would join two pieces already joined (a loop) stays cut. Every result piece stays a flat sheet
# (a disk): a cylinder keeps one cut along its side, a sphere opens like a cross.


def _seams(mesh):
    """[(length, [edge ids])] of the seams of a mesh: runs of soft edges whose two faces lie in
    two different UV pieces, one run per connected chain, split by piece pair. Also the pieces of
    each seam: [(length, edges, piece a, piece b)]."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    _count, shell_of_uv = fn.getUvShellsIds(uv_set)
    # (face, vertex) -> uv id, face -> piece
    face_uv = {}
    face_piece = {}
    for f, (verts, uvs) in enumerate(_faces(fn, uv_set)):
        for k, v in enumerate(verts):
            face_uv[(f, v)] = uvs[k] if uvs else -1
        if uvs:
            face_piece[f] = shell_of_uv[uvs[0]]
    # candidate edges per piece pair
    pairs = {}
    points = fn.getPoints(om.MSpace.kObject)
    ite = om.MItMeshEdge(path)
    while not ite.isDone():
        e = ite.index()
        faces = ite.getConnectedFaces()
        if len(faces) == 2 and ite.isSmooth:
            f1, f2 = faces
            v1, v2 = ite.vertexId(0), ite.vertexId(1)
            split = (face_uv.get((f1, v1)) != face_uv.get((f2, v1))
                     or face_uv.get((f1, v2)) != face_uv.get((f2, v2)))
            p1, p2 = face_piece.get(f1), face_piece.get(f2)
            if split and p1 is not None and p2 is not None and p1 != p2:
                key = (min(p1, p2), max(p1, p2))
                length = (points[v1] - points[v2]).length()
                pairs.setdefault(key, []).append((e, v1, v2, length))
        _step(ite)
    # split each pair's edges into connected chains (shared vertices)
    seams = []
    for (a, b), edges in pairs.items():
        left = list(edges)
        while left:
            chain = [left.pop()]
            verts = {chain[0][1], chain[0][2]}
            grown = True
            while grown:
                grown = False
                for item in list(left):
                    if item[1] in verts or item[2] in verts:
                        chain.append(item)
                        verts.update((item[1], item[2]))
                        left.remove(item)
                        grown = True
            # a closed chain (as many edges as vertices) glues a whole boundary loop: leave its
            # shortest edge cut, or the two pieces would close into a ball
            if len(chain) >= 3 and len(chain) == len(verts):
                chain.sort(key=lambda c: c[3])
                chain = chain[1:]
            seams.append((sum(c[3] for c in chain), [c[0] for c in chain], a, b))
    return seams


def sew_soft(meshes):
    """Step 3: sew the soft-edge seams of each mesh as a tree (see top). Returns 'sewn kept' (soft
    edges sewn, seams kept cut) as text for the MEL side. Meshes that still have a piece that is
    not a flat sheet (a hole through the mesh: donut, handle) are reported with a warning: cut
    those by hand."""
    sewn = kept = 0
    for mesh in meshes:
        seams = _seams(mesh)
        seams.sort(key=lambda s: -s[0])                     # longest first: shortest cuts left
        union = _Union()
        edges = []
        for length, chain, a, b in seams:
            if union.join(a, b):
                edges.extend(chain)
            else:
                kept += 1
        if edges:
            cmds.polyMapSewMove(["%s.e[%d]" % (mesh, e) for e in edges], limitPieceSize=False)
            sewn += len(edges)
    rep = pieces_report(meshes)
    not_flat = [m.split("|")[-1] for m in meshes if any(not (r[1] == 1 and r[2] == 1) for r in rep[m])]
    if not_flat:
        cmds.warning("UV Max Power: Unwrap: a piece still is not flat (hole through the mesh), "
                     "cut it by hand: " + ", ".join(not_flat))
    return "%d %d" % (sewn, kept)
