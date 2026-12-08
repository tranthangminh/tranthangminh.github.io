# Mirror Helper, seam tools - camera: which axis is left / right in the view being used.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/ToolsAroundTheWorld/"
    _sys.path.insert(0, _dir + "MirrorSeam")
    _mel.eval('source "' + _dir + 'MirrorHelper.mel"')

import maya.cmds as cmds

from max_mh_base import Plane, dag, dot, length

CLEAR = 0.82        # the axis is within about 35 degrees of the screen's left / right


def camera():
    """Camera of the view used last, else of a visible view, else persp."""
    for p in [cmds.getPanel(withFocus=True)] + (cmds.getPanel(visiblePanels=True) or []):
        if p and cmds.getPanel(typeOf=p) == 'modelPanel':
            cam = cmds.modelPanel(p, q=True, camera=True)
            if cam and cmds.objExists(cam):
                return cam
    return 'persp'


def right(cam):
    """Direction (world) of the right side of the screen."""
    if cmds.objectType(cam, isAType='shape'):
        cam = cmds.listRelatives(cam, parent=True, fullPath=True)[0]
    m = dag(cam).inclusiveMatrix()
    v = tuple(m.getElement(0, c) for c in range(3))
    size = length(v)
    return tuple(x / size for x in v)


def plane_for(cam, node=None):
    """(plane, sign of its right side, clear): the plane whose axis is nearest to left / right."""
    r = right(cam)
    best = max((Plane(a, node) for a in range(3)), key=lambda p: abs(dot(p.n, r)))
    s = dot(best.n, r)
    return best, 1 if s > 0 else -1, abs(s) >= CLEAR
