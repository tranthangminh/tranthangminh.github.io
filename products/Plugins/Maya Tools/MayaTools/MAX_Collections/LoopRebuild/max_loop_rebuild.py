# MAX Loop Rebuild: change how many edges a selected edge loop has (e.g. 20 -> 10) and rebuild the
# mesh around it. Python 2 and 3 (Maya 2018-2027), maya.cmds + maya.api.OpenMaya only.
# MAX Collections button (Model > Tools): MAX_RunPythonModuleCMD imports this module and calls
# open_loop_rebuild(). Like Maya's Rebuild Curve, for an edge loop: the edge count, Keep Shape,
# Even / Smart Spacing.
# Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# Reduce (N -> M, M >= N/2): one vertex in every k is removed from each loop, spread evenly.
#   For a removed vertex b (ring neighbours a, c), every edge b-x leaving the loop ("spoke"):
#   - x is removed too (a parallel selected loop, same count): the spoke is deleted, 2 quads -> 1 quad.
#   - otherwise the faces a-b-x and c-b-x are cut a-x and c-x, then the spoke is deleted:
#     the strip becomes the triangle transition (a,a',x) (a,x,c) (c,x,c').
#   - a face that already is a triangle (a fan to a pole) is not cut, only the spoke is deleted.
#   polyDelEdge -cleanVertices then removes b (left with 2 edges), so a-c becomes one straight edge.
# Increase (N -> M, M <= 2N): a vertex is inserted in the middle of one edge in every k, then joined:
#   - to the same new vertex on a parallel selected loop (through the quad between them),
#   - to the opposite vertex of a triangle (then the diagonals a-x / c-x are removed where the 2
#     triangles make a quad: the exact undo of Reduce),
#   - to both far corners of a quad (a fan of 3 triangles), the opposite corner of a pentagon;
#     a bigger n-gon (a cylinder cap) is not cut, it only gets the new vertex.
#   A second Reduce / Increase on a transition can leave pentagons: they are cut into fans too.
# Keep Shape (Increase, on by default): each new vertex is moved onto the loop's curve, worked out
#   from the loop before the cut: a circle (plane + circle fit, every vertex within 1%) -> exactly
#   on it; else the 4-point curve 9/16(a+c) - 1/16(p+n); next to a corner (turn over the corner
#   angle) or an open end, a quadratic through the 3 points on the other side, so straight runs
#   stay straight and corners stay sharp. UVs stay where the cut put them.
# Loops that are parallel (same count, joined vertex to vertex) are changed at the same places, so
# the removed / inserted vertices line up. Other loops are changed on their own.
# Counts: the buttons list 2^x, 3*2^x and 9*2^x from n/4 to 4n; more than half / double runs in
# 2 passes (one undo). Another typed count works too, with a warning.
# Mirror: a closed loop starts at its fixed vertex: a selected vertex of the loop, else the one on
# its mirror line (through the loop's own centre, in the first of the planes YZ, then XY (Y up) /
# XZ (Z up), then the last, that crosses the loop; object space). Removed / inserted places are
# mirror-symmetric about it, so the fixed vertex (and the opposite one, even counts) stays.
# Shape (found per loop; rebuild_loops(mode=...) can force one): Circle = a closed loop on a circle,
# or an open one on an arc of 45 deg or more (its 2 ends stay); Corners = any other closed loop;
# Freeform = any other open loop (its 2 ends stay). In Corners / Freeform a turn over the corner
# angle (65 deg, each its own) is a corner that stays sharp; the rest follows the curve.
# Even Spacing: Circle -> every vertex evenly round the circle (closed: the fixed one exactly on
# the mirror line; open: evenly along the arc between its ends); Corners / Freeform -> corners,
# ends and the fixed vertex stay, each run between them evenly along its curve. A forced Circle on
# a closed loop that is not one makes it round (as Ari Circle Vertex: bounding box centre, mean
# radius). Apply at the same count: only that.
# Smart Spacing (Corners / Freeform, instead of Even): the same, but more vertices go where the run
# turns hard. Focus 0-90% says how much (0 = Even); see _smart_weights in max_loop_rebuild_shape.py.
# Every new cut (transition triangles, fans, cuts between parallel loops) is a soft edge; the old
# edges and the loop's own edges keep their hard / soft.
# Relative (-3 -2 -1 +1 +2 +3, or +/- Edges + Enter / OK): each loop goes from its own count, so
# 15 / 8 / 9 with -1 -> 14 / 7 / 8 (a closed loop keeps 3 edges, an open one 1). 0 typed: every loop
# keeps its count and is not cut, only its vertices are spread again (Even / Smart Spacing).
# Repeat last (G): the Relative buttons and both OK buttons register themselves (repeat_run): G does the
# same step / count on the loops selected now, also with the window closed (the saved settings).
# Change the shape: loops that all look the same (and are all closed, or all open) can be switched:
# closed Circle <-> Corners, open Circle <-> Freeform. A click on the shape only picks it, the next
# count / step (0 too) uses it: Circle makes a closed loop round, bends an open one into an arc (its 2
# ends stay). It holds until other loops are selected. Mixed loops: each as it looks.
# Window: a count button (or Edges + Enter / OK) changes the mesh at once, one undo step. Shift, right
# after it, takes it back and does the same count one vertex further along the loop. Shape buttons
# light up for the shapes found in the selection and open that shape's own settings (Circle: Even
# Spacing; Corners and Freeform: Corner angle, Keep Shape, Spacing Off / Even / Smart, Focus).
#
# Files (all in MAX_Collections/LoopRebuild, flat: MAX_RunPythonModuleCMD puts this folder on
# sys.path; every name starts with max_loop_rebuild_ so no other tool's module can clash):
#   max_loop_rebuild.py         this file: the window (open_loop_rebuild), each shape's settings
#   max_loop_rebuild_apply.py   describe, where to cut, rebuild_loops (one undo), Shift
#   max_loop_rebuild_mesh.py    the cuts: Reduce, Increase, pentagon fix
#   max_loop_rebuild_shape.py   circle / arc fit, Circle / Corners / Freeform, Keep Shape, Even / Smart Spacing
#   max_loop_rebuild_loops.py   reading the mesh and the selection, ordered loops, mirror, parallel loops
#   max_loop_rebuild_base.py    shared names, edge counts, spreading places, vector maths (no Maya)
# Each part imports only the ones below it in that list.
from __future__ import division, print_function

