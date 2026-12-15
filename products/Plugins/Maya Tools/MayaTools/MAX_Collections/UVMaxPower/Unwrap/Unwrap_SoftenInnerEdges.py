# UV Max Power - Unwrap tab, Unwrap. Soften Inner Edges: soft normals inside UV shells, seams kept.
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
from UVMaxPower.UVMaxPower_MeshData import _dag, _edge_ranges, _edges, _is_seam, _picked_uvs, _uv_topology


# ---------------------------------------------------------------- soften inner edges (Unwrap frame)
# Every edge inside a UV shell (both faces in the shell, not a UV seam) gets soft normals; seams and
# the mesh's open border stay as they are. Like: select the shells > contained edges > Soften Edge.
def soften_inner_edges():
    """The 'Soften Inner Edges' button: selected meshes -> all their shells, selected components
    -> only the shells holding them. Returns a message."""
    meshes, picked = _picked_uvs()
    if not meshes:
        return "Select meshes, or faces / UVs of the shells to soften."
    total, done = soften_inner(meshes, picked)
    if not total:
        return "No edge inside a UV shell in the selection."
    return "%d edges inside UV shells softened (%d mesh%s); UV seams kept as they were." % (
        total, done, "" if done == 1 else "es")


def soften_inner(meshes, picked):
    """The work of the button, also Fix of the Check tab's Hard edge row: meshes (transform paths),
    picked {mesh: uv ids} (a mesh not in it: all its shells). Returns (edges softened, meshes)."""
    total = done = 0
    for mesh in meshes:
        path = _dag(mesh)
        fn = om.MFnMesh(path)
        uv_set = fn.currentUVSetName()
        face_uv, faces = _uv_topology(path, uv_set)
        keep = None
        if mesh in picked:
            _n, shell_of = fn.getUvShellsIds(uv_set)
            keep = set(shell_of[u] for u in picked[mesh])
        _by_pair, info = _edges(path)
        soft = []
        for e, (a, b, fs) in info.items():
            if len(fs) != 2 or any(face_uv.get((f, a), -1) < 0 for f in fs):
                continue
            if _is_seam(face_uv, a, b, fs):
                continue
            if keep is not None and shell_of[face_uv[(fs[0], a)]] not in keep:
                continue
            soft.append(e)
        if soft:
            cmds.polySoftEdge(_edge_ranges(mesh, soft), angle=180, constructionHistory=True)
            total += len(soft)
            done += 1
    return total, done
