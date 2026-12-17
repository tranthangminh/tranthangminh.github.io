# MAX Hold Edges: support edges for a highpoly (subdivision) model, at a width you pick.
# Python 2 and 3 (Maya 2018-2027), maya.cmds + maya.api.OpenMaya only.
# MAX Collections button (Model > Tools): MAX_RunPythonModuleCMD imports this module and calls
# open_hold_edges(). Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# A table of 5 widths, each row: Get (the average length of the selected edges into the row), Width,
#   Hold 2: an edge on both sides of the selected edges, Width away (the edge itself stays),
#   Hold 4: and 2 support edges, 2 x Width away, so the mesh does not melt when smoothed,
#   Set Length: the selected ring edges (across a hold) to Width long; one side stays (Keep side).
# Adjust last: the width of the last Hold, live (its bevel nodes), one undo step per drag.
# A width bigger than half the shortest side edge is cut down to that; thin faces, non-quads: said.
# Files (all in MAX_Collections/HoldEdges):
#   max_hold_edges.py       this file: the window, buttons (one undo each, G repeats)
#   max_hold_edges_ops.py   Hold, Set Length, the selection, Smooth preview
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other part where Install put it.
    import sys as _sys
    import maya.mel as _mel
    _sys.path.insert(0, _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/HoldEdges")

import maya.cmds as cmds
import maya.mel as mel

import max_hold_edges_ops

# The button reloads only this file: reload the part too, so an edited part works without a restart
try:
    from importlib import reload as _reload     # Python 3
except ImportError:
    _reload = reload                            # Python 2
_reload(max_hold_edges_ops)

from max_hold_edges_ops import SAY, HoldError, average_length, hold, room, set_length, set_offset, smooth_preview, to_ui

WINDOW = 'MAXHoldEdgesWindow'
ROWS = 5
WIDTHS = (0.1, 0.2, 0.5, 1.0, 2.0)          # the rows before anything is typed (scene unit)
OV_W, OV_FLIP, OV_UVS = 'MAXHE_width%d', 'MAXHE_flip', 'MAXHE_keepUVs'      # optionVars
PRODUCTS = 'tranthangminh.github.io/products'
ORANGE, PLAIN = (0.859, 0.580, 0.337), (0.365, 0.365, 0.365)
HINT = '9a9a9a'     # the grey of notes
COLS = (0, 12, 30, 50, 70, 100)              # table columns, % of the width: Get, Width, Hold 2, Hold 4, Set Length
HEADS = (('Get', 'Put the average length of the selected edges into the row'),
         ('Width', 'Width of the hold (scene unit); Set Length uses it too'),
         ('Hold 2', 'An edge on both sides of the selected edges, Width away; the edge stays (G repeats it)'),
         ('Hold 4', 'Hold 2 plus 2 support edges 2 x Width away, so the mesh does not melt when smoothed (G repeats it)'),
         ('Set Length', 'The selected ring edges (across a hold) to Width long; Keep side says which end stays. '
                        'Pick an edge of the side to keep too, if the guess is wrong (G repeats it)'))
LAST = {'nodes': [], 'support': False, 'width': 0.0}       # the last Hold, for Adjust last


def _ov(name, default):
    return cmds.optionVar(q=name) if cmds.optionVar(exists=name) else default


def width(row):
    return float(_ov(OV_W % row, WIDTHS[row]))


def _token(name, fallback):
    """A MAX Collections theme colour, or the same colour without MAX Collections."""
    try:
        mel.eval('if (!`exists MAX_ThemeInitCMD`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Theme.mel";'
                 % cmds.internalVar(userAppDir=True))
        mel.eval('MAX_ThemeInitCMD();')
        v = mel.eval('global float $gMAX_%s[]; $tmp_maxhe = $gMAX_%s;' % (name, name))
        if v and len(v) == 3:
            return tuple(v)
    except Exception:
        pass
    return fallback


def _hex(c):
    return '%02x%02x%02x' % tuple(int(x * 255 + 0.5) for x in c)


def _say(text, warn=False):
    if warn:
        cmds.warning(SAY + text)
    else:
        print(SAY + text)
    if not cmds.about(batch=True):
        cmds.inViewMessage(assistMessage=text, position='topCenter', fade=True)


# ------------------------------------------------------------------ the buttons
def run(kind, value):
    """kind 'hold2' / 'hold4' / 'length' with this width (scene unit). One undo step."""
    cmds.undoInfo(openChunk=True, chunkName='Hold Edges')
    try:
        if kind == 'length':
            n, notes = set_length(value, flip=bool(_ov(OV_FLIP, 0)), keep_uvs=bool(_ov(OV_UVS, 1)))
            text = '%d edge%s set to %.4g' % (n, '' if n == 1 else 's', value)
        else:
            support = kind == 'hold4'
            nodes, used, notes = hold(value, support)
            LAST.update(nodes=nodes, support=support, width=used)
            _show_last()
            text = '%s, width %.4g' % ('Hold 4' if support else 'Hold 2', used)
        _say(text + ('. ' + '; '.join(notes) + '.' if notes else ''), warn=bool(notes))
        return True
    except HoldError as exc:
        cmds.warning(SAY + str(exc))
    finally:
        cmds.undoInfo(closeChunk=True)


def _press(kind, row, label):
    """Run it with the row's width and make it Maya's last command, so G does it again."""
    def go(*args):
        value = width(row)
        run(kind, value)
        code = ("import sys, maya.cmds as _mhe; _mhe = _mhe.internalVar(userAppDir=True) + "
                "'scripts/MayaTools/MAX_Collections/HoldEdges'; _mhe in sys.path or sys.path.insert(0, _mhe); "
                "import max_hold_edges as _mhe; _mhe.run('%s', %r)" % (kind, value))
        cmds.repeatLast(addCommand='python("%s")' % code, addCommandLabel='Hold Edges %s %.4g' % (label, value))
    return go


def _get(row):
    def go(*args):
        try:
            v = round(average_length(), 4)
        except HoldError as exc:
            cmds.warning(SAY + str(exc))
            return
        cmds.optionVar(fv=(OV_W % row, v))
        if cmds.floatField('MAXHE_w%d' % row, exists=True):
            cmds.floatField('MAXHE_w%d' % row, e=True, v=v)
    return go


def _typed(row):
    return lambda v: cmds.optionVar(fv=(OV_W % row, float(v)))


# ------------------------------------------------------------------ Adjust last
def _show_last():
    if not cmds.floatSliderGrp('MAXHE_last', exists=True):
        return
    w = LAST['width'] or width(1)
    cmds.floatSliderGrp('MAXHE_last', e=True, v=w, min=0.0, max=max(w * 2.0, 0.001), fieldMaxValue=1e6)


def _live(undo):
    def go(v):
        if not [n for n in LAST['nodes'] if cmds.objExists(n)]:
            if undo:
                cmds.warning(SAY + 'Hold first (with construction history on): Adjust last changes the last Hold.')
            return
        if undo:        # the drag ran without undo: back to where it began, then one undo step to here
            set_offset(LAST['nodes'], LAST['width'], LAST['support'], undo=False)
            cmds.undoInfo(openChunk=True, chunkName='Hold Edges width')
            try:
                set_offset(LAST['nodes'], v, LAST['support'])
            finally:
                cmds.undoInfo(closeChunk=True)
            LAST['width'] = v
        else:
            set_offset(LAST['nodes'], v, LAST['support'], undo=False)
    return go


# ------------------------------------------------------------------ the count line
def count_text():
    """'<b>2 pieces</b> - 24 edges - max width 0.175' (max width: half the shortest side edge)."""
    r = room()
    if r is None:
        return 'Select edges to hold, or ring edges for Set Length'
    pieces, edges, half = r
    orange = _hex(_token('cOrange', ORANGE))
    text = u'<span style="color:#%s; font-weight:bold">%d piece%s</span> \u00b7 %d edge%s' % (
        orange, pieces, '' if pieces == 1 else 's', edges, '' if edges == 1 else 's')
    if half is not None:
        text += u' \u00b7 max width %.4g' % to_ui(half)
    return text


def _show_count(*args):
    if cmds.text('MAXHE_count', exists=True):
        try:
            text = count_text()
        except Exception as exc:        # never break selecting for a count
            text = 'Count failed: %s' % exc
        cmds.text('MAXHE_count', e=True, l=text)


# ------------------------------------------------------------------ the window
def _paint_flip():
    for i in (0, 1):
        if cmds.button('MAXHE_flip%d' % i, exists=True):
            on = i == _ov(OV_FLIP, 0)
            cmds.button('MAXHE_flip%d' % i, e=True, bgc=_token('cOrange', ORANGE) if on else _token('bgControl', PLAIN))


def _set_flip(i):
    def go(*args):
        cmds.optionVar(iv=(OV_FLIP, i))
        _paint_flip()
    return go


def _smooth(on):
    def go(*args):
        try:
            n = smooth_preview(on)
            print(SAY + 'Smooth preview %s on %d mesh%s.' % ('on' if on else 'off', n, '' if n == 1 else 'es'))
        except HoldError as exc:
            cmds.warning(SAY + str(exc))
    return go


def _columns(form, controls):
    """Place one table row: each control in its column (COLS)."""
    for i, c in enumerate(controls):
        cmds.formLayout(form, e=True, attachForm=[(c, 'top', 0)],
                        attachPosition=[(c, 'left', 1 if i else 0, COLS[i]), (c, 'right', 1 if i < len(controls) - 1 else 0, COLS[i + 1])])


def _setting(label, ann=''):
    """A Settings row: the label left (as wide in every row), the controls after it."""
    cmds.rowLayout(nc=3, adj=3, h=24, cw=[(1, 96), (2, 70)], cat=[(1, 'left', 2), (2, 'both', 0), (3, 'both', 2)])
    cmds.text(l=label, al='left', ann=ann)


def open_hold_edges(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    if cmds.windowPref(WINDOW, exists=True):
        cmds.windowPref(WINDOW, remove=True)
    header = _token('headerModel', (0.391, 0.336, 0.287))
    again = _token('repeatLast', (0.314, 0.314, 0.314))
    cmds.window(WINDOW, title='Hold Edges', rtf=True, mnb=False, mxb=False, w=340)
    cmds.columnLayout(adj=True)
    # count line + what to select; in a formLayout, so a long line never widens the window
    form = cmds.formLayout(h=40)
    count = cmds.text('MAXHE_count', l='', al='center', h=20,
                      ann='The selected edges: pieces (joined by a point), edges, and the widest hold they have room for')
    hint = cmds.text(l='<span style="color:#%s">Hold: select edges &middot; Set Length: select ring edges</span>' % HINT,
                     al='center', h=18, ann=HEADS[4][1])
    cmds.formLayout(form, e=True, attachForm=[(count, 'top', 2), (count, 'left', 4), (count, 'right', 4),
                                              (hint, 'left', 4), (hint, 'right', 4)],
                    attachControl=[(hint, 'top', 0, count)])
    cmds.setParent('..')
    # the table: a header row, then 5 rows
    cmds.columnLayout(adj=True, rs=3, cat=('both', 6))
    form = cmds.formLayout()
    _columns(form, [cmds.text(l=t, bgc=header, h=22, al='center', ann=a) for t, a in HEADS])
    cmds.setParent('..')
    marks = []
    for row in range(ROWS):
        form = cmds.formLayout()
        get = cmds.button(l='Get', h=26, bgc=_token('bgControl', PLAIN), c=_get(row), ann=HEADS[0][1])
        field = cmds.floatField('MAXHE_w%d' % row, v=width(row), min=0, pre=3, h=26, ann=HEADS[1][1], cc=_typed(row))
        made = [cmds.iconTextButton('MAXHE_%s%d' % (kind, row), l=text, st='textOnly', h=26, bgc=again,
                                    c=_press(kind, row, text), ann=HEADS[k + 2][1])
                for k, (kind, text) in enumerate((('hold2', 'Hold 2'), ('hold4', 'Hold 4'), ('length', 'Set Length')))]
        _columns(form, [get, field] + made)
        cmds.setParent('..')
        marks += made
    cmds.text(l='<span style="color:#%s">Support = 2 x Width &middot; Set Length uses Width</span>' % HINT, al='left', h=18)
    cmds.setParent('..')
    # Adjust last
    cmds.frameLayout(l='Adjust last Hold', bgc=header, mw=6, mh=6)
    cmds.floatSliderGrp('MAXHE_last', l='Width', field=True, cw3=(40, 60, 100), adj=3, pre=3, min=0, max=1,
                        fieldMaxValue=1e6, v=width(1), dc=_live(False), cc=_live(True),
                        ann='Drag: the width of the last Hold changes live; one undo step per drag')
    cmds.setParent('..')
    # Settings
    cmds.frameLayout(l='Settings', bgc=header, mw=6, mh=6)
    cmds.columnLayout(adj=True, rs=3)
    ann = 'Set Length: which end of each ring edge stays. Auto: the side on the sharper corner. Flip: the other side'
    _setting('Keep side', ann)
    cmds.button('MAXHE_flip0', l='Auto', h=22, c=_set_flip(0), ann=ann)
    cmds.button('MAXHE_flip1', l='Flip', h=22, c=_set_flip(1), ann=ann)
    cmds.setParent('..')
    ann = 'Set Length moves points with their UVs'
    _setting('Preserve UVs', ann)
    cmds.checkBox('MAXHE_uvs', l='', v=bool(_ov(OV_UVS, 1)), h=22, ann=ann, cc=lambda v: cmds.optionVar(iv=(OV_UVS, int(bool(v)))))
    cmds.text(l='')
    cmds.setParent('..')
    ann = "Maya's 1 / 3 keys on the meshes of the selection"
    _setting('Smooth preview', ann)
    cmds.button(l='Off (1)', h=22, c=_smooth(False), ann=ann)
    cmds.button(l='On (3)', h=22, c=_smooth(True), ann=ann)
    cmds.setParent('..')
    cmds.text(l='<span style="color:#%s">Wrong side? Also pick one edge of the side to keep.</span>' % HINT, al='left', h=18)
    cmds.setParent('..')
    cmds.setParent('..')
    cmds.text(l='More products: <a href="https://%s" style="color:#%s">%s</a>' % (PRODUCTS, _hex(_token('cOrange', ORANGE)), PRODUCTS),
              hl=True, al='center', h=22, ann='Open the website')
    _paint_flip()
    _show_last()
    try:        # the repeat icon of MAX Collections (missing: no icon)
        mel.eval('if (!`exists maxIconTextButton`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Widgets.mel";'
                 % cmds.internalVar(userAppDir=True))
        for b in marks:
            mel.eval('maxIconTextButton("%s", "-repeatCorner 1 -cornerIcon MAX_Collections/HoldEdges/repeat-last.png");' % b)
    except Exception:
        pass
    _show_count()
    cmds.scriptJob(event=['SelectionChanged', _show_count], parent=WINDOW)
    cmds.showWindow(WINDOW)


if __name__ == "__main__":
    open_hold_edges()
