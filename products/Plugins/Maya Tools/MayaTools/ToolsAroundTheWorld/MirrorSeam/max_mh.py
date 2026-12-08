# Mirror Helper, seam tools: what the buttons of MirrorHelper.mel call (MHpy).
#   mirror_selection  Selection X / Y / Z with Combine + Merge seam
#   merge_mirror      Merge X / Y / Z: mirrors inside the same object, then joins the seam
#   check_seam        Check seam
#   delete_half       Delete Left / Delete Right, as seen in the view
# Each one first checks the mirror plane; something wrong opens the Seam check window and nothing
# is changed until Continue. Each one is one undo step, taken back whole when it fails.
# Files: max_mh_base (mesh, plane, undo), max_mh_check, max_mh_fix, max_mh_merge, max_mh_camera,
# max_mh_delete, max_mh_report (the window).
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

import max_mh_base
import max_mh_check
import max_mh_fix
import max_mh_merge
import max_mh_camera
import max_mh_delete
import max_mh_report

# MHpy reloads only this file: reload the parts too, so an edited part works without a restart
try:
    from importlib import reload as _reload     # Python 3
except ImportError:
    _reload = reload                            # Python 2
for _part in (max_mh_base, max_mh_check, max_mh_fix, max_mh_merge, max_mh_camera, max_mh_delete, max_mh_report):
    _reload(_part)

from max_mh_base import Mesh, Plane, SAY, SeamError, editable, meshes_under, one_undo, selected, short, slack, ui
from max_mh_check import check_half, check_whole, is_whole
from max_mh_fix import fix
from max_mh_merge import merge_pairs
from max_mh_camera import camera, plane_for
from max_mh_delete import delete_side


def _back(call):
    """The same call later, from the Seam check window, on what is selected now (its Select buttons
    and fixing by hand change the selection)."""
    sel = cmds.ls(sl=True, long=True) or []

    def run():
        cmds.selectMode(object=True)
        cmds.select([s for s in sel if cmds.objExists(s)], replace=True)
        call()
    return run


def _start(reports, again, work, auto):
    """Do work() as one undo step, after the window when something is wrong. auto (the window's
    buttons): True = fix and go on, None = go on as it is. again(auto): the same command again."""
    bad = [r for r in reports if r.issues]
    if bad and auto is False and not cmds.about(batch=True):
        max_mh_report.show(bad, _back(lambda: again(False)), _back(lambda: again(None)), _back(lambda: again(True)))
        return None

    def run():
        if auto is not None:
            for r in bad:
                fix(r)
        return work()
    return one_undo(run)


def mirror_selection(axis, local, rng, auto=False):
    objs = selected()
    if not objs:
        cmds.warning(SAY + 'nothing is selected.')
        return None
    planes = dict((o, Plane(axis, o if local else None)) for o in objs)
    reports = [check_half(m, planes[o], rng) for o in objs for m in meshes_under([o])]
    reports = [r for r in reports if r.seam]       # nothing open at the plane (an eye, a button): only mirrored

    def work():
        out, pairs = [], 0
        for o in objs:
            loose = max([slack(m) for m in meshes_under([o])] or [0.0])
            new = mel.eval('MHmirrorCombineOne("%s", %d)' % (o, axis)) or []
            for m in meshes_under(new):
                pairs += merge_pairs(m, planes[o], loose)
            out += new
        cmds.select(out, replace=True)
        print(SAY + ('%d seam points merged with their mirrored copy.' % pairs if pairs else
                     'mirrored and combined, no open edge on the plane to merge.'))
        return pairs
    return _start(reports, lambda a: mirror_selection(axis, local, rng, a), work, auto)


