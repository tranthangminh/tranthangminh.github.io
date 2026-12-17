# MAX Hold Edges - the work: Hold (support edges by a bevel with chamfer off) and Set Length (ring edges
# to one length, one side kept). Python 2 and 3 (Maya 2018-2027), maya.cmds + maya.api.OpenMaya only.
# Lengths: world, read in cm (Maya's internal unit) and shown / typed in the scene unit.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _sys.path.insert(0, _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/HoldEdges")
    import max_hold_edges as _tool
    _tool.open_hold_edges()

import math

import maya.cmds as cmds
import maya.api.OpenMaya as om

SAY = 'Hold Edges: '
CLOSE = 3.0         # a side edge shorter than this many widths: the face left beside the hold is thin
SAME_DEG = 2.0      # Set Length, auto side: corners this close in angle cannot tell the sides apart


class HoldError(Exception):
    """Cannot be done: shown as a warning, nothing is changed."""


def to_ui(cm):
    return om.MDistance.internalToUI(cm)


def to_cm(ui):
    return om.MDistance.uiToInternal(ui)


# ------------------------------------------------------------------ the selection
def picked_edges():
    """{mesh shape path: [edge ids]} of the selected edges, and whether anything else is picked.
    Item by item: Maya keeps edges + points of one mesh as ONE item of its active list."""
    edges, other = {}, False
    for item in cmds.ls(sl=True, long=True) or []:
        if '.' not in item:
            other = True
            continue
        try:
            sel = om.MSelectionList()
            sel.add(item)
            dag, comp = sel.getComponent(0)
        except RuntimeError:
            other = True
            continue
        if comp.isNull() or comp.apiType() != om.MFn.kMeshEdgeComponent:
            other = True
            continue
        if dag.apiType() != om.MFn.kMesh:
            dag.extendToShape()
        edges.setdefault(dag.fullPathName(), []).extend(om.MFnSingleIndexedComponent(comp).getElements())
    return dict((k, sorted(set(v))) for k, v in edges.items()), other


class Mesh(object):
    """A mesh with selected edges: world points, edge ends, edges around each vertex (read once)."""

    def __init__(self, path, ids):
        sel = om.MSelectionList()
        sel.add(path)
        self.dag = sel.getDagPath(0)
        self.fn = om.MFnMesh(self.dag)
        self.path, self.ids = path, ids
        self.pts = self.fn.getPoints(om.MSpace.kWorld)
        self._around = {}

    def ends(self, e):
        return self.fn.getEdgeVertices(e)

    def length(self, e):
        a, b = self.ends(e)
        return (self.pts[a] - self.pts[b]).length()

    def around(self, v):
        """Edges that touch vertex v."""
        if v not in self._around:
            it = om.MItMeshVertex(self.dag)
            it.setIndex(v)
            self._around[v] = list(it.getConnectedEdges())
        return self._around[v]

    def angle(self, e):
        """Degrees between the faces of edge e (90 on a border: an open edge is kept like a corner)."""
        it = om.MItMeshEdge(self.dag)
        it.setIndex(e)
        faces = list(it.getConnectedFaces())
        if len(faces) < 2:
            return 90.0
        a, b = [self.fn.getPolygonNormal(f, om.MSpace.kWorld) for f in faces[:2]]
        return math.degrees(a.angle(b))


def meshes(need='edges'):
    """[Mesh] of the selected edges; anything else picked: an error."""
    edges, other = picked_edges()
    if not edges or other:
        raise HoldError('select edges only (%s).' % need)
    return [Mesh(p, ids) for p, ids in sorted(edges.items())]


def pieces(mesh):
    """Selected edges joined by a point: [[edge ids]] per piece."""
    top = dict((e, e) for e in mesh.ids)

    def find(i):
        while top[i] != i:
            top[i] = top[top[i]]
            i = top[i]
        return i
    by_vertex = {}
    for e in mesh.ids:
        for v in mesh.ends(e):
            if v in by_vertex:
                top[find(e)] = find(by_vertex[v])
            else:
                by_vertex[v] = e
    out = {}
    for e in mesh.ids:
        out.setdefault(find(e), []).append(e)
    return list(out.values())


def side_edges(mesh):
    """Lengths (cm) of the edges that leave the selected ones: the room a hold has on each side."""
    chosen = set(mesh.ids)
    out = {}
    for e in mesh.ids:
        for v in mesh.ends(e):
            for s in mesh.around(v):
                if s not in chosen and s not in out:
                    out[s] = mesh.length(s)
    return list(out.values())


