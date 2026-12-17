# MAX View Flatten - base: vector maths, the view, the selected points, reading a mesh (world, cm).
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _sys.path.insert(0, _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ViewFlatten")
    import max_view_flatten as _tool
    _tool.open_view_flatten()

import math

import maya.cmds as cmds
import maya.api.OpenMaya as om

SAY = 'View Flatten: '


class FlattenError(Exception):
    """Cannot be done: shown as a warning, nothing is changed."""


def add(a, b, k=1.0):
    """a + b * k"""
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    size = length(a)
    return (a[0] / size, a[1] / size, a[2] / size) if size else (0.0, 0.0, 0.0)


def camera():
    """Camera of the view used last, else of a visible view, else persp."""
    for p in [cmds.getPanel(withFocus=True)] + (cmds.getPanel(visiblePanels=True) or []):
        if p and cmds.getPanel(typeOf=p) == 'modelPanel':
            cam = cmds.modelPanel(p, q=True, camera=True)
            if cam and cmds.objExists(cam):
                return cam
    return 'persp'


def view(cam, snap=False):
    """(right, up, towards the camera) of the screen, world. Perspective is not used, only the direction
    the camera looks in. snap: the nearest front / side / top direction instead."""
    if cmds.objectType(cam, isAType='shape'):
        cam = cmds.listRelatives(cam, parent=True, fullPath=True)[0]
    sel = om.MSelectionList()
    sel.add(cam)
    m = sel.getDagPath(0).inclusiveMatrix()
    back = unit([m.getElement(2, c) for c in range(3)])
    up = [m.getElement(1, c) for c in range(3)]
    if snap:
        def nearest(v, skip):
            i = max((i for i in range(3) if i != skip), key=lambda i: abs(v[i]))
            return i, tuple((1.0 if v[i] > 0 else -1.0) if k == i else 0.0 for k in range(3))
        i, back = nearest(back, None)
        up = nearest(up, i)[1]
    right = unit(cross(up, back))
    return right, cross(back, right), back


class Mesh(object):
    """A selected mesh: every point, the selected ones (ids), and when asked its edges / triangles."""

    def __init__(self, shape, node, ids):
        sel = om.MSelectionList()
        sel.add(shape)
        self.fn = om.MFnMesh(sel.getDagPath(0))
        self.node, self.ids = node, ids
        self.pts = [(p.x, p.y, p.z) for p in self.fn.getPoints(om.MSpace.kWorld)]
        self._links = None

    def neighbours(self):
        """{selected vertex: the vertices it shares an edge with} (read once: each edge piece asks)"""
        if self._links is None:
            out = dict((v, []) for v in self.ids)
            for e in range(self.fn.numEdges):
                a, b = self.fn.getEdgeVertices(e)
                if a in out:
                    out[a].append(b)
                if b in out:
                    out[b].append(a)
            self._links = out
        return self._links

    def triangles(self):
        ids = list(self.fn.getTriangles()[1])
        return list(zip(ids[0::3], ids[1::3], ids[2::3]))

    def tri_normal(self, tri):
        a, b, c = [self.pts[v] for v in tri]
        return cross(sub(b, a), sub(c, a))

    def normals(self, tris):
        """{selected vertex: its normal}"""
        out = dict((v, (0.0, 0.0, 0.0)) for v in self.ids)
        for tri in tris:
            if tri[0] in out or tri[1] in out or tri[2] in out:
                n = self.tri_normal(tri)
                for v in tri:
                    if v in out:
                        out[v] = add(out[v], n)
        return dict((v, unit(n)) for v, n in out.items())


def selected():
    """Meshes of the selected vertices / edges / faces."""
    comps = [s for s in cmds.ls(sl=True, long=True) or [] if '.' in s]
    vtx = cmds.ls(cmds.polyListComponentConversion(comps, toVertex=True) or [], long=True, flatten=True) if comps else []
    by_node = {}
    for v in vtx or []:
        node, i = v.rsplit('.vtx[', 1)
        by_node.setdefault(node, set()).add(int(i[:-1]))
    out = []
    for node in sorted(by_node):
        shape = node
        if not cmds.objectType(node, isAType='shape'):
            shape = cmds.listRelatives(node, shapes=True, type='mesh', noIntermediate=True, fullPath=True)[0]
        out.append(Mesh(shape, node, sorted(by_node[node])))
    return out


KINDS = {om.MFn.kMeshVertComponent: 'points', om.MFn.kMeshEdgeComponent: 'edges',
         om.MFn.kMeshPolygonComponent: 'faces'}


def picked():
    """What is picked, read fast (the window's count line runs on every selection change):
    ({'points' / 'edges' / 'faces' / 'other': count}, {mesh shape: [edge ids]}, {mesh shape: [face ids]})."""
    counts, edges, faces = {}, {}, {}
    # item by item: Maya's active list holds edges + points of one mesh as ONE item (only the edges read)
    for item in cmds.ls(sl=True, long=True) or []:
        if '.' not in item:
            continue
        try:
            sel = om.MSelectionList()
            sel.add(item)
            dag, comp = sel.getComponent(0)
        except RuntimeError:
            continue
        if comp.isNull():
            continue
        kind = KINDS.get(comp.apiType(), 'other')
        ids = om.MFnSingleIndexedComponent(comp).getElements() if kind != 'other' else []
        counts[kind] = counts.get(kind, 0) + (len(ids) or 1)
        if kind in ('edges', 'faces'):
            if dag.apiType() != om.MFn.kMesh:
                dag.extendToShape()
            (edges if kind == 'edges' else faces).setdefault(dag.fullPathName(), []).extend(ids)
    return counts, edges, faces


def shape_of(path):
    """MFnMesh of a mesh shape path."""
    sel = om.MSelectionList()
    sel.add(path)
    return om.MFnMesh(sel.getDagPath(0))


def place(node, v, p):
    """Move a vertex to a world position (cm; xform reads the working unit)."""
    cmds.xform('%s.vtx[%d]' % (node, v), worldSpace=True, translation=[om.MDistance.internalToUI(x) for x in p])
