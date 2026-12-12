# UV Max Power - Layout tab, "Move snaps to padding grid": after a drag with the UV Move tool the moved
# shells are put on the Shell padding grid of the map (lines from UV 0, like a checker of that size):
# the corner of the bounding box (one of the 4) nearest to a grid point goes onto it, moved only.
# Maya's Step Snap alone counts its steps from where the shell was, so a shell off the grid stayed off.
# When a drag ended: Maya sends no DragRelease event for the UV Editor, but the Move tool leaves a
# "polyEditUV -u .. -v .." on the undo queue. A timer looks at that name (cheap) while the box is on.
# Python 2 and 3.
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

import re

import maya.cmds as cmds
import maya.mel as mel
import maya.api.OpenMaya as om

from UVMaxPower.UVMaxPower_Shells import _dag, _group_faces, _read_all, build_clusters
from UVMaxPower.UVMaxPower_Blocks import block_box, move_blocks, scope
from UVMaxPower.UVMaxPower_MeshData import _write

TIMER = "UVMP_MoveSnapTimer"
EVERY = 100         # ms


def _corner(box, step):
    """(du, dv) that puts the corner of the box nearest to a grid point onto it: in U the left or the
    right edge, in V the bottom or the top one, whichever is nearer to its line."""
    def nearest(a, b):
        return min((round(x / step) * step - x for x in (a, b)), key=lambda d: (round(abs(d), 9), d != 0))
    return nearest(box[0], box[2]), nearest(box[1], box[3])


def _moved_uvs():
    """({mesh: set of uv ids} of the selected components, True when they are whole shells only)."""
    comps = [x for x in cmds.ls(selection=True, long=True) or [] if "." in x]
    uvs = cmds.polyListComponentConversion(comps, toUV=True) if comps else []
    out, whole = {}, True
    for c in cmds.ls(uvs, flatten=True, long=True) if uvs else []:
        mesh, rest = c.split(".map[")
        out.setdefault(mesh, set()).add(int(rest[:-1]))
    for mesh, ids in out.items():
        fn = om.MFnMesh(_dag(mesh))
        _n, shell_of = fn.getUvShellsIds(fn.currentUVSetName())
        want = set(shell_of[u] for u in ids)
        if any(s in want and u not in ids for u, s in enumerate(shell_of)):
            whole = False
    return out, whole


def move_snap(padding_px=8, map_size=2048, groups=(), pins=(), stacks=True, locked=()):
    """After a drag: every selected shell on the grid by the nearest corner of its box (a group / stack
    as one block, only the shells selected); a part of a shell: the box of those UVs. Returns how
    many blocks moved."""
    step = float(padding_px) / float(map_size)
    uvs, whole = _moved_uvs()
    if step <= 0 or not uvs:
        return "0"
    if not whole:
        at = {}
        for mesh, ids in uvs.items():
            fn = om.MFnMesh(_dag(mesh))
            us, vs = fn.getUVs(fn.currentUVSetName())
            at[mesh] = dict((i, (us[i], vs[i])) for i in ids)
        pts = [p for table in at.values() for p in table.values()]
        du, dv = _corner((min(p[0] for p in pts), min(p[1] for p in pts),
                          max(p[0] for p in pts), max(p[1] for p in pts)), step)
        if abs(du) < 1e-7 and abs(dv) < 1e-7:
            return "0"
        for mesh, table in at.items():
            _write(mesh, dict((i, (p[0] + du, p[1] + dv)) for i, p in table.items()))
        return "1"
    meshes, keep = scope()
    data, shells = _read_all(meshes)
    shells = [s for s in shells if keep is None or keep(s)]
    ties = _group_faces(list(groups or []) + list(pins or []))
    moves = []
    for b in build_clusters(shells, data, groups=ties, auto=bool(stacks)):
        du, dv = _corner(block_box(b, data), step)
        if abs(du) > 1e-7 or abs(dv) > 1e-7:
            moves.append((b, du, dv))
    return "%d" % move_blocks(moves, data)


# ---------------------------------------------------------------- noticing that a drag ended
def is_move(name):
    """Is this undo name a drag of the UV Move tool (not a turn / scale)?"""
    return bool(re.match(r"\s*polyEditUV\b(?=.*\s-(u|v|uValue|vValue)\s)(?!.*\s-(a|angle|su|sv|scaleU|scaleV)\s)", name or "")
                or re.match(r"\s*texMove", name or ""))


def _undo(flag):
    try:
        return cmds.undoInfo(**{"query": True, flag: True}) or ""
    except RuntimeError:
        return ""


def move_snap_watch(on=True):
    """Start / stop the timer. It stops by itself when the panel is gone."""
    try:
        from PySide6 import QtCore, QtWidgets
    except ImportError:
        try:
            from PySide2 import QtCore, QtWidgets
        except ImportError:
            return "no Qt"
    app = QtWidgets.QApplication.instance()
    if app is None:
        return "no Qt"
    for old in app.findChildren(QtCore.QTimer, TIMER):
        old.stop()
        old.setObjectName("")
        old.deleteLater()
    if not on:
        return "off"
    timer = QtCore.QTimer(app)
    timer.setObjectName(TIMER)
    seen = [_undo("undoName")]

    def tick():
        if QtWidgets.QApplication.mouseButtons() != QtCore.Qt.NoButton:
            return                                  # still dragging
        name = _undo("undoName")
        if name == seen[0]:
            return
        seen[0] = name
        if not is_move(name) or _undo("redoName"):
            return                                  # something else, or Ctrl+Z went back to a drag
        if not cmds.formLayout("UVMP_MainForm", exists=True):
            timer.stop()
            return
        try:
            mel.eval("UVMP_MoveSnapRelease")
        finally:
            seen[0] = _undo("undoName")

    timer.timeout.connect(tick)
    timer.start(EVERY)
    return "on"
