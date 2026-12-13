# MAX View Flatten: press the selected points flat as seen in the view, like squashing a lattice.
# Python 2 and 3 (Maya 2018-2027), maya.cmds + maya.api.OpenMaya only.
# MAX Collections button (Model > Tools): MAX_RunPythonModuleCMD imports this module and calls
# open_view_flatten(). Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# Squash: onto the line between the 2 ends (the 2 points furthest apart on the screen, they stay).
#   Horizontal / Vertical: points only move left-right / up-down, so heights 10, 8, 2 stay 10, 8, 2.
#   Perpendicular: the shortest way, square to the line.
# Point: one point in the view. Multi Point: the same for each group of points near each other on the
#   screen (groups found from the gaps, or Group distance); a point near nobody stays. Nothing is merged.
# The depth (distance from the camera) never changes, so a patch of faces becomes a flat surface.
# Slide along: Edge / Surface reach the same line along the mesh instead; heights and depth can change.
#   Point has no edge that leads to it: Edge works as Surface there.
# The view gives a direction only, perspective is left out (else the surface would come out slanted).
#
# Files (all in MAX_Collections/ViewFlatten):
#   max_view_flatten.py          this file: run (one undo), the window
#   max_view_flatten_slide.py    along the edges / the surface
#   max_view_flatten_groups.py   Multi Point: which points are near each other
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
import maya.api.OpenMaya as om

import max_view_flatten_base
import max_view_flatten_target
import max_view_flatten_groups
import max_view_flatten_slide

# The button reloads only this file: reload the parts too, so an edited part works without a restart
try:
    from importlib import reload as _reload     # Python 3
except ImportError:
    _reload = reload                            # Python 2
for _part in (max_view_flatten_base, max_view_flatten_target, max_view_flatten_groups, max_view_flatten_slide):
    _reload(_part)

from max_view_flatten_base import SAY, FlattenError, camera, dot, length, place, selected, sub, view
from max_view_flatten_target import free, target
from max_view_flatten_groups import groups
from max_view_flatten_slide import along_edges, along_surface

WINDOW = 'MAXViewFlattenWindow'
OV_SLIDE, OV_SNAP, OV_DIST = 'MAXVF_slide', 'MAXVF_snapAxis', 'MAXVF_groupDist'     # optionVars
SLIDES = (('Off', 'Straight move, the depth stays'),
          ('Edge', 'Points slide along their edges, an open end is made longer. Heights can change'),
          ('Surface', 'Points stay on the surface. Heights can change'))
PRODUCTS = 'tranthangminh.github.io/products'
ORANGE, PLAIN = (0.859, 0.580, 0.337), (0.365, 0.365, 0.365)
# (header, [(kind, button, icon in this folder, tip)])
ROWS = (
    ('Squash onto Line', (
        ('line_h', 'Horizontal', 'squash-horizontal.png', 'Points move left-right onto the line between the 2 ends, heights stay'),
        ('line_p', 'Perpendicular', 'squash-perpendicular.png', 'Points move the shortest way onto the line between the 2 ends, square to it'),
        ('line_v', 'Vertical', 'squash-vertical.png', 'Points move up-down onto the line between the 2 ends, left-right places stay'))),
    ('Squash into Points', (
        ('point', 'Point', 'point.png', 'All points to one point in the view, depth stays. Nothing is merged'),
        ('multi', 'Multi Point', 'multi-point.png', 'Each group of points near each other to its own point. Nothing is merged'))))


def _each_group(points, axes, dist):
    """Multi Point: a Target per point, None for a point that stays."""
    found = groups([(dot(p, axes[0]), dot(p, axes[1])) for p in points], dist)
    many = [g for g in found if len(g) > 1]
    if not many:
        raise FlattenError('no 2 points are closer than the Group distance.')
    goals = [None] * len(points)
    for g in many:
        goal = target('point', [points[i] for i in g], axes)
        for i in g:
            goals[i] = goal
    alone = len(found) - len(many)
    text = '%d points -> %d group%s' % (len(points), len(many), '' if len(many) == 1 else 's')
    text += ', %d left alone' % alone if alone else ''
    print(SAY + text)
    if not cmds.about(batch=True):
        cmds.inViewMessage(assistMessage=text.replace('->', '='), position='topCenter', fade=True)
    return goals