def room():
    """(pieces, edges, half the shortest side edge in cm or None) of the selection, for the count line."""
    edges, other = picked_edges()
    if not edges or other:
        return None
    count, total, sides = 0, 0, []
    for path, ids in edges.items():
        m = Mesh(path, ids)
        count += len(pieces(m))
        total += len(ids)
        sides += side_edges(m)
    return count, total, (min(sides) / 2.0 if sides else None)


def _odd_faces(path):
    """Faces that are not quads."""
    sel = om.MSelectionList()
    sel.add(path)
    fn = om.MFnMesh(sel.getDagPath(0))
    counts = fn.getVertices()[0]
    return sum(1 for n in counts if n != 4)


# ------------------------------------------------------------------ Hold
def hold(width_ui, support=False):
    """Support edges on both sides of the selected edges, width_ui (scene unit) away; support: 2 more,
    2 widths away. A bevel with chamfer off: the edge itself stays where it is. A width bigger than half
    the shortest side edge is cut down to that. Returns (bevel nodes, width used in the scene unit, notes)."""
    if width_ui <= 0:
        raise HoldError('the width must be more than 0.')
    found = meshes('the edges to hold')
    reach = 2.0 if support else 1.0
    want = to_cm(width_ui) * reach
    sides = [s for m in found for s in side_edges(m)]
    limit = min(sides) / 2.0 if sides else want
    notes = []
    offset = want
    if want > limit + 1e-9:
        offset = limit
        short = sum(1 for s in sides if s / 2.0 < want)
        notes.append('%s too wide for %d side edge%s: cut down to %.4g (half the shortest side edge)'
                     % ('Support' if support else 'Width', short, '' if short == 1 else 's', to_ui(offset / reach)))
    close = sum(1 for s in sides if 2 * offset <= s < CLOSE * offset)
    if close:
        notes.append('%d side edge%s leave a thin face next to the hold (an edge loop close by)' % (close, '' if close == 1 else 's'))
    odd = dict((m.path, _odd_faces(m.path)) for m in found)
    edges = ['%s.e[%d]' % (m.path, e) for m in found for e in m.ids]
    nodes = cmds.polyBevel3(edges, offset=to_ui(offset), offsetAsFraction=False, segments=4 if support else 2,
                            chamfer=False, worldSpace=True, fillNgons=True, mergeVertices=True,
                            mergeVertexTolerance=0.0001, smoothingAngle=30, autoFit=True) or []
    nodes = [n for n in nodes if cmds.objExists(n) and cmds.nodeType(n) == 'polyBevel3']
    more = sum(_odd_faces(p) - n for p, n in odd.items())
    if more > 0:
        notes.append('%d new face%s not quads (open ends, corners): look there' % (more, '' if more == 1 else 's'))
    return nodes, to_ui(offset / reach), notes


def set_offset(nodes, width_ui, support=False, undo=True):
    """The slider: the width of the last Hold, live on its bevel nodes."""
    state = cmds.undoInfo(q=True, state=True)
    if not undo and state:
        cmds.undoInfo(stateWithoutFlush=False)
    try:
        for n in nodes:
            if cmds.objExists(n):
                cmds.setAttr(n + '.offset', width_ui * (2.0 if support else 1.0))
    finally:
        if not undo and state:
            cmds.undoInfo(stateWithoutFlush=True)


# ------------------------------------------------------------------ Set Length
def _join(items, pairs):
    top = dict((i, i) for i in items)

    def find(i):
        while top[i] != i:
            top[i] = top[top[i]]
            i = top[i]
        return i
    for a, b in pairs:
        top[find(a)] = find(b)
    return find


