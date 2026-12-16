# UV Max Power - Layout tab, "Move snaps to padding grid": after a drag with the UV Move tool the moved
# shells are put on the Shell padding grid of the map (lines from UV 0, like a checker of that size):
# the corner of the bounding box (one of the 4) nearest to a grid point goes onto it, moved only.
# The drag itself is free (Maya's Step Snap counts from where the shell was, so it is not used); the
# drag is taken back and done again onto the grid, so it stays one undo step.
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
from UVMaxPower.UVMaxPower_Blocks import block_box, scope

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


def _long(mesh):
    return (cmds.ls(mesh, long=True) or [mesh])[0]


def _now(mesh):
    """(us, vs) of a mesh as it is now."""
    fn = om.MFnMesh(_dag(mesh))
    return fn.getUVs(fn.currentUVSetName())


def _undo_drag():
    """Take the drag back when it is the last undo step (so the drag and the snap become one).
    False when undo is off or the last step is something else: the snap is then a step of its own."""
    if not cmds.undoInfo(query=True, state=True) or _undo("redoName") or not is_move(_undo("undoName")):
        return False
    cmds.undo()
    return True


def move_snap(padding_px=8, map_size=2048, groups=(), pins=(), stacks=True, locked=(), merge=False):
    """After a drag: every selected shell on the grid by the nearest corner of its box (a group / stack
    as one block, only the shells selected); a part of a shell: the box of those UVs. merge: the drag
    (the last undo step) is taken back and the UVs go from where they were straight onto the grid,
    so one Ctrl+Z undoes both. Returns how many blocks moved."""
    step = float(padding_px) / float(map_size)
    uvs, whole = _moved_uvs()
    if step <= 0 or not uvs:
        return "0"
    final, count = {}, 0            # {long mesh: {uv: (u, v)}}: where the UVs end
    if not whole:
        at = {}
        for mesh, ids in uvs.items():
            us, vs = _now(mesh)
            at[_long(mesh)] = dict((i, (us[i], vs[i])) for i in ids)
        pts = [p for table in at.values() for p in table.values()]
        du, dv = _corner((min(p[0] for p in pts), min(p[1] for p in pts),
                          max(p[0] for p in pts), max(p[1] for p in pts)), step)
        if abs(du) > 1e-7 or abs(dv) > 1e-7:
            count = 1
            final = dict((m, dict((i, (p[0] + du, p[1] + dv)) for i, p in t.items())) for m, t in at.items())
    else:
        meshes, keep = scope()
        data, shells = _read_all(meshes)
        shells = [s for s in shells if keep is None or keep(s)]
        ties = _group_faces(list(groups or []) + list(pins or []))
        for b in build_clusters(shells, data, groups=ties, auto=bool(stacks)):
            du, dv = _corner(block_box(b, data), step)
            if abs(du) < 1e-7 and abs(dv) < 1e-7:
                continue
            count += 1
            for s in b:
                _fn, us, vs = data[s.mesh]
                table = final.setdefault(_long(s.mesh), {})
                for u in s.uvs:
                    table[u] = (us[u] + du, vs[u] + dv)
    if not count:
        return "0"                  # already on the grid: the drag stays as it was
    if merge:
        # every UV the drag moved goes into the one step, the ones already on the grid too
        for mesh, ids in uvs.items():
            table = final.setdefault(_long(mesh), {})
            us, vs = _now(mesh)
            for i in ids:
                table.setdefault(i, (us[i], vs[i]))
        _undo_drag()
    from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
    new, old = {}, {}
    for mesh, table in final.items():
        us, vs = _now(mesh)
        for u, p in table.items():
            if abs(p[0] - us[u]) > 1e-12 or abs(p[1] - vs[u]) > 1e-12:
                new.setdefault(mesh, {})[u] = p
                old[(mesh, u)] = (us[u], vs[u])
    if new:
        apply_uvs(new, old, "UV Max Power move snap")
    return "%d" % count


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


def _literal_args(text):
    """'8, 2048, groups=[...], stacks=True' (UVMP_MoveSnapArgs) -> (positional, keyword) values.
    Only literals are read (numbers, strings, lists, True / False): no code is run."""
    import ast
    call = ast.parse("f(%s)" % text, mode="eval").body
    return ([ast.literal_eval(a) for a in call.args],
            dict((k.arg, ast.literal_eval(k.value)) for k in call.keywords))


def release():
    """A drag of the Move tool ended: the moved shells on the grid, one undo step with the drag.
    Run from Python, not inside a MEL command: Maya refuses undo while a command runs."""
    args = mel.eval("UVMP_MoveSnapArgs()")
    if not args:
        return "0"
    pos, kw = _literal_args(args)
    kw["merge"] = True
    r = move_snap(*pos, **kw)
    if r != "0":
        mel.eval("UVMP_InfoLater")
    return r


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
            release()
        except Exception as e:      # never stop the timer for one bad drag
            cmds.warning("UV Max Power: Move snap failed: %s" % e)
        finally:
            seen[0] = _undo("undoName")

    timer.timeout.connect(tick)
    timer.start(EVERY)
    return "on"
