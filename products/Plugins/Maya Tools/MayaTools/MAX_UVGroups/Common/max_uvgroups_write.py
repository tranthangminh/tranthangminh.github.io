# MAX UV Groups - writing UVs as one undo step (polyTweakUV on meshes with history, the
# maxUVGroupsSetUVs plugin command on meshes without). Python 2 and 3.
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put the tool's folders on sys.path,
    # then load the whole tool and open it (MAX_UVGroupsLib.mel). Imported as a module: skipped.
    import os as _os
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_UVGroups"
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


def apply_uvs(new_uvs, old_pos):
    """Write {mesh: {uv: (u, v)}} as ONE undo step, without growing the history per cluster:
    - mesh with history: one polyTweakUV node (made by a zero polyEditUV), offsets set per UV.
      Edits written straight into a shape with history are lost when the file is reopened.
    - mesh without history: the maxUVGroupsSetUVs plugin command (MFnMesh.setUVs + undo)."""
    cmds.undoInfo(openChunk=True, chunkName="MAX UV Groups layout")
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
                    for uv, (u, v) in table.items():
                        ou, ov = old_pos[(mesh, uv)]
                        tu, tv = cmds.getAttr("%s.uvTweak[%d]" % (node, uv))[0]
                        cmds.setAttr("%s.uvTweak[%d]" % (node, uv), tu + u - ou, tv + v - ov)
                    continue
            if _has_history(mesh):
                cmds.warning("MAX UV Groups: no polyTweakUV above %s, UVs written to the shape (may be lost when its history re-evaluates)." % mesh)
            _load_command_plugin()
            token = "t%d" % len(_PENDING)
            _PENDING[token] = (om.MFnDagNode(_dag(mesh)).fullPathName(), table)
            cmds.maxUVGroupsSetUVs(token)
    finally:
        cmds.undoInfo(closeChunk=True)
