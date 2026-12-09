# UV Max Power - Unwrap tab, Unwrap. Unfold Inside: unfold the UVs inside the shells, borders kept.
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

import maya.api.OpenMaya as om
from UVMaxPower.UVMaxPower_MeshData import _dag, _edges, _is_seam, _picked_uvs, _uv_topology
from UVMaxPower.Unwrap.AutoUnwrap_Unfold import _unfold_pinned


def unfold_inside():
    """The 'Unfold Inside' button: selected meshes -> all their shells, components -> their shells.
    Returns a message."""
    meshes, picked = _picked_uvs()
    if not meshes:
        return "Select meshes, or faces / UVs of the shells to unfold."
    shells_done = 0
    legacy = []
    for mesh in meshes:
        path = _dag(mesh)
        fn = om.MFnMesh(path)
        uv_set = fn.currentUVSetName()
        _n, shell_of = fn.getUvShellsIds(uv_set)
        face_uv, faces = _uv_topology(path, uv_set)
        used = set(u for u in face_uv.values() if u >= 0)
        keep = set(shell_of[u] for u in picked[mesh]) if mesh in picked else set(shell_of[u] for u in used)
        target = sorted(u for u in used if shell_of[u] in keep)
        if not target:
            continue
        border = set()
        _by_pair, info = _edges(path)
        for e, (a, b, fs) in info.items():
            if len(fs) == 2 and not _is_seam(face_uv, a, b, fs):
                continue
            for f in fs:
                for v in (a, b):
                    u = face_uv.get((f, v), -1)
                    if u >= 0 and shell_of[u] in keep:
                        border.add(u)
        if not _unfold_pinned(mesh, target, sorted(border)):
            legacy.append(mesh.split("|")[-1])
        shells_done += len(keep)
    if not shells_done:
        return "No UV shell in the selection."
    msg = "%d shell%s unfolded inside, borders kept." % (shells_done, "" if shells_done == 1 else "s")
    if legacy:
        msg += " Legacy Unfold used on: " + ", ".join(legacy)
    return msg