import sys as _sys

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other parts where Install put them.
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/LoopRebuild"
    if _dir not in _sys.path:
        _sys.path.insert(0, _dir)

import re
import maya.cmds as cmds
import maya.mel as mel

import max_loop_rebuild_base
import max_loop_rebuild_loops
import max_loop_rebuild_shape
import max_loop_rebuild_mesh
import max_loop_rebuild_apply

# The button reloads only this file: reload the parts too (each after the ones it imports), so an
# edited part works without restarting Maya.
try:
    from importlib import reload as _reload     # Python 3
except ImportError:
    _reload = reload                            # Python 2 (Maya 2018-2020): built in
for _part in (max_loop_rebuild_base, max_loop_rebuild_loops, max_loop_rebuild_shape,
              max_loop_rebuild_mesh, max_loop_rebuild_apply):
    _reload(_part)

from max_loop_rebuild_base import CORNER_DEG, MODES, nice_counts
from max_loop_rebuild_shape import classify
from max_loop_rebuild_apply import apply_count, describe, rebuild_loops, shift_last


WINDOW = 'MAXLoopRebuildWindow'
TITLE = 'Loop Rebuild'
# Controls and optionVars all start with MAXLR_ (Max Loop Rebuild). A checkbox of a shape's settings
# keeps its value in an optionVar of its own name.
F_TARGET = 'MAXLR_target'
F_DELTA = 'MAXLR_delta'         # Relative: +/- edges typed
DELTAS = (-3, -2, -1, 0, 1, 2, 3)   # Relative buttons
B_OK, B_OK_DELTA = 'MAXLR_okEdges', 'MAXLR_okDelta'
PRODUCTS = 'tranthangminh.github.io/products'
T_INFO = 'MAXLR_info'
L_COUNTS = 'MAXLR_counts'
F_CORNER = 'MAXLR_corner'
OV_CORNER = 'MAXLR_cornerDeg'   # optionVar: corner angle (Corners)
F_CORNER_FREE = 'MAXLR_cornerFreeform'
OV_CORNER_FREE = 'MAXLR_cornerDegFreeform'  # optionVar: corner angle (Freeform)
COMMON = (12, 16, 24, 32)       # counts used most: orange buttons
SLOTS = 6                       # count buttons per column (n/4..n and n..4n never hold more)


def _token(name, fallback):
    try:
        mel.eval('if (!`exists MAX_ThemeInitCMD`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Theme.mel";'
                 % cmds.internalVar(userAppDir=True))
        mel.eval('MAX_ThemeInitCMD();')
        v = mel.eval('global float $gMAX_%s[]; $tmp_maxlr = $gMAX_%s;' % (name, name))
        if v and len(v) == 3:
            return tuple(v)
    except Exception:
        pass
    return fallback


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(int(max(0.0, min(1.0, c)) * 255 + 0.5) for c in rgb)