def set_length(width_ui, flip=False, keep_uvs=True):
    """Each selected ring edge to width_ui long, along itself: one end stays, the other moves.
    The ends of the ring edges make 2 sides (rows of points joined by edges). Kept: the side with an
    edge of it picked too (to choose by hand), else the side on the sharper corner; flip: the other one.
    Returns (edges set, notes)."""
    if width_ui <= 0:
        raise HoldError('the length must be more than 0.')
    found = meshes('the ring edges to set, plus an edge of the side to keep if you like')
    want = to_cm(width_ui)
    moves, done, unsure, skipped = {}, 0, 0, 0
    for m in found:
        chosen = set(m.ids)
        degree = {}
        for e in m.ids:
            for v in m.ends(e):
                degree[v] = degree.get(v, 0) + 1
        # an edge both of whose ends touch other picked edges marks the side to keep; the rest are rings
        marks = [e for e in m.ids if all(degree[v] > 1 for v in m.ends(e))] if len(m.ids) > 1 else []
        rings = [e for e in m.ids if e not in marks]
        if not rings:
            rings, marks = marks, []
        ring_set = set(rings)
        ends = set(v for e in rings for v in m.ends(e))
        links = {}                  # edges joining 2 ends: the rows of the 2 sides
        for v in ends:
            for s in m.around(v):
                if s in ring_set:
                    continue
                a, b = m.ends(s)
                if a in ends and b in ends:
                    links[s] = (a, b)
        side = _join(ends, links.values())
        ladder = _join(set(side(v) for v in ends), [(side(a), side(b)) for a, b in (m.ends(e) for e in rings)])
        kept_by_hand = set(side(v) for e in marks for v in m.ends(e) if v in ends)

        def score(s):
            """How sharp the side's row is: the angle of its own edges (the corner edge of a hold: 90,
            the hold edge on a flat face: 0); a side of 1 point: the sharpest edge at it."""
            row = [m.angle(e) for e, (a, b) in links.items() if side(a) == s]
            if row:
                return sum(row) / len(row)
            vs = [v for v in ends if side(v) == s]
            return sum(max([m.angle(x) for x in m.around(v) if x not in ring_set] or [0.0]) for v in vs) / len(vs)
        keep = {}
        for lad in set(ladder(side(v)) for v in ends):
            sides = sorted(set(side(v) for v in ends if ladder(side(v)) == lad))
            hand = [s for s in sides if s in kept_by_hand]
            if hand:
                keep[lad] = hand[0]
                continue
            scores = sorted(((score(s), s) for s in sides), reverse=True)
            if len(scores) > 1 and scores[0][0] - scores[1][0] < SAME_DEG:
                unsure += 1
                scores = sorted(scores, key=lambda x: x[1])
            best, other = scores[0][1], scores[-1][1]
            keep[lad] = other if flip and len(scores) > 1 else best
        for e in rings:
            a, b = m.ends(e)
            if side(a) == side(b):
                skipped += 1
                continue
            stay, go = (a, b) if side(a) == keep[ladder(side(a))] else (b, a)
            d = m.pts[go] - m.pts[stay]
            if d.length() < 1e-9:
                skipped += 1
                continue
            moves.setdefault((m.path, go), []).append(m.pts[stay] + d.normal() * want)
            done += 1
    for (path, v), targets in moves.items():
        p = [sum(t[i] for t in targets) / len(targets) for i in range(3)]      # a point of 2+ ring edges: between
        cmds.move(to_ui(p[0]), to_ui(p[1]), to_ui(p[2]), '%s.vtx[%d]' % (path, v), absolute=True, worldSpace=True,
                  preserveUV=bool(keep_uvs))
    notes = []
    if unsure:
        notes.append('%d place%s with no sharper corner on either side: one side kept by guess, use Flip or '
                     'pick an edge of the side to keep' % (unsure, '' if unsure == 1 else 's'))
    if skipped:
        notes.append('%d edge%s left as they were (both ends on one side, or no length)' % (skipped, '' if skipped == 1 else 's'))
    if not done:
        raise HoldError('no ring edge could be set%s.' % (': ' + notes[-1] if notes else ''))
    return done, notes


def average_length():
    """Average length of the selected edges, scene unit (the Get buttons)."""
    found = meshes('the edges to measure')
    lengths = [m.length(e) for m in found for e in m.ids]
    return to_ui(sum(lengths) / len(lengths))


def smooth_preview(on):
    """Maya's 3 / 1 keys on the meshes of the selection."""
    objs = cmds.ls(sl=True, objectsOnly=True, long=True) or []
    objs += cmds.ls(hilite=True, long=True) or []
    found = []
    for o in objs:
        shapes = [o] if cmds.objectType(o, isAType='mesh') else (cmds.listRelatives(o, shapes=True, type='mesh', fullPath=True, noIntermediate=True) or [])
        found += [s for s in shapes if s not in found]
    if not found:
        raise HoldError('select meshes (or their edges) for Smooth preview.')
    cmds.displaySmoothness(found, polygonObject=3 if on else 1)
    return len(found)
