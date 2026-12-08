# MAX View Flatten: press the selected points flat as seen in the view, like squashing a lattice.
# Python 2 and 3 (Maya 2018-2027), maya.cmds + maya.api.OpenMaya only.
# MAX Collections button (Model > Tools): MAX_RunPythonModuleCMD imports this module and calls
# open_view_flatten(). Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# Squash: onto the line between the 2 ends (the 2 points furthest apart on the screen, they stay).
#   Horizontal / Vertical: points only move left-right / up-down, so heights 10, 8, 2 stay 10, 8, 2.
#   Perpendicular: the shortest way, square to the line.
# Point: one point in the view. Nothing is merged.
# The depth (distance from the camera) never changes, so a patch of faces becomes a flat surface.
# Slide along: Edge / Surface reach the same line along the mesh instead; heights and depth can change.
#   Point has no edge that leads to it: Edge works as Surface there.
# The view gives a direction only, perspective is left out (else the surface would come out slanted).
#
# Files (all in MAX_Collections/ViewFlatten):
#   max_view_flatten.py          this file: run (one undo), the window
#   max_view_flatten_slide.py    along the edges / the surface
#   max_view_flatten_target.py   the 2 ends, the line or point to reach
#   max_view_flatten_base.py     vector maths, the view, the selection, reading a mesh
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other parts where Install put them.
    import sys as _sys
    import maya.mel as _mel
    _sys.path.insert(0, _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ViewFlatten")

import maya.cmds as cmds
import maya.mel as mel

import max_view_flatten_base
import max_view_flatten_target
import max_view_flatten_slide

# The button reloads only this file: reload the parts too, so an edited part works without a restart
try:
    from importlib import reload as _reload     # Python 3
except ImportError:
    _reload = reload                            # Python 2
for _part in (max_view_flatten_base, max_view_flatten_target, max_view_flatten_slide):
    _reload(_part)

from max_view_flatten_base import SAY, FlattenError, camera, length, place, selected, sub, view
from max_view_flatten_target import free, target
from max_view_flatten_slide import along_edges, along_surface

WINDOW = 'MAXViewFlattenWindow'
OV_SLIDE, OV_SNAP = 'MAXVF_slide', 'MAXVF_snap'     # optionVars
SLIDES = (('Off', 'Straight move, the depth stays'),
          ('Edge', 'Points slide along their edges, an open end is made longer. Heights can change'),
          ('Surface', 'Points stay on the surface. Heights can change'))
PRODUCTS = 'tranthangminh.github.io/products'
ORANGE, PLAIN = (0.859, 0.580, 0.337), (0.365, 0.365, 0.365)
# (label above, [(kind, button, icon in this folder, tip)])
ROWS = (
    ('Squash onto the line between the 2 ends', (
        ('line_h', 'Horizontal', 'squash-horizontal.png', 'Points move left-right onto the line between the 2 ends, heights stay'),
        ('line_p', 'Perpendicular', 'squash-perpendicular.png', 'Points move the shortest way onto the line between the 2 ends, square to it'),
        ('line_v', 'Vertical', 'squash-vertical.png', 'Points move up-down onto the line between the 2 ends, left-right places stay'))),
    ('Squash into one point', (
        ('point', 'Point', 'point.png', 'All points to one point in the view, depth stays. Nothing is merged'),)))


def flatten(kind, slide=0, snap=False, cam=None):
    """Press the selected points. slide: 0 off, 1 edge, 2 surface. Returns how many points there are."""
    meshes = selected()
    points = [m.pts[v] for m in meshes for v in m.ids]
    if len(points) < 2:
        raise FlattenError('select vertices, edges or faces.')
    axes = view(cam or camera(), snap)
    goal = target(kind, points, axes)
    moves, plain, past = [], 0, 0
    for m in meshes:
        if slide == 1 and not goal.spot:
            new, n, over = along_edges(m, goal)
            past += over
        elif slide:
            new, n = along_surface(m, goal, axes)
        else:
            new, n = dict((v, free(goal, m.pts[v], axes[2])) for v in m.ids), 0
        plain += n
        moves.append((m, new))
    for m, new in moves:
        for v, p in new.items():
            if length(sub(p, m.pts[v])) > 1e-7:
                place(m.node, v, p)
    notes = []
    if plain:
        notes.append('%d points had nothing to slide along and moved straight' % plain)
    if past:
        notes.append('%d points went past the next point on their edge, look for overlaps' % past)
    if notes:
        cmds.warning(SAY + '; '.join(notes) + '.')
    return len(points)


def _ov(name):
    return cmds.optionVar(q=name) if cmds.optionVar(exists=name) else 0


def run(kind):
    """A button, with the window's settings (closed: the last ones). One undo step."""
    cmds.undoInfo(openChunk=True, chunkName='View Flatten')
    try:
        return flatten(kind, _ov(OV_SLIDE), bool(_ov(OV_SNAP)))
    except FlattenError as exc:
        cmds.warning(SAY + str(exc))
    finally:
        cmds.undoInfo(closeChunk=True)


def _press(kind, label):
    """Run it and make it Maya's last command, so G does it again (also as a shortcut of Shortcut Master)."""
    def go(*args):
        run(kind)
        code = ("import sys, maya.cmds as _mvf; _mvf = _mvf.internalVar(userAppDir=True) + "
                "'scripts/MayaTools/MAX_Collections/ViewFlatten'; _mvf in sys.path or sys.path.insert(0, _mvf); "
                "import max_view_flatten as _mvf; _mvf.run('%s')" % kind)
        cmds.repeatLast(addCommand='python("%s")' % code, addCommandLabel='View Flatten ' + label)
    return go


def _token(name, fallback):
    """A MAX Collections theme colour, or the same colour without MAX Collections."""
    try:
        mel.eval('if (!`exists MAX_ThemeInitCMD`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Theme.mel";'
                 % cmds.internalVar(userAppDir=True))
        mel.eval('MAX_ThemeInitCMD();')
        v = mel.eval('global float $gMAX_%s[]; $tmp_maxvf = $gMAX_%s;' % (name, name))
        if v and len(v) == 3:
            return tuple(v)
    except Exception:
        pass
    return fallback


def _row(buttons):
    """Close a formLayout: its buttons share the width."""
    form = cmds.setParent(q=True)
    n = len(buttons)
    for i, b in enumerate(buttons):
        cmds.formLayout(form, e=True, attachForm=[(b, 'top', 0)],
                        attachPosition=[(b, 'left', 1 if i else 0, i * 100 // n), (b, 'right', 0, (i + 1) * 100 // n)])
    cmds.setParent('..')


def _paint():
    for i in range(len(SLIDES)):
        cmds.button('MAXVF_slide%d' % i, e=True, bgc=_token('cOrange', ORANGE) if i == _ov(OV_SLIDE) else _token('bgControl', PLAIN))


def _set_slide(i):
    def go(*args):
        cmds.optionVar(iv=(OV_SLIDE, i))
        _paint()
    return go


def open_view_flatten(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    if cmds.windowPref(WINDOW, exists=True):
        cmds.windowPref(WINDOW, remove=True)
    again = _token('repeatLast', (0.314, 0.314, 0.314))      # buttons G can repeat (+ the corner icon)
    cmds.window(WINDOW, title='View Flatten', rtf=True, mnb=False, mxb=False, w=290)
    cmds.columnLayout(adj=True)
    cmds.frameLayout(lv=False, bv=False, mw=6, mh=6)
    cmds.columnLayout(adj=True, rs=3)
    marks = []
    icons = cmds.internalVar(userAppDir=True) + 'scripts/MayaTools/MAX_Collections/ViewFlatten/'
    for label, buttons in ROWS:
        cmds.text(l=label, al='left', fn='smallPlainLabelFont', h=16)
        cmds.formLayout()
        made = [cmds.iconTextButton('MAXVF_' + kind, l=text, i=icons + icon, st='iconAndTextVertical', h=50, bgc=again,
                                    c=_press(kind, text), ann=tip + ' (G repeats it)')
                for kind, text, icon, tip in buttons]
        _row(made)
        marks += made
    cmds.setParent('..')
    cmds.setParent('..')
    cmds.frameLayout(l='Settings', bgc=_token('headerModel', (0.391, 0.336, 0.287)), mw=6, mh=6)
    cmds.columnLayout(adj=True, rs=3)
    cmds.text(l='Slide along', al='left', fn='smallPlainLabelFont', h=16)
    cmds.formLayout()
    _row([cmds.button('MAXVF_slide%d' % i, l=text, h=24, c=_set_slide(i), ann=tip) for i, (text, tip) in enumerate(SLIDES)])
    cmds.checkBox('MAXVF_snapBox', l='Snap to axis', v=bool(_ov(OV_SNAP)), h=22,
                  cc=lambda v: cmds.optionVar(iv=(OV_SNAP, int(bool(v)))),
                  ann='Use the front / side / top direction nearest to the view (for a perspective view that is a bit turned)')
    cmds.setParent('..')
    cmds.setParent('..')
    cmds.text(l='More products: <a href="https://%s" style="color:#%02x%02x%02x">%s</a>'
                % ((PRODUCTS,) + tuple(int(c * 255 + 0.5) for c in _token('cOrange', ORANGE)) + (PRODUCTS,)),
              hl=True, al='center', h=22, ann='Open the website')
    _paint()
    try:        # the repeat icon of MAX Collections (missing: no icon)
        mel.eval('if (!`exists maxIconTextButton`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Widgets.mel";'
                 % cmds.internalVar(userAppDir=True))
        for b in marks:
            mel.eval('maxIconTextButton("%s", "-repeatCorner 1");' % b)
    except Exception:
        pass
    cmds.showWindow(WINDOW)


if __name__ == "__main__":
    open_view_flatten()