ORANGE = (0.859, 0.580, 0.337)
PLAIN = (0.365, 0.365, 0.365)
DARK = (0.204, 0.204, 0.204)
LINE_H = 18     # one line of the info text (13px)
COL_GAP = 20    # px between the Reduce and Increase columns (a line in the middle)
# shapes found, shapes the selection can be switched to, the one picked (None = as it looks) and the
# selections it holds for, settings shown, count buttons
_ui = {'kinds': set(), 'can': set(), 'force': None, 'keys': set(), 'open': 'circle', 'panel': None, 'slots': {}}


def _form_rows(form, rows):
    """Lay controls in a formLayout by percent of its width, so they stretch with the window:
    rows = [(height, [(control, left %, right %, left gap px, right gap px)], gap above px)].
    Sets the form height (fixed: the window never grows under the controls)."""
    above, total = None, 0
    for h, cells, gap in rows:
        for ctrl, l, r, gl, gr in cells:
            cmds.formLayout(form, e=True, attachPosition=[(ctrl, 'left', gl, l), (ctrl, 'right', gr, r)])
            if above is None:
                cmds.formLayout(form, e=True, attachForm=[(ctrl, 'top', 0)])
            else:
                cmds.formLayout(form, e=True, attachControl=[(ctrl, 'top', gap, above)])
        total += h + (gap if above is not None else 0)
        above = cells[0][0]
    cmds.formLayout(form, e=True, h=total)


def _ui_check(name):
    """A shape's checkbox (window closed: the value it had)."""
    return cmds.checkBox(name, q=True, v=True) if cmds.checkBox(name, exists=True) else bool(_ov_int(name))


def _ui_deg():
    """Corner angle per shape (Corners / Freeform each have their own)."""
    out = {}
    for kind, (field, ov) in ANGLE_OPTS.items():
        out[kind] = cmds.floatField(field, q=True, v=True) if cmds.floatField(field, exists=True) else _ov_int(ov, CORNER_DEG)
    return out


def _ui_settings():
    """(keep_shape, spacing) per shape, from each shape's own settings. Circle always keeps its shape
    (new vertices on the circle / arc)."""
    keep = {'circle': True, 'corners': _ui_check('MAXLR_keepCorners'), 'freeform': _ui_check('MAXLR_keepFreeform')}
    even = {'circle': _ui_check('MAXLR_evenCircle')}
    for key in SPACING:
        s = _space(key)
        even[key] = ('smart', _focus(key) / 100.0) if s == 2 else bool(s)
    return keep, even


def _sel_key():
    return frozenset(cmds.ls(sl=True, long=True) or [])


def _forced():
    """The shape picked for these loops, None = as they look. Other loops selected: forgotten (the
    selections the tool itself left, before and after a change, count as the same loops: Undo too)."""
    if _sel_key() not in _ui['keys']:
        _ui['force'] = None
        _ui['keys'] = set([_sel_key()])
    return _ui['force']


def _ui_run(target, delta=None):
    """A click changes the mesh at once (one undo step)."""
    keep, even = _ui_settings()
    mode = _forced()
    rebuild_loops(target, 0, keep_shape=keep, even=even, mode=mode, corner_deg=_ui_deg(), delta=delta)
    _ui['keys'].add(_sel_key())
    _ui_refresh()


def repeat_run(what, n):
    """What G (Repeat Last) calls: what = 'edges' (to n edges) or 'delta' (by n)."""
    if what == 'delta':
        _ui_run(0, n)
    else:
        _ui_run(n)


def _repeatable(what, n):
    """Run it and make it Maya's last command, so G does it again. The command finds the tool by
    itself (it also works as a shortcut of Shortcut Master, after a restart)."""
    repeat_run(what, n)
    code = ("import sys, maya.cmds as _mlr; _mlr = _mlr.internalVar(userAppDir=True) + "
            "'scripts/MayaTools/MAX_Collections/LoopRebuild'; _mlr in sys.path or sys.path.insert(0, _mlr); "
            "import max_loop_rebuild as _mlr; _mlr.repeat_run('%s', %d)" % (what, n))
    cmds.repeatLast(addCommand='python("%s")' % code,
                    addCommandLabel='Loop Rebuild ' + ('%+d' % n if what == 'delta' and n else str(n)))


def _ui_enter(*args):
    """Edges + Enter (or OK): any count, also one that is not 2^x / 3*2^x / 9*2^x."""
    _repeatable('edges', cmds.intField(F_TARGET, q=True, v=True))


def _ui_delta(d):
    """Relative: each selected loop goes from its own count by d (15 / 8 / 9, -1 -> 14 / 7 / 8)."""
    def run(*args):
        _repeatable('delta', d)
    return run


def _ui_delta_enter(*args):
    """+/- Edges + Enter (or OK): any step, -10 or +5... 0 = only spread the vertices again."""
    _ui_delta(cmds.intField(F_DELTA, q=True, v=True))()


