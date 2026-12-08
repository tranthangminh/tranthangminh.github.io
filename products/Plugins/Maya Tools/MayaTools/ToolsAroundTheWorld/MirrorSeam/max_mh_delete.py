# Mirror Helper, seam tools - delete: the faces on one side of the plane.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/ToolsAroundTheWorld/"
    _sys.path.insert(0, _dir + "MirrorSeam")
    _mel.eval('source "' + _dir + 'MirrorHelper.mel"')

import maya.cmds as cmds

from max_mh_base import Mesh, SeamError, short


def delete_side(node, plane, side):
    """side: 1 / -1 of the plane. A face lying on the plane goes too when it only closes the deleted
    half. Returns the number of faces deleted."""
    mesh = Mesh(node)
    d = [plane.dist(p) * side for p in mesh.pts]
    state = []              # 1 goes, -1 stays, 0 lies on the plane
    for vs in mesh.faces:
        lo, hi = min(d[v] for v in vs), max(d[v] for v in vs)
        state.append(0 if hi <= mesh.eps and lo >= -mesh.eps else (1 if hi > -lo else -1))
    gone = set(f for f, s in enumerate(state) if s == 1)
    for f, s in enumerate(state):
        if s == 0:
            vs = mesh.faces[f]
            near = [state[g] for i, v in enumerate(vs)
                    for g in mesh.edge_faces[mesh.edge_id[frozenset((v, vs[i - 1]))]] if g != f]
            if 1 in near and -1 not in near:
                gone.add(f)
    if len(gone) == len(mesh.faces):
        raise SeamError('%s is completely on that side, delete it by hand.' % short(node))
    if gone:
        cmds.delete(['%s.f[%d]' % (node, f) for f in sorted(gone)])
    return len(gone)
