# MAX Loop Rebuild - loops: reading the mesh (_Topo), the selection, building ordered edge
# loops, the fixed vertex / mirror line, parallel loops.
from __future__ import division, print_function

import maya.cmds as cmds
import maya.api.OpenMaya as om

from max_loop_rebuild_base import _bbox_center, _cross, _dot, _len, _newell, _sub, _unit


class _Topo(object):
    """Topology of one mesh, read on demand. Make a new one after every edit."""

    def __init__(self, node):
        sel = om.MSelectionList()
        sel.add(node)
        dag = sel.getDagPath(0)
        try:
            dag.extendToShape()
        except Exception:
            pass
        self.fn = om.MFnMesh(dag)
        self.vit = om.MItMeshVertex(dag)
        self.nv = self.fn.numVertices

    def vedges(self, v):
        self.vit.setIndex(v)
        return list(self.vit.getConnectedEdges())

    def vfaces(self, v):
        self.vit.setIndex(v)
        return list(self.vit.getConnectedFaces())

    def ev(self, e):
        return tuple(self.fn.getEdgeVertices(e))

    def fverts(self, f):
        return list(self.fn.getPolygonVertices(f))

    def nbrs(self, v):
        out = []
        for e in self.vedges(v):
            a, b = self.ev(e)
            out.append(b if a == v else a)
        return out

    def edge(self, a, b):
        for e in self.vedges(a):
            if b in self.ev(e):
                return e
        return None

    def faces_with(self, verts):
        fs = None
        for v in verts:
            s = set(self.vfaces(v))
            fs = s if fs is None else fs & s
        return sorted(fs or [])

    def edge_in_face(self, a, b, f):
        fv = self.fverts(f)
        n = len(fv)
        for i in range(n):
            if (fv[i] == a and fv[(i + 1) % n] == b) or (fv[i] == b and fv[(i + 1) % n] == a):
                return True
        return False


def _node_of(comp):
    return comp.split('.')[0]


def _index_of(comp):
    return int(comp.rsplit('[', 1)[1].rstrip(']'))


def _selected(mask):
    """{mesh transform (long name): [component ids]} of the selected components (filterExpand mask)."""
    out = {}
    for c in cmds.ls(cmds.filterExpand(sm=mask) or [], long=True, flatten=True) or []:
        node = _node_of(c)
        if cmds.nodeType(node) == 'mesh':
            node = cmds.listRelatives(node, parent=True, fullPath=True)[0]
        out.setdefault(node, []).append(_index_of(c))
    return out


def _selected_edges():
    return _selected(32)


def _selected_verts():
    """Selected vertices: the fixed vertex of their loop (the mirror line goes through it)."""
    return dict((k, set(v)) for k, v in _selected(31).items())


class _Loop(object):
    def __init__(self, verts, closed):
        self.verts = verts      # in order
        self.closed = closed

    @property
    def edges(self):        # edge count
        return len(self.verts) if self.closed else len(self.verts) - 1

    def pairs(self):
        n = len(self.verts)
        rng = range(n) if self.closed else range(n - 1)
        return [(self.verts[i], self.verts[(i + 1) % n]) for i in rng]

    def ring_nbrs(self, i):
        n = len(self.verts)
        if self.closed:
            return self.verts[(i - 1) % n], self.verts[(i + 1) % n]
        return (self.verts[i - 1] if i > 0 else None), (self.verts[i + 1] if i < n - 1 else None)