def _ui_slot(name):
    def run(*args):
        count = _ui['slots'].get(name)
        if not count:
            return
        cmds.intField(F_TARGET, e=True, v=count)
        _ui_run(count)
    return run


def _ui_shift(*args):
    shift_last()
    _ui['keys'].add(_sel_key())
    _ui_refresh()


# Each shape found in the selection, or that it can be switched to, lights its button; the others are
# dark and cannot be clicked. A lit button opens that shape's own settings below (the open one is
# orange), and picks that shape when the loops can be switched.
SHAPE_OPTS = {
    'circle': [('MAXLR_evenCircle', 'Even Spacing',
                'Every vertex evenly round the circle; the fixed vertex (selected, or on the mirror line) '
                'and its opposite stay. An open arc: evenly along it, its 2 ends stay. '
                'Moves the old vertices too.')],
    'corners': [('MAXLR_keepCorners', 'Keep Shape',
                 'New vertices go on the curve of each run between corners (straight runs stay straight). '
                 'Off: in the middle of the edge.')],
    'freeform': [('MAXLR_keepFreeform', 'Keep Shape',
                  'New vertices go on the curve of each run between corners (straight runs stay straight, '
                  'corners stay sharp). Off: in the middle of the edge.')],
}
# Spacing of Corners / Freeform: (optionVar 0 Off / 1 Even / 2 Smart, its default, optionVar of the
# Focus in %, its default, what stays in place). Circle: the Even Spacing checkbox, on by default.
SPACING = {'corners': ('MAXLR_spaceCorners', 1, 'MAXLR_focusCorners', 75, 'Corners and the fixed vertex stay'),
           'freeform': ('MAXLR_spacingFreeform', 2, 'MAXLR_focusPctFreeform', 75, 'The 2 ends and the corners stay')}
SPACES = (('Off', 'The vertices stay where they are'),
          ('Even', '%s, each run between them evenly along its curve. Moves the old vertices too.'),
          ('Smart', '%s, each run between them gets more vertices where it turns hard, fewer where it is '
                    'straight (Focus: how much). Moves the old vertices too.'))
FOCUS_MAX, FOCUS_STEP = 90, 5      # the slider moves by 5, the field takes any number
ANGLE_OPTS = {'corners': (F_CORNER, OV_CORNER), 'freeform': (F_CORNER_FREE, OV_CORNER_FREE)}
CHECK_H = 18        # one checkbox row of a shape's settings
ANGLE_H = 20        # the Corner angle row
SPACE_H = 22        # the Spacing row, and the Focus row (only with Smart)
PANEL_RS = 2


def _ov_int(name, default=1):
    """A shape's own on / off setting (on the first time)."""
    return cmds.optionVar(q=name) if cmds.optionVar(exists=name) else default


def _space(key):
    """Spacing of a shape: 0 Off, 1 Even, 2 Smart."""
    return int(_ov_int(*SPACING[key][:2]))


def _focus(key):
    return max(0, min(FOCUS_MAX, int(_ov_int(*SPACING[key][2:4]))))


def _panel_h(key):
    """Height of a shape's settings."""
    if key not in SPACING:
        return CHECK_H
    rows = [ANGLE_H, CHECK_H, SPACE_H] + ([SPACE_H] if _space(key) == 2 else [])
    return sum(rows) + PANEL_RS * (len(rows) - 1)


def _grow(px):
    """The window px taller (or shorter)."""
    try:
        cmds.window(WINDOW, e=True, h=max(120, cmds.window(WINDOW, q=True, h=True) + px))
    except Exception:
        pass


def _ui_space_paint(key):
    """The chosen Spacing button orange, the Focus row only with Smart."""
    now = _space(key)
    for i in range(len(SPACES)):
        cmds.button('MAXLR_space_%s_%d' % (key, i), e=True,
                    bgc=_token('cOrange', ORANGE) if i == now else _token('bgControl', PLAIN))
    cmds.formLayout('MAXLR_focusRow_' + key, e=True, manage=(now == 2))


def _ui_space(key, value):
    def run(*args):
        old = _panel_h(key)
        cmds.optionVar(iv=(SPACING[key][0], value))
        _ui_space_paint(key)
        _grow(_panel_h(key) - old)
    return run