def merge_mirror(axis, local, rng, flip_uv=0, auto=False):
    objs = selected()
    meshes = editable(meshes_under(objs))
    if not meshes:
        cmds.warning(SAY + 'select one or more meshes.')
        return None
    reports = [check_half(m, Plane(axis, m if local else None), rng) for m in meshes]
    away = [r for r in reports if not r.seam]
    if away:
        cmds.warning(SAY + 'no open edge on the mirror plane, nothing was changed: ' + ', '.join(
            short(r.node) + (' (closed mesh)' if r.nearest is None else
                             ' (the nearest open point is %.4g cm away)' % r.nearest) for r in away))
        return None

    def work():
        pairs = 0
        for m in meshes:
            plane = Plane(axis, m if local else None)
            old = Mesh(m)
            pivot = [ui(x) for x in plane.pivot] if local else [0, 0, 0]
            cmds.polyMirrorFace(m, direction=axis * 2, worldSpace=not local, pivot=pivot, mergeMode=0, ch=True)
            if len(Mesh(m).pts) != 2 * len(old.pts):
                raise SeamError('%s could not be mirrored.' % short(m))
            done = merge_pairs(m, plane, slack(m))
            if not done:
                raise SeamError('%s: no open edge on the mirror plane.' % short(m))
            pairs += done
            if flip_uv:
                new = '%s.f[%d:%d]' % (m, len(old.faces), 2 * len(old.faces) - 1)
                cmds.polyForceUV(new, flipHorizontal=True, local=True)
                cmds.polyMergeUV(cmds.polyListComponentConversion(new, toVertex=True), ch=True,
                                 distance=cmds.optionVar(q='polyMergeUVDistance') or 0.01)
            if not local:
                cmds.xform(m, centerPivots=True)
        cmds.select(objs, replace=True)
        print(SAY + '%d seam points merged with their mirrored copy.' % pairs)
        return pairs
    return _start(reports, lambda a: merge_mirror(axis, local, rng, flip_uv, a), work, auto)


def check_seam(local, rng, auto=False):
    """Only looks (Fix in the window fixes). The axis comes from the view; a whole mesh is checked
    for Delete half, a half for a merge."""
    meshes = editable(meshes_under(selected()))
    if not meshes:
        cmds.warning(SAY + 'select one or more meshes.')
        return None
    cam = camera()
    reports = []
    for m in meshes:
        plane = plane_for(cam, m if local else None)[0]
        reports.append((check_whole if is_whole(m, plane) else check_half)(m, plane, rng))
    if auto:
        one_undo(lambda: [fix(r) for r in reports])
        return check_seam(local, rng)
    bad = [r for r in reports if r.issues]
    if bad and not cmds.about(batch=True):
        max_mh_report.show(bad, _back(lambda: check_seam(local, rng)), None, _back(lambda: check_seam(local, rng, True)))
    elif not bad:
        text = '; '.join('%s: %s (%s)' % (short(r.node), 'OK' if r.whole or r.seam else 'no open edge on the plane',
                                          r.plane.label()) for r in reports)
        print(SAY + text)
        if not cmds.about(batch=True):
            cmds.inViewMessage(assistMessage=text, position='topCenter', fade=True)
    return reports


def delete_half(side, local, rng, auto=False, cam=None):
    """side: 'left' / 'right' of the screen."""
    objs = selected()
    meshes = editable(meshes_under(objs))
    if not meshes:
        cmds.warning(SAY + 'select one or more meshes.')
        return None
    ask = cam is None
    cam = cam or camera()
    views = [(m,) + plane_for(cam, m if local else None) for m in meshes]
    slanted = [v for v in views if not v[3]]
    if ask and slanted and not cmds.about(batch=True):
        if cmds.confirmDialog(title='Delete half', button=['Delete', 'Cancel'], defaultButton='Cancel',
                              cancelButton='Cancel', dismissString='Cancel',
                              message='The view is at an angle.\nDelete the %s half, %s?'
                                      % (side, slanted[0][1].label())) != 'Delete':
            return None
    reports = [check_whole(m, plane, rng) for m, plane, _, _ in views]

    def work():
        n = 0
        for m, plane, right, _ in views:
            n += delete_side(m, plane, right if side == 'right' else -right)
        cmds.select(objs, replace=True)
        print(SAY + '%s half deleted (%s), %d faces.' % (side, views[0][1].label(), n))
        return n
    return _start(reports, lambda a: delete_half(side, local, rng, a, cam), work, auto)