def _build_loops(topo, edge_ids):
    """Selected edges -> ordered loops. Returns (loops, error)."""
    adj = {}
    for e in edge_ids:
        a, b = topo.ev(e)
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    if any(len(v) > 2 for v in adj.values()):
        return [], 'the selected edges cross or branch: select edge loops only.'
    loops, seen = [], set()
    # open loops first (start at an end), then closed ones
    starts = [v for v in adj if len(adj[v]) == 1] + list(adj)
    for s in starts:
        if s in seen:
            continue
        order = [s]
        seen.add(s)
        prev, cur = None, s
        while True:
            nxt = [w for w in adj[cur] if w != prev and w not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            order.append(cur)
            seen.add(cur)
        closed = len(order) > 2 and s in adj[order[-1]] and len(adj[s]) == 2
        loops.append(_Loop(order, closed))
    loops = [l for l in loops if l.edges >= 2]
    if not loops:
        return [], 'select at least one edge loop (2 edges or more).'
    return loops, ''


def _loop_pts(topo, loop):
    return [tuple(topo.fn.getPoint(v))[:3] for v in loop.verts]


def _mirror_dir(pts, cen):
    """Direction of the loop's mirror line: in the loop's plane and in the first of the planes
    YZ, then the one holding the up axis (XY when Y is up, XZ when Z is up), then the last, that
    crosses the loop's plane. None for a loop with no plane."""
    nrm = _newell(pts)
    if _len(nrm) < 0.5:
        return None
    up = cmds.upAxis(q=True, axis=True)
    planes = [(1.0, 0.0, 0.0)] + ([(0.0, 0.0, 1.0), (0.0, 1.0, 0.0)] if up == 'y'
                                  else [(0.0, 1.0, 0.0), (0.0, 0.0, 1.0)])
    for pn in planes:
        d = _cross(nrm, pn)
        if _len(d) > 0.3:
            return _unit(d)
    return None


def _orient(topo, loop, picked):
    """Closed loop: start at its fixed vertex, so the same vertex is kept whichever edge was
    picked first and the changes are mirror-symmetric about it. A selected vertex of the loop;
    else the one nearest the mirror line. Sets loop.axis (the mirror line, None for a selected
    vertex: the line goes through it)."""
    loop.axis = None
    if not loop.closed:
        return
    hit = [i for i, v in enumerate(loop.verts) if v in picked]
    if hit:
        i = hit[0]
    else:
        pts = _loop_pts(topo, loop)
        cen = _bbox_center(pts)
        d = _mirror_dir(pts, cen)
        if d is None:
            return
        loop.axis = d
        dirs = [_unit(_sub(p, cen)) for p in pts]
        i = max(range(len(pts)), key=lambda k: (round(abs(_dot(dirs[k], d)), 5), _dot(dirs[k], d) > 0, -k))
    loop.verts = loop.verts[i:] + loop.verts[:i]


def _align_groups(topo, loops, picked):
    """Parallel loops start at the same spoke: the first loop's fixed vertex, or a selected
    vertex on any of them."""
    for grp in _groups(topo, loops):
        first = grp[0][0]
        if not first.closed or len(grp) < 2:
            continue
        start, axis = first.verts[0], first.axis
        for lp, m in grp:
            back = dict((b, a) for a, b in m.items())
            hit = [v for v in lp.verts if v in picked]
            if hit:
                start, axis = back[hit[0]], None
                break
        for lp, m in grp:
            k = lp.verts.index(m[start])
            lp.verts = lp.verts[k:] + lp.verts[:k]
            lp.axis = axis


def _parallel(topo, l1, l2):
    """l2 vertex for each l1 vertex when the 2 loops run side by side (same count, joined
    vertex to vertex, consecutive vertices still consecutive). Else None."""
    if len(l1.verts) != len(l2.verts) or l1.closed != l2.closed:
        return None
    s2 = set(l2.verts)
    m = {}
    for v in l1.verts:
        hit = [w for w in topo.nbrs(v) if w in s2]
        if len(hit) != 1:
            return None
        m[v] = hit[0]
    if len(set(m.values())) != len(m):
        return None
    pairs2 = set(frozenset(p) for p in l2.pairs())
    for a, c in l1.pairs():
        if frozenset((m[a], m[c])) not in pairs2:
            return None
    return m


def _groups(topo, loops):
    """Loops joined by _parallel, as [(loop, map from the group's first loop)]."""
    groups, used = [], set()
    for i, l in enumerate(loops):
        if i in used:
            continue
        used.add(i)
        grp = [(l, dict((v, v) for v in l.verts))]
        k = 0
        while k < len(grp):
            base, base_map = grp[k]
            for j, other in enumerate(loops):
                if j in used:
                    continue
                m = _parallel(topo, base, other)
                if m:
                    used.add(j)
                    grp.append((other, dict((v0, m[vb]) for v0, vb in base_map.items())))
            k += 1
        groups.append(grp)
    return groups


def _pkey(p):
    return (round(p.x, 6), round(p.y, 6), round(p.z, 6))


def _loop_edges(topo, node, verts, closed):
    n = len(verts)
    out = []
    for i in range(n if closed else n - 1):
        a, b = verts[i], verts[(i + 1) % n]
        if a < topo.nv and b < topo.nv:
            e = topo.edge(a, b)
            if e is not None:
                out.append('%s.e[%d]' % (node, e))
    return out


def _undo_on():
    return bool(cmds.undoInfo(q=True, state=True))


def _select_quiet(sel):
    """Select without a new undo step (one Ctrl+Z after the preview still goes straight back)."""
    cmds.undoInfo(stateWithoutFlush=False)
    try:
        if sel:
            cmds.select(sel, r=True)
        else:
            cmds.select(clear=True)
    finally:
        cmds.undoInfo(stateWithoutFlush=True)