def _ui_focus(key, step=1):
    """Focus typed or dragged (in steps): keep it, the field and the slider show the same."""
    def run(v):
        v = max(0, min(FOCUS_MAX, (int(v) + step // 2) // step * step))
        cmds.optionVar(iv=(SPACING[key][2], v))
        cmds.intField('MAXLR_focusField_' + key, e=True, v=v)
        cmds.intSlider('MAXLR_focusSlider_' + key, e=True, v=v)
    return run


def _ui_space_rows(key):
    """Spacing [Off] [Even] [Smart], and under it Focus [50] % with a slider."""
    stay = SPACING[key][4]
    form = cmds.formLayout()
    lb = cmds.text(l='Spacing', al='right', h=SPACE_H)
    bs = [cmds.button('MAXLR_space_%s_%d' % (key, i), l=label, h=SPACE_H, c=_ui_space(key, i),
                      ann=ann % stay if '%s' in ann else ann) for i, (label, ann) in enumerate(SPACES)]
    cmds.setParent('..')
    _form_rows(form, [(SPACE_H, [(lb, 0, 28, 0, 4), (bs[0], 28, 52, 0, 0), (bs[1], 52, 76, 1, 0),
                                 (bs[2], 76, 100, 1, 0)], 0)])
    form = cmds.formLayout('MAXLR_focusRow_' + key)
    ann = 'The higher, the more vertices go where the loop turns hard (0 = Even, %d at most)' % FOCUS_MAX
    lb = cmds.text(l='Focus %', al='right', h=SPACE_H)
    fi = cmds.intField('MAXLR_focusField_' + key, v=_focus(key), min=0, max=FOCUS_MAX, h=SPACE_H, cc=_ui_focus(key), ann=ann)
    sl = cmds.intSlider('MAXLR_focusSlider_' + key, v=_focus(key), min=0, max=FOCUS_MAX, h=SPACE_H,
                        s=FOCUS_STEP, cc=_ui_focus(key, FOCUS_STEP), dc=_ui_focus(key, FOCUS_STEP), ann=ann)
    cmds.setParent('..')
    _form_rows(form, [(SPACE_H, [(lb, 0, 28, 0, 4), (fi, 28, 44, 0, 0), (sl, 44, 100, 4, 0)], 0)])
    _ui_space_paint(key)


def _ui_show_panel(key):
    """Show the settings of one shape; the window grows / shrinks by the difference."""
    old = _ui.get('panel')
    if old == key:
        return
    for k, _ in MODES:
        p = 'MAXLR_panel_' + k
        if cmds.columnLayout(p, exists=True):
            cmds.columnLayout(p, e=True, manage=(k == key))
    _ui['panel'] = key
    if old is not None:
        _grow(_panel_h(key) - _panel_h(old))


def _ui_paint():
    """Shape buttons: lit (clickable) for the shapes found or that can be picked, orange for the open
    one, dark for the rest. No selection: all dark, the last settings stay open."""
    kinds = _ui['kinds'] | _ui['can']
    if _ui['can']:              # one shape: the open settings are always the ones in use
        _ui['open'] = _ui['force'] or list(_ui['kinds'])[0]
    elif kinds and _ui['open'] not in kinds:
        _ui['open'] = [k for k, _ in MODES if k in kinds][0]
    on = _token('cOrange', ORANGE)
    lit = _token('bgControl', PLAIN)
    dark = _token('bgTertiary', DARK)
    for key, _ in MODES:
        b = 'MAXLR_mode_' + key
        if cmds.button(b, exists=True):
            found = key in kinds
            cmds.button(b, e=True, en=found, bgc=(on if key == _ui['open'] else lit) if found else dark)
    _ui_show_panel(_ui['open'])


def _ui_open(key):
    def run(*args):
        _forced()               # other loops since the last refresh: forget the picked shape first
        if key in _ui['can']:
            _ui['force'] = None if _ui['kinds'] == set([key]) else key
            _ui_refresh()
        elif key in _ui['kinds']:
            _ui['open'] = key
            _ui_paint()
    return run


def _qt_widget(ctrl):
    """(QWidget, QtGui, QtWidgets) of a Maya control, or (None, None, None). PySide6 (2025+) or
    PySide2 (2018-2024)."""
    try:
        import maya.OpenMayaUI as omui
        try:
            from shiboken6 import wrapInstance
            from PySide6 import QtGui, QtWidgets
        except ImportError:
            from shiboken2 import wrapInstance
            from PySide2 import QtGui, QtWidgets
        ptr = omui.MQtUtil.findControl(ctrl)
        if not ptr:
            return None, None, None
        try:
            addr = long(ptr)    # Python 2
        except NameError:
            addr = int(ptr)
        return wrapInstance(addr, QtWidgets.QWidget), QtGui, QtWidgets
    except Exception:
        return None, None, None


def _text_color(ctrl, rgb):
    """Label colour of a button (rgb, or None = the normal colour). False when Qt is not reachable."""
    w, QtGui, QtWidgets = _qt_widget(ctrl)
    if w is None:
        return False
    try:
        roles = getattr(QtGui.QPalette, 'ColorRole', QtGui.QPalette)
        base = QtWidgets.QApplication.palette()
        pal = w.palette()
        for name in ('ButtonText', 'WindowText', 'Text'):
            role = getattr(roles, name)
            pal.setColor(role, QtGui.QColor(_hex(rgb)) if rgb else base.color(role))
        w.setPalette(pal)
        return True
    except Exception:
        return False


def _ui_info(text):
    """The info at the top, one line per loop size ending in its shape, the edge counts in bold
    orange. The text grows with its lines and the window grows with it."""
    hot = '<span style="color:%s; font-weight:bold">%%s</span>' % _hex(_token('cOrange', ORANGE))
    lines = []
    for line in text.split('\n'):
        line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        lines.append(re.sub(r'(\d+ edges)', lambda m: hot % m.group(1), line))
    h = len(lines) * LINE_H + 6
    old = cmds.text(T_INFO, q=True, h=True)
    cmds.text(T_INFO, e=True, l='<span style="font-size:13px">%s</span>' % '<br>'.join(lines), h=h)
    if h != old:
        try:
            cmds.window(WINDOW, e=True, h=max(120, cmds.window(WINDOW, q=True, h=True) + h - old))
        except Exception:
            pass


def _ui_refresh(*args):
    """Info, count buttons and the shapes found."""
    if not cmds.window(WINDOW, exists=True):
        return
    text, n, kinds, ends = describe(deg=_ui_deg())
    _ui['kinds'] = kinds
    # loops that all look the same can be switched (Corners = closed, Freeform = open)
    _ui['can'] = set(['circle', 'corners' if True in ends else 'freeform']) if len(kinds) == len(ends) == 1 else set()
    if _forced() not in _ui['can']:
        _ui['force'] = None
    if _ui['force'] and _ui['force'] not in kinds:      # (Freeform -> Circle)
        names = dict(MODES)
        old = names[list(kinds)[0]]
        text = text.replace('(%s)' % old, u'(%s \u2192 %s)' % (old, names[_ui['force']]))
    _ui_info(text)
    _ui_paint()
    red, inc = nice_counts(n) if n else ([], [])
    plain = _token('bgControl', PLAIN)
    orange = _token('cOrange', ORANGE)
    _ui['slots'] = {}
    for prefix, counts in (('MAXLR_r', red[::-1]), ('MAXLR_i', inc)):
        for i in range(SLOTS):
            b = prefix + str(i)
            if not cmds.button(b, exists=True):
                continue
            if i < len(counts):
                c = counts[i]
                _ui['slots'][b] = c
                two = c * 2 < n or c > 2 * n
                common = c in COMMON
                cmds.button(b, e=True, l=str(c), en=True, bgc=plain,
                            ann='%d -> %d edges per loop%s' % (n, c, ' (2 passes)' if two else ''))
                # suggested counts: orange text (orange button where Qt is not reachable)
                if not _text_color(b, orange if common else None) and common:
                    cmds.button(b, e=True, bgc=orange)
            else:
                cmds.button(b, e=True, l='', en=False, bgc=plain, ann='')
                _text_color(b, None)
    if n and cmds.intField(F_TARGET, q=True, v=True) in (0, n):
        cmds.intField(F_TARGET, e=True, v=red[-1] if red else n)


def _mark_repeat(buttons):
    """The repeat icon in the corner of buttons G can repeat, as in MAX Collections (missing: no icon)."""
    try:
        mel.eval('if (!`exists maxButton`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Widgets.mel";'
                 % cmds.internalVar(userAppDir=True))
        for b in buttons:
            mel.eval('maxButton("%s", "-repeatCorner 1 -cornerIcon MAX_Collections/LoopRebuild/repeat-last.png");' % b)
    except Exception:
        pass


def _ui_corner(ov):
    """A shape's corner angle changed: keep it (it says which vertices stay sharp)."""
    def run(v):
        cmds.optionVar(fv=(ov, float(v)))
    return run


def open_loop_rebuild(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    if cmds.windowPref(WINDOW, exists=True):
        cmds.windowPref(WINDOW, remove=True)
    header = _token('headerModel', (0.391, 0.336, 0.287))
    plain = _token('bgControl', PLAIN)
    again = _token('repeatLast', (0.314, 0.314, 0.314))      # buttons G can repeat (+ the corner icon)
    _ui['force'], _ui['keys'] = None, set()
    cmds.window(WINDOW, title=TITLE, rtf=True, mnb=False, mxb=False, w=300)
    cmds.columnLayout(adj=True)
    cmds.frameLayout(lv=False, bv=False, mw=6, mh=6)     # no header: the window title says it
    cmds.columnLayout(adj=True, rs=5)
    cmds.text(T_INFO, l='Select edge loops', al='left', h=LINE_H + 6, w=100)

    # Reduce | Increase: 2 columns of 3 x 2 buttons, made once (the window keeps its height)
    # 300 divisions: each third of a half is a whole number (50), so the 6 columns are equal
    form = cmds.formLayout(L_COUNTS, nd=300)
    lr = cmds.text(l='Reduce', al='left', fn='smallPlainLabelFont', h=16)
    li = cmds.text(l='Increase', al='left', fn='smallPlainLabelFont', h=16)
    rb = [cmds.button('MAXLR_r%d' % i, l='', h=24, en=False, bgc=plain, c=_ui_slot('MAXLR_r%d' % i))
          for i in range(SLOTS)]
    ib = [cmds.button('MAXLR_i%d' % i, l='', h=24, en=False, bgc=plain, c=_ui_slot('MAXLR_i%d' % i))
          for i in range(SLOTS)]
    sep = cmds.separator(style='single', horizontal=False, w=2)
    cmds.setParent('..')
    # 20px between the 2 columns, a thin line in the middle. Every button gives up the same px
    # (t) so all 6 are equally wide: 1px between buttons, `half` px at the middle line.
    half = COL_GAP // 2
    t = (half + 2) // 3
    cols = ((0, 50), (50, 100), (100, 150))
    red_off = ((0, t), (1 - t, 2 * t - 1), (2 - 2 * t, half))
    inc_off = ((half, 2 - 2 * t), (2 * t - 1, 1 - t), (t, 0))
    rows = [(16, [(lr, 0, 150, 0, half), (li, 150, 300, half, 0)], 0)]
    for r in range(SLOTS // 3):
        cells = [(rb[r * 3 + j], a, b) + red_off[j] for j, (a, b) in enumerate(cols)]
        cells += [(ib[r * 3 + j], a + 150, b + 150) + inc_off[j] for j, (a, b) in enumerate(cols)]
        rows.append((24, cells, 2 if r == 0 else 1))
    _form_rows(form, rows)
    cmds.formLayout(form, e=True, attachForm=[(sep, 'top', 0), (sep, 'bottom', 0)],
                    attachPosition=[(sep, 'left', -1, 150)])

    # Edges + Enter / OK: any count. Shift: the last change again, one vertex further along the loop.
    form = cmds.formLayout()
    le = cmds.text(l='Edges', al='right', h=24)
    cmds.intField(F_TARGET, v=0, h=24, ec=_ui_enter,
                  ann='Type an edge count and press Enter or OK (the same count: only Even / Smart Spacing)')
    bo = cmds.button(B_OK, l='OK', h=24, bgc=again, c=_ui_enter, ann='Every selected loop to the edge count typed (G repeats it)')
    bs = cmds.button(l='Shift', h=24, bgc=plain, c=_ui_shift,
                     ann='Right after a change: the same count again, the removed / added vertices one '
                         'vertex further along the loop (still one undo step)')
    cmds.setParent('..')
    _form_rows(form, [(24, [(le, 0, 20, 0, 4), (F_TARGET, 20, 50, 0, half), (bo, 50, 75, half, 0),
                            (bs, 75, 100, 1, 0)], 0)])

    # Relative: each loop from its own count (15 / 8 / 9, -1 -> 14 / 7 / 8). 7 equal buttons, Respace (0,
    # orange text) in the middle, a note about it under them; a line above, the Settings header below.
    cmds.separator(style='in', h=6)
    # Respace is wider (its word + the repeat corner icon); the step buttons share the rest
    widths = [160 if d == 0 else 100 for d in DELTAS]
    form = cmds.formLayout(nd=sum(widths))
    lm = cmds.text(l=u'Relative \u2212', al='left', fn='smallPlainLabelFont', h=16)
    lp = cmds.text(l='Relative +', al='right', fn='smallPlainLabelFont', h=16)
    db = [cmds.button('MAXLR_d%d' % j, l=('%+d' % d if d else 'Respace').replace('-', u'\u2212'), h=24, bgc=again, c=_ui_delta(d),
                      ann=('Every selected loop %s %d edge%s from its own count (one undo step, G repeats it)'
                           % ('loses' if d < 0 else 'gains', abs(d), '' if abs(d) == 1 else 's')) if d else
                          'Every loop keeps its edge count, only its edges are spaced again (Even / Smart '
                          'Spacing, or the shape picked below). G repeats it')
          for j, d in enumerate(DELTAS)]
    l0 = cmds.text(l='Respace = same edge count, only re-spaces the edges', al='center', fn='smallPlainLabelFont', h=16)
    cmds.setParent('..')
    edges = [sum(widths[:j]) for j in range(len(widths) + 1)]
    cells = [(b, edges[j], edges[j + 1], 1 if j else 0, 0) for j, b in enumerate(db)]
    mid, full = edges[-1] // 2, edges[-1]
    _form_rows(form, [(16, [(lm, 0, mid, 0, 0), (lp, mid, full, 0, 0)], 0), (24, cells, 2), (16, [(l0, 0, full, 0, 0)], 1)])
    form = cmds.formLayout()
    ld = cmds.text(l=u'\u00b1 Edges', al='right', h=24)
    cmds.intField(F_DELTA, v=-1, h=24, ec=_ui_delta_enter,
                  ann='Type a step (-4, +5...) and press Enter or OK: every selected loop changes by it. '
                      '0: every loop keeps its count, only its vertices are spread again (Even / Smart Spacing)')
    bd = cmds.button(B_OK_DELTA, l='OK', h=24, bgc=again, c=_ui_delta_enter,
                     ann='Every selected loop changes by the step typed (G repeats it)')
    cmds.setParent('..')
    _form_rows(form, [(24, [(ld, 0, 20, 0, 4), (F_DELTA, 20, 75, 0, half), (bd, 75, 100, 1, 0)], 0)])
    cmds.setParent('..')
    cmds.setParent('..')

    cmds.frameLayout(l='Settings', bgc=header, mw=6, mh=6)
    cmds.columnLayout(adj=True, rs=5)
    cmds.text(l='Shape (loops of one shape can be switched)', al='left', fn='smallPlainLabelFont')
    tips = {'circle': 'Closed loops on a circle, open loops on an arc (45 deg or more): their own settings. Picked for '
                      'loops of another shape: the next count or step (0 too) makes them round / an arc',
            'corners': 'Any other closed loop (with or without corners): its own settings. Can be picked for circles',
            'freeform': 'Any other open loop (its 2 ends stay): its own settings. Can be picked for arcs'}
    form = cmds.formLayout(nd=300)      # 3 equal thirds (100 divisions: 33 / 34 / 33)
    mb = [cmds.button('MAXLR_mode_' + key, l=label, h=24, bgc=plain, en=False, c=_ui_open(key), ann=tips[key])
          for key, label in MODES]
    cmds.setParent('..')
    _form_rows(form, [(24, [(mb[0], 0, 100, 0, 0), (mb[1], 100, 200, 1, 0), (mb[2], 200, 300, 1, 0)], 0)])

    def check(name, label, ann):
        cmds.checkBox(name, l=label, h=CHECK_H, v=bool(_ov_int(name)), ann=ann,
                      cc=lambda v, n=name: cmds.optionVar(iv=(n, int(bool(v)))))

    _ui['panel'] = _ui['open']      # the window is sized with this one shown
    for key, _ in MODES:
        cmds.columnLayout('MAXLR_panel_' + key, adj=True, rs=PANEL_RS, manage=(key == _ui['open']))
        if key in ANGLE_OPTS:
            field, ov = ANGLE_OPTS[key]
            v = cmds.optionVar(q=ov) if cmds.optionVar(exists=ov) else CORNER_DEG
            cmds.rowLayout(nc=2, h=ANGLE_H, cw2=(84, 50), ct2=('both', 'both'), co2=(0, 2))
            cmds.text(l='Corner angle', al='right')
            cmds.floatField(field, v=v, min=1, max=179, pre=0, cc=_ui_corner(ov),
                            ann='A turn sharper than this (degrees) is a corner: it stays sharp, '
                                'the runs between corners follow their curve')
            cmds.setParent('..')
        for name, label, ann in SHAPE_OPTS[key]:
            check(name, label, ann)
        if key in SPACING:
            _ui_space_rows(key)
        cmds.setParent('..')
    cmds.setParent('..')
    cmds.setParent('..')
    cmds.text(l='More products: <a href="https://%s" style="color:%s">%s</a>'
                % (PRODUCTS, _hex(_token('cOrange', ORANGE)), PRODUCTS), hl=True, al='center', h=22, ann='Open the website')
    _mark_repeat([B_OK, B_OK_DELTA] + ['MAXLR_d%d' % j for j in range(len(DELTAS))])
    _text_color('MAXLR_d%d' % DELTAS.index(0), _token('cOrange', ORANGE))   # Respace: orange text
    cmds.showWindow(WINDOW)
    cmds.scriptJob(e=['SelectionChanged', _ui_refresh], parent=WINDOW)
    cmds.scriptJob(e=['Undo', _ui_refresh], parent=WINDOW)
    _ui_refresh()


# Pasted in the Script Editor (Python tab) and run: open the window. Imported (the MAX Collections
# button, MAX_RunPythonModuleCMD): nothing runs until the button calls open_loop_rebuild().
if __name__ == "__main__":
    open_loop_rebuild()
