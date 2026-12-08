# Mirror Helper, seam tools - fix: slipped points straight onto the plane, then the faces that still
# go through the plane are cut there.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/ToolsAroundTheWorld/"
    _sys.path.insert(0, _dir + "MirrorSeam")
    _mel.eval('source "' + _dir + 'MirrorHelper.mel"')

import maya.cmds as cmds
import maya.api.OpenMaya as om

from max_mh_base import Mesh, SeamError, dag, place, short, ui
from max_mh_check import crossing


def _split(node, plane, f, eps):
    """Cut one face from a point it already has on the plane (polyCut would put a second point there)."""
    path = dag(node)
    path.extendToShape()
    fn = om.MFnMesh(path)
    vs = list(fn.getPolygonVertices(f))
    d = []
    for v in vs:
        p = fn.getPoint(v, om.MSpace.kWorld)
        d.append(plane.dist((p.x, p.y, p.z)))
    if min(d) >= -eps or max(d) <= eps:
        return
    face = om.MItMeshPolygon(path)
    face.setIndex(f)
    ends = []                   # (edge, percent from its first vertex)
    for i, e in enumerate(face.getEdges()):
        j = (i + 1) % len(vs)   # edge i: vertex i -> i + 1
        first = fn.getEdgeVertices(e)[0] == vs[i]
        if abs(d[i]) <= eps:
            ends.append((e, 0 if first else 100))
        elif abs(d[j]) > eps and d[i] * d[j] < 0:
            t = 100.0 * d[i] / (d[i] - d[j])
            ends.append((e, t if first else 100.0 - t))
    if len(ends) != 2:
        raise SeamError('%s.f[%d] goes through the plane more than once, cut it by hand.' % (short(node), f))
    cmds.polySplit(node, insertpoint=ends, smoothingangle=180, ch=True)


def fix(report):
    node, plane = report.node, report.plane
    mesh = Mesh(node)
    for v in report.snap:
        place(node, v, plane.drop(mesh.pts[v]))
    if not report.cut:
        return
    mesh = Mesh(node)
    d = [plane.dist(p) for p in mesh.pts]
    edges, faces = crossing(mesh, d)
    if not faces:
        return
    free = [f for f in faces if all(abs(d[v]) > mesh.eps for v in mesh.faces[f])]
    if free:
        turn = om.MQuaternion(om.MVector(0, 0, 1), om.MVector(*plane.n)).asEulerRotation()  # polyCut: across its Z
        cmds.polyCut(['%s.f[%d]' % (node, f) for f in free], cutPlaneCenter=[ui(x * plane.k) for x in plane.n],
                     cutPlaneRotate=[om.MAngle.internalToUI(a) for a in (turn.x, turn.y, turn.z)], ch=True)
    # faces with a point on the plane, one by one
    for f in (crossing(*_read(node, plane))[1] if len(free) < len(faces) else []):
        _split(node, plane, f, mesh.eps)
    n = len(mesh.pts)
    mesh, d = _read(node, plane)
    for v in range(n, len(d)):
        if abs(d[v]) > 1e-7:
            place(node, v, plane.drop(mesh.pts[v]))
    mesh, d = _read(node, plane)
    if len(d) != n + len(edges) or crossing(mesh, d)[1]:
        raise SeamError('%s could not be cut cleanly on the plane.' % short(node))


def _read(node, plane):
    mesh = Mesh(node)
    return mesh, [plane.dist(p) for p in mesh.pts]
