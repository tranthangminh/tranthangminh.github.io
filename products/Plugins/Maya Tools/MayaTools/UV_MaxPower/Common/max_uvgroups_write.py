# MAX UV Groups - writing UVs as one undo step (polyTweakUV on meshes with history, the
# maxUVGroupsSetUVs plugin command on meshes without). Python 2 and 3.
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put the tool's folders on sys.path,
    # then load the whole tool and open it (MAX_UVGroupsLib.mel). Imported as a module: skipped.
    import os as _os
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/UV_MaxPower"
    for _p in [_root] + [_os.path.join(_root, _f) for _f in ("Common", "Groups", "Layout", "Info", "Unwrap")]:
        if _p not in _sys.path:
            _sys.path.append(_p)
    _mel.eval('source "' + _root + '/MAX_UVGroupsLib.mel"')

import math

import maya.cmds as cmds
import maya.api.OpenMaya as om

from max_uvgroups_shells import _dag


def _write(newpos, pos):
    new_uvs = {}   # {mesh: {uv: (u, v)}}
    for (mesh, uv), p in newpos.items():
        new_uvs.setdefault(mesh, {})[uv] = p
    apply_uvs(new_uvs, pos)


# ---------------------------------------------------------------- writing UVs (one undo step)
_PENDING = {}   # token -> data for the maxUVGroupsSetUVs plugin command


def _has_history(mesh):
    shape = om.MFnDagNode(_dag(mesh)).fullPathName()
    return bool(cmds.listConnections(shape + ".inMesh", source=True, destination=False))


def _load_command_plugin():
    if cmds.pluginInfo("max_uvgroups_cmd.py", query=True, loaded=True):
        return
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "max_uvgroups_cmd.py")
    cmds.loadPlugin(path, quiet=True)


RUN_MAX = 20000     # UVs per setAttr call


def _tweaks(node):
    """{uv: (u, v)} offsets already in a polyTweakUV (read through the API: one getAttr per UV
    took most of the time on dense meshes; reading does not need undo)."""
    sel = om.MSelectionList()
    sel.add(node)
    plug = om.MFnDependencyNode(sel.getDependNode(0)).findPlug("uvTweak", False)
    out = {}
    for i in plug.getExistingArrayAttributeIndices():
        e = plug.elementByLogicalIndex(i)
        out[i] = (e.child(0).asFloat(), e.child(1).asFloat())
    return out


def _runs(ids):
    """[(first, last)] of runs of consecutive ids (sorted), at most RUN_MAX long: one setAttr
    with a range (uvTweak[a:b]) per run instead of one per UV, still one undo step."""
    out = []
    for i in ids:
        if out and i == out[-1][1] + 1 and i - out[-1][0] < RUN_MAX:
            out[-1][1] = i
        else:
            out.append([i, i])
    return [tuple(r) for r in out]


def apply_uvs(new_uvs, old_pos):
    """Write {mesh: {uv: (u, v)}} as ONE undo step, without growing the history per cluster:
    - mesh with history: one polyTweakUV node (made by a zero polyEditUV), offsets set per UV.
      Edits written straight into a shape with history are lost when the file is reopened.
    - mesh without history: the maxUVGroupsSetUVs plugin command (MFnMesh.setUVs + undo)."""
    cmds.undoInfo(openChunk=True, chunkName="UV Max Power layout")
    try:
        for mesh, table in new_uvs.items():
            if not table:
                continue
            if _has_history(mesh):
                # A zero move makes Maya put a polyTweakUV right above the shape (or reuse the
                # one already there), then the offsets are added into it.
                shape = om.MFnDagNode(_dag(mesh)).fullPathName()
                cmds.polyEditUV("%s.map[%d]" % (mesh, next(iter(table))), u=0, v=0, relative=True)
                feed = cmds.listConnections(shape + ".inMesh", source=True, destination=False) or []
                if feed and cmds.nodeType(feed[0]) == "polyTweakUV":
                    node = feed[0]
                    have = _tweaks(node)
                    for a, b in _runs(sorted(table)):
                        vals = []
                        for uv in range(a, b + 1):
                            u, v = table[uv]
                            ou, ov = old_pos[(mesh, uv)]
                            tu, tv = have.get(uv, (0.0, 0.0))
                            vals += [tu + u - ou, tv + v - ov]
                        cmds.setAttr("%s.uvTweak[%d:%d]" % (node, a, b), *vals)
                    continue
            if _has_history(mesh):
                cmds.warning("UV Max Power: no polyTweakUV above %s, UVs written to the shape (may be lost when its history re-evaluates)." % mesh)
            _load_command_plugin()
            token = "t%d" % len(_PENDING)
            _PENDING[token] = (om.MFnDagNode(_dag(mesh)).fullPathName(), table)
            cmds.maxUVGroupsSetUVs(token)
    finally:
        cmds.undoInfo(closeChunk=True)
