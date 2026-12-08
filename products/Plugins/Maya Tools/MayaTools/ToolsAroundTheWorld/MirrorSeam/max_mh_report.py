# Mirror Helper, seam tools - report: the window that lists what is wrong before anything is changed.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/ToolsAroundTheWorld/"
    _sys.path.insert(0, _dir + "MirrorSeam")
    _mel.eval('source "' + _dir + 'MirrorHelper.mel"')

import maya.cmds as cmds
import maya.mel as mel
import maya.utils

from max_mh_base import short

WINDOW = 'MAXMH_report'
ROWS = 12           # more rows than this: the list scrolls


def _token(name, fallback):
    """A MayaTools colour (MirrorHelper.mel loads them)."""
    try:
        v = mel.eval('global float $gMAX_%s[]; $tmp_maxmh = $gMAX_%s;' % (name, name))
        if v and len(v) == 3:
            return tuple(v)
    except Exception:
        pass
    return fallback


def close():
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)


def _button(call):
    """Close the window, then call (after the click itself is done: it deletes its own button)."""
    def after():
        close()
        if call:
            call()

    def run(*args):
        maya.utils.executeDeferred(after)
    return run


def _select(comps):
    """Select the components and zoom there."""
    def run(*args):
        now = [c for c in comps if cmds.objExists(c)]
        if not now:
            cmds.warning('Mirror Helper: these are gone, press Recheck.')
            return
        kind = 'facet' if '.f[' in now[0] else ('edge' if '.e[' in now[0] else 'vertex')
        cmds.selectMode(component=True)
        cmds.selectType(allComponents=False)
        cmds.selectType(**{kind: True})
        cmds.hilite(sorted(set(c.split('.')[0] for c in now)))
        cmds.select(now, replace=True)
        try:
            cmds.viewFit(fitFactor=0.4)
        except RuntimeError:
            pass
    return run


def show(reports, recheck, go, go_fix):
    """recheck / go / go_fix: functions without arguments. go_fix = fix, then go on; go = go on without
    fixing, offered when there is nothing to fix (None: only a check, nothing to go on with)."""
    close()
    plain = _token('bgControl', (0.365, 0.365, 0.365))
    cmds.window(WINDOW, title='Seam check', rtf=True, mnb=False, mxb=False, w=380)
    top = cmds.columnLayout(adj=True, rs=6, co=('both', 6))
    cmds.separator(style='none', h=2)
    if sum(1 + len(r.issues) for r in reports) > ROWS:
        cmds.scrollLayout(cr=True, h=ROWS * 24)
    cmds.columnLayout(adj=True, rs=2)
    for r in reports:
        cmds.text(l='%s  (%s)' % (short(r.node), r.plane.label()), al='left', fn='boldLabelFont', h=20)
        for text, comps, fixable in r.issues:
            cmds.rowLayout(nc=2, adj=1, cw2=(290, 64))
            cmds.text(l=('   ' if fixable else ' ! ') + text, al='left', w=290, ann=text)
            cmds.button(l='Select', w=60, h=20, bgc=plain, c=_select(comps), ann='Select them and zoom there')
            cmds.setParent('..')
    cmds.setParent(top)
    if any(not fixable for r in reports for _, _, fixable in r.issues):
        cmds.text(l='! = Fix does not touch it, look at it yourself', al='left', fn='smallPlainLabelFont')
    buttons = []
    if any(r.fixable() for r in reports):
        buttons.append(('Fix & continue' if go else 'Fix', go_fix,
                        'Points off the plane straight onto it, missing points and edges cut in'))
    elif go:
        buttons.append(('Continue', go, 'Go on with the mesh as it is'))
    buttons += [('Recheck', recheck, 'Look again, after fixing by hand'), ('Cancel' if go else 'Close', None, 'Change nothing')]
    form = cmds.formLayout()
    n = len(buttons)
    for i, (label, call, ann) in enumerate(buttons):
        b = cmds.button(l=label, h=26, c=_button(call), ann=ann,
                        bgc=_token('cOrange', (0.859, 0.58, 0.337)) if n == 3 and i == 0 else plain)
        cmds.formLayout(form, e=True, attachForm=[(b, 'top', 0)],
                        attachPosition=[(b, 'left', 1 if i else 0, i * 100 // n), (b, 'right', 0, (i + 1) * 100 // n)])
    cmds.setParent(top)
    cmds.separator(style='none', h=2)
    cmds.showWindow(WINDOW)