def flatten(kind, slide=0, snap=False, cam=None, dist=0.0):
    """Press the selected points. slide: 0 off, 1 edge, 2 surface. dist: Multi Point's Group distance, cm.
    Returns how many points there are."""
    meshes = selected()
    points = [m.pts[v] for m in meshes for v in m.ids]
    if len(points) < 2:
        raise FlattenError('select vertices, edges or faces.')
    axes = view(cam or camera(), snap)
    every = iter(_each_group(points, axes, dist) if kind == 'multi' else [target(kind, points, axes)] * len(points))
    moves, plain, past = [], 0, 0
    for m in meshes:
        goals = dict((v, t) for v, t in [(v, next(every)) for v in m.ids] if t)
        if slide == 1 and kind.startswith('line'):
            new, n, over = along_edges(m, goals[m.ids[0]])
            past += over
        elif slide:
            new, n = along_surface(m, goals, axes)
        else:
            new, n = dict((v, free(t, m.pts[v], axes[2])) for v, t in goals.items()), 0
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
    """A saved setting. Never set: 0, Snap to axis on."""
    return cmds.optionVar(q=name) if cmds.optionVar(exists=name) else int(name == OV_SNAP)


def run(kind):
    """A button, with the window's settings (closed: the last ones). One undo step."""
    cmds.undoInfo(openChunk=True, chunkName='View Flatten')
    try:
        return flatten(kind, _ov(OV_SLIDE), bool(_ov(OV_SNAP)), dist=om.MDistance.uiToInternal(_ov(OV_DIST)))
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


def _squash_rows(flat, big, tall):
    """Close the formLayout of the squash buttons, their shapes say the direction: Horizontal low and
    wide, Vertical narrow and as high as both rows, Perpendicular the big one."""
    form = cmds.setParent(q=True)
    cmds.formLayout(form, e=True, h=120,
                    attachForm=[(flat, 'left', 0), (flat, 'top', 0), (big, 'left', 0), (big, 'bottom', 0),
                                (tall, 'top', 0), (tall, 'right', 0), (tall, 'bottom', 0)],
                    attachControl=[(big, 'top', 1, flat)],
                    attachPosition=[(flat, 'right', 0, 78), (big, 'right', 0, 78), (tall, 'left', 1, 78)])
    cmds.setParent('..')


def _setting(label, ann=''):
    """A Settings row: the label left (as wide in every row), the control after it."""
    cmds.rowLayout(nc=2, adj=2, h=24, cw=[(1, 92)], cat=[(1, 'left', 2), (2, 'both', 0)])
    cmds.text(l=label, al='left', ann=ann)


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
    header = _token('headerModel', (0.391, 0.336, 0.287))
    marks = []
    icons = cmds.internalVar(userAppDir=True) + 'scripts/MayaTools/MAX_Collections/ViewFlatten/'
    for label, buttons in ROWS:
        cmds.frameLayout(l=label, bgc=header, mw=6, mh=6)
        cmds.formLayout()
        made = [cmds.iconTextButton('MAXVF_' + kind, l=text, i=icons + icon, bgc=again, h=34 if kind == 'line_h' else 50,
                                    st='iconAndText' + ('Horizontal' if kind == 'line_h' else 'Vertical'),
                                    c=_press(kind, text), ann=tip + ' (G repeats it)')
                for kind, text, icon, tip in buttons]
        if len(made) == 3:
            _squash_rows(*made)
        else:
            _row(made)
        cmds.setParent('..')
        marks += made
    cmds.frameLayout(l='Settings', bgc=header, mw=6, mh=6)
    cmds.columnLayout(adj=True, rs=3)
    ann = 'Use the front / side / top direction nearest to the view. Off: exactly as the camera looks'
    _setting('Snap to axis', ann)
    cmds.checkBox('MAXVF_snapBox', l='', v=bool(_ov(OV_SNAP)), h=22, ann=ann, cc=lambda v: cmds.optionVar(iv=(OV_SNAP, int(bool(v)))))
    cmds.setParent('..')
    _setting('Slide along')
    cmds.formLayout()
    _row([cmds.button('MAXVF_slide%d' % i, l=text, h=24, c=_set_slide(i), ann=tip) for i, (text, tip) in enumerate(SLIDES)])
    cmds.setParent('..')
    ann = 'Multi Point: points closer than this on the screen are one group (scene unit). 0 = found from the gaps'
    _setting('Group distance', ann)
    cmds.rowLayout(nc=2, cw2=(60, 60), cat=[(1, 'both', 0), (2, 'left', 4)])
    cmds.floatField('MAXVF_distField', v=_ov(OV_DIST), min=0, pre=3, w=60, ann=ann, cc=lambda v: cmds.optionVar(fv=(OV_DIST, float(v))))
    cmds.text(l='0 = auto', al='left')
    cmds.setParent('..')
    cmds.setParent('..')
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
            mel.eval('maxIconTextButton("%s", "-repeatCorner 1 -cornerIcon MAX_Collections/ViewFlatten/repeat-last.png");' % b)
    except Exception:
        pass
    cmds.showWindow(WINDOW)


if __name__ == "__main__":
    open_view_flatten()
