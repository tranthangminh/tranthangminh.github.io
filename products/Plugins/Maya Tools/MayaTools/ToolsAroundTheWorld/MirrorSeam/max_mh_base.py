# Mirror Helper, seam tools - base: reading a mesh (world space, cm), the mirror plane, undo in one
# step, which meshes can be edited. Python 2 and 3, maya.cmds + maya.api.OpenMaya.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import maya.mel as _mel
    _mel.eval('source "' + _mel.eval("internalVar -uad") + 'scripts/MayaTools/ToolsAroundTheWorld/MirrorHelper.mel"')

import math

import maya.cmds as cmds
import maya.api.OpenMaya as om

EPS = 1e-4          # cm: this close to the plane is on it; more for a big mesh (Mesh.eps)
SAY = 'Mirror Helper: '


class SeamError(Exception):
    """Something is not as expected: the whole action is taken back."""


def ui(cm):
    """cm -> working unit (cmds reads and writes lengths in the working unit)."""
    return om.MDistance.internalToUI(cm)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def length(a):
    return math.sqrt(dot(a, a))


def short(node):
    return node.split('|')[-1]


def dag(node):
    sel = om.MSelectionList()
    sel.add(node)
    return sel.getDagPath(0)


class Mesh(object):
    """A mesh as plain lists. Read again after every edit."""

    def __init__(self, node):
        self.node = node
        path = dag(node)
        path.extendToShape()
        fn = om.MFnMesh(path)
        self.pts = [(p.x, p.y, p.z) for p in fn.getPoints(om.MSpace.kWorld)]
        self.far = max([abs(x) for p in self.pts for x in p] or [0.0])
        self.eps = max(EPS, 1e-6 * self.far)        # float precision of the positions
        counts, ids = fn.getVertices()
        ids = list(ids)
        self.faces = []
        at = 0
        for n in counts:
            self.faces.append(ids[at:at + n])
            at += n
        self.edges = [tuple(fn.getEdgeVertices(e)) for e in range(fn.numEdges)]
        self.edge_id = dict((frozenset(ab), e) for e, ab in enumerate(self.edges))
        self.edge_faces = [[] for _ in self.edges]
        for f, vs in enumerate(self.faces):
            for i, v in enumerate(vs):
                e = self.edge_id.get(frozenset((v, vs[i - 1])))
                if e is not None:
                    self.edge_faces[e].append(f)

    def border(self):
        """Edge ids with one face (open edges)."""
        return [e for e, fs in enumerate(self.edge_faces) if len(fs) == 1]

    def size(self):
        return max(max(p[k] for p in self.pts) - min(p[k] for p in self.pts) for k in range(3))

    def vtx(self, ids):
        return ['%s.vtx[%d]' % (self.node, i) for i in sorted(ids)]


class Plane(object):
    """The mirror plane. World: through the origin, across a world axis. Local: across an axis of
    `node` through its scale pivot (the point Selection X / Y / Z mirrors about)."""

    def __init__(self, axis, node=None):
        self.axis, self.node = axis, node
        if node is None:
            self.n, self.k = tuple(1.0 if i == axis else 0.0 for i in range(3)), 0.0
            return
        path = dag(node)
        self.m, self.inv = path.inclusiveMatrix(), path.inclusiveMatrixInverse()
        pivot = om.MFnTransform(path).scalePivot(om.MSpace.kTransform)
        self.pivot = (pivot.x, pivot.y, pivot.z)
        g = tuple(self.inv.getElement(r, axis) for r in range(3))
        size = length(g)
        if size < 1e-12:
            raise SeamError('%s is scaled to 0.' % short(node))
        self.n = tuple(x / size for x in g)
        self.k = (self.pivot[axis] - self.inv.getElement(3, axis)) / size

    def label(self):
        return 'plane %s = 0' % 'XYZ'[self.axis] if self.node is None else 'local %s, at the pivot' % 'XYZ'[self.axis]

    def dist(self, p):
        return dot(self.n, p) - self.k

    def drop(self, p):
        """p moved straight onto the plane."""
        d = self.dist(p)
        return tuple(x - d * n for x, n in zip(p, self.n))

    def mirror(self, p):
        if self.node is None:
            return tuple(-x if i == self.axis else x for i, x in enumerate(p))
        q = om.MPoint(*p) * self.inv
        q = [q.x, q.y, q.z]
        q[self.axis] = 2.0 * self.pivot[self.axis] - q[self.axis]
        q = om.MPoint(*q) * self.m
        return (q.x, q.y, q.z)


def slack(node):
    """Moves smaller than this (world, cm) can be forgotten by the next poly node: Maya drops those
    under about 1e-5 in object space, and the scale makes them bigger."""
    m = dag(node).inclusiveMatrix()
    return 2e-5 * max(length([m.getElement(r, c) for c in range(3)]) for r in range(3))


def place(node, v, p):
    """Move a vertex to a world position (cm)."""
    cmds.xform('%s.vtx[%d]' % (node, v), worldSpace=True, translation=[ui(x) for x in p])


def meshes_under(nodes):
    """Transforms (long names) with a mesh shape: the nodes and everything under them."""
    out = []
    for n in nodes:
        for s in cmds.ls(n, dag=True, type='mesh', noIntermediate=True, long=True) or []:
            t = cmds.listRelatives(s, parent=True, fullPath=True)[0]
            if t not in out:
                out.append(t)
    return out


def selected():
    """Selected objects (the object, for selected components), long names."""
    out = []
    for x in cmds.ls(sl=True, objectsOnly=True, long=True) or []:
        if cmds.objectType(x, isAType='shape'):
            x = cmds.listRelatives(x, parent=True, fullPath=True)[0]
        if x not in out:
            out.append(x)
    return out


def editable(meshes):
    """The meshes that can be cut / merged. Instances and deformed ones (skin, blend shape...) are
    left out, with a warning."""
    good, bad = [], []
    for m in meshes:
        shape = cmds.listRelatives(m, shapes=True, type='mesh', noIntermediate=True, fullPath=True)[0]
        parents = cmds.listRelatives(shape, allParents=True, fullPath=True) or []
        deform = [d for d in cmds.listHistory(shape, pruneDagObjects=True) or []
                  if cmds.objectType(d, isAType='geometryFilter') and cmds.nodeType(d) != 'tweak']
        (bad if len(parents) > 1 or deform else good).append(m)
    if bad:
        cmds.warning(SAY + 'skipped (an instance, or it has a skin / deformer): ' + ', '.join(short(m) for m in bad))
    return good


def one_undo(work):
    """Run work() as one undo step. An error takes everything back and is shown as a warning.
    Returns work()'s result, None after an error."""
    cmds.undoInfo(openChunk=True, chunkName='Mirror Helper')
    why, out = None, None
    try:
        cmds.select(cmds.ls(sl=True, long=True) or [], replace=True)    # never an empty undo step
        out = work()
    except (SeamError, RuntimeError, ValueError, TypeError) as exc:
        why = str(exc).strip()
    finally:
        cmds.undoInfo(closeChunk=True)
    if why is None:
        return out
    if cmds.undoInfo(q=True, state=True):
        cmds.undo()
        cmds.warning(SAY + why + ' Nothing was changed.')
    else:
        cmds.warning(SAY + why + ' Undo is off in Maya: the mesh may be half done.')
    return None
