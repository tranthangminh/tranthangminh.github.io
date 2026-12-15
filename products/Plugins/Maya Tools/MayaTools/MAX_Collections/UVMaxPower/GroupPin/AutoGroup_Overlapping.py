# UV Max Power - Group & Pin tab, Auto Group Overlapping. Select overlapping shells (the stacks Auto group joins).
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
from UVMaxPower.UVMaxPower_Shells import _read_all, _selected_meshes, _uv_components, build_clusters


def select_overlaps():
    """Select the UVs of the shells Auto group joins (build_clusters auto: the same shape stacked, or
    a shell wholly inside a bigger one; 15/12: a partly overlapping shell is not joined)."""
    meshes = _selected_meshes()
    if not meshes:
        return "Select the mesh(es) to check."
    data, shells = _read_all(meshes)
    clusters = build_clusters(shells, data, groups=None, auto=True)
    comps = []
    stacks = 0
    for c in clusters:
        if len(c) < 2:
            continue
        stacks += 1
        by_mesh = {}
        for s in c:
            by_mesh.setdefault(s.mesh, []).extend(s.uvs)
        for mesh, uvs in by_mesh.items():
            comps.extend(_uv_components(mesh, uvs))
    if comps:
        cmds.select(comps, replace=True)
        return "%d overlapping stack(s) selected." % stacks
    cmds.select(meshes, replace=True)
    return "No overlapping shells."
