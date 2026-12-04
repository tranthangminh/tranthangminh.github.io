# MAX Loop Count: change how many edges a selected edge loop has (e.g. 20 -> 10) and rebuild the
# mesh around it. Python 2 and 3 (Maya 2018-2027), maya.cmds + maya.api.OpenMaya only.
# MAX Collections button (Model > Tools): MAX_RunPythonModuleCMD imports this module and calls open_loop_count().
# Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# Reduce (N -> M, M >= N/2): one vertex in every k is removed from each loop, spread evenly.
#   For a removed vertex b (ring neighbours a, c), every edge b-x leaving the loop ("spoke"):
#   - x is removed too (a parallel selected loop, same count): the spoke is deleted, 2 quads -> 1 quad.
#   - otherwise the faces a-b-x and c-b-x are cut a-x and c-x, then the spoke is deleted:
#     the strip becomes the triangle transition (a,a',x) (a,x,c) (c,x,c').
#   - a face that already is a triangle (a fan to a pole) is not cut, only the spoke is deleted.
#   polyDelEdge -cleanVertices then removes b (left with 2 edges), so a-c becomes one straight edge.
# Increase (N -> M, M <= 2N): a vertex is inserted in the middle of one edge in every k, then joined:
#   - to the same new vertex on a parallel selected loop (through the quad between them),
#   - to the opposite vertex of a triangle (then the diagonals a-x / c-x are removed where the 2
#     triangles make a quad: the exact undo of Reduce),
#   - to the nearest opposite vertex of a quad / n-gon that is not between 2 selected loops.
# Keep Shape (Increase, on by default): each new vertex is moved onto the loop's curve, worked out
#   from the loop before the cut: a circle (plane + circle fit, every vertex within 0.5%) -> exactly
#   on it; else the 4-point curve 9/16(a+c) - 1/16(p+n); next to a corner (turn > 40 deg and over
#   twice its neighbours') or an open end, a quadratic through the 3 points on the other side, so
#   straight runs stay straight and corners stay sharp. UVs stay where the cut put them.
# Loops that are parallel (same count, joined vertex to vertex) are changed at the same places, so
# the removed / inserted vertices line up. Other loops are changed on their own.
# "Nice" counts (1 vertex in every k) are listed as buttons; another count is spread as evenly as it
# can and gives a warning. Offset moves which vertices are removed / where they are inserted.
from __future__ import division, print_function

import bisect
import maya.cmds as cmds
import maya.mel as mel
import maya.api.OpenMaya as om

WINDOW = 'MAXLoopCountWindow'
TITLE = 'Loop Count'
CHUNK = 'MAX Loop Count'
F_TARGET = 'MAXLC_target'
F_OFFSET = 'MAXLC_offset'
T_INFO = 'MAXLC_info'
L_REDUCE = 'MAXLC_reduce'
L_INCREASE = 'MAXLC_increase'
C_KEEP = 'MAXLC_keepShape'
OV_KEEP = 'MAXLC_keepShape'     # optionVar: Keep Shape on / off

_last = {}   # last Apply: edges selected before, target, offset (for Shift)


# ---------------------------------------------------------------- mesh access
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


def _selected_edges():
    """{mesh transform (long name): [edge ids]} of the selected edges."""
    out = {}
    for c in cmds.ls(cmds.filterExpand(sm=32) or [], long=True, flatten=True) or []:
        node = _node_of(c)
        if cmds.nodeType(node) == 'mesh':
            node = cmds.listRelatives(node, parent=True, fullPath=True)[0]
        out.setdefault(node, []).append(_index_of(c))
    return out


# ---------------------------------------------------------------- loops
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


def _start_at_max_x(topo, loop):
    """Closed loop: start at the vertex with the biggest X (then Z) so the result is the same
    whichever edge was picked first, and symmetric along X."""
    if not loop.closed:
        return
    pts = [topo.fn.getPoint(v) for v in loop.verts]
    i = max(range(len(pts)), key=lambda k: (round(pts[k].x, 4), round(pts[k].z, 4)))
    loop.verts = loop.verts[i:] + loop.verts[:i]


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


# ---------------------------------------------------------------- counts
def _divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def nice_counts(n):
    """(reduce counts, increase counts) that change 1 vertex in every k, for a loop of n edges."""
    red = sorted(set(n - n // k for k in _divisors(n) if k >= 2 and n - n // k >= 2))
    inc = sorted(set(n + n // m for m in _divisors(n)))
    return red, inc


def _spread(n, count, offset, closed):
    """count indices out of n, as evenly as possible. Closed: 0..n-1 (wraps).
    Open: 1..n-1 (the 2 ends stay)."""
    if count <= 0:
        return []
    if closed:
        return sorted(set((int(j * n / count) + offset) % n for j in range(count)))
    step = max(1, n // count)
    shift = offset % step
    idx = [int(j * n / count) + 1 + shift for j in range(count)]
    if idx[-1] > n - 1:
        idx = [int(j * n / count) + 1 for j in range(count)]
    return sorted(set(i for i in idx if 1 <= i <= n - 1))


# ---------------------------------------------------------------- split helper
def _run_split(node, path):
    """polySplit along path: a list of ('v', vertex) / ('m', (a, c)) points (midpoint of edge a-c).
    Consecutive points must share a face. A path that can't go through a vertex is cut there."""
    topo = _Topo(node)
    # shared face between consecutive points
    def faces_of(p):
        if p[0] == 'v':
            return set(topo.vfaces(p[1]))
        a, c = p[1]
        return set(f for f in topo.faces_with((a, c)) if topo.edge_in_face(a, c, f))

    faces = []
    for i in range(len(path) - 1):
        common = faces_of(path[i]) & faces_of(path[i + 1])
        good = []
        for f in common:
            # already joined by an edge of that face: nothing to cut there
            if path[i][0] == 'v' and path[i + 1][0] == 'v' and topo.edge_in_face(path[i][1], path[i + 1][1], f):
                continue
            good.append(f)
        faces.append(good[0] if good else None)

    pieces, cur = [], []
    for i, p in enumerate(path):
        f_in = faces[i - 1] if i > 0 else None
        f_out = faces[i] if i < len(faces) else None
        if p[0] == 'm':
            a, c = p[1]
            spec = (topo.edge(a, c), 0.5)
        else:
            v = p[1]
            want = [f for f in (f_in, f_out) if f is not None]
            spec = None
            for e in topo.vedges(v):
                ea, eb = topo.ev(e)
                if all(topo.edge_in_face(ea, eb, f) for f in want):
                    spec = (e, 0.0 if ea == v else 1.0)
                    break
            if spec is None and len(want) == 2:
                # no edge on both faces: end the piece here, start a new one from the same vertex
                for e in topo.vedges(v):
                    ea, eb = topo.ev(e)
                    if topo.edge_in_face(ea, eb, f_in):
                        cur.append((e, 0.0 if ea == v else 1.0))
                        break
                pieces.append(cur)
                cur = []
                for e in topo.vedges(v):
                    ea, eb = topo.ev(e)
                    if topo.edge_in_face(ea, eb, f_out):
                        spec = (e, 0.0 if ea == v else 1.0)
                        break
        if f_in is None and cur:
            pieces.append(cur)
            cur = []
        if spec is not None and spec[0] is not None:
            cur.append(spec)
    pieces.append(cur)
    made = 0
    for piece in pieces:
        if len(piece) >= 2:
            cmds.polySplit(node, ip=piece)
            made += 1
    return made


def _chain_segments(segs):
    """Join vertex paths that end where another starts ([a,x,c] + [c,y,e] -> [a,x,c,y,e]),
    never closing a ring, so one polySplit does a whole zigzag."""
    segs = [list(s) for s in segs]
    joined = True
    while joined:
        joined = False
        for i in range(len(segs)):
            for j in range(len(segs)):
                if i == j or not segs[i] or not segs[j]:
                    continue
                s, t = segs[i], segs[j]
                for tt in (t, t[::-1]):
                    if s[-1] == tt[0] and s[0] != tt[-1] and not (set(s) & set(tt[1:])):
                        segs[i] = s + tt[1:]
                        segs[j] = []
                        joined = True
                        break
                if joined:
                    break
            if joined:
                break
        segs = [s for s in segs if s]
    return segs


# ---------------------------------------------------------------- reduce / increase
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


def _reduce(node, topo, loops, target, offset):
    removed, ring_of = set(), {}
    for grp in _groups(topo, loops):
        first = grp[0][0]
        n = first.edges
        count = n - target
        pos = _spread(n if first.closed else n, count, offset, first.closed)
        rem0 = [first.verts[i] for i in pos]
        for loop, m in grp:
            idx = dict((v, i) for i, v in enumerate(loop.verts))
            for v0 in rem0:
                b = m[v0]
                removed.add(b)
                ring_of[b] = loop.ring_nbrs(idx[b])
    segs, dels = [], []
    for b in sorted(removed):
        a, c = ring_of[b]
        for x in topo.nbrs(b):
            if x in (a, c):
                continue
            dels.append((b, x))
            if x in removed:
                continue
            path = []
            for n_ in (a, c):
                if n_ is None:
                    continue
                fs = topo.faces_with((b, x, n_))
                if fs and len(topo.fverts(fs[0])) > 3 and topo.edge(n_, x) is None:
                    path.append(n_)
            if len(path) == 2:
                segs.append([path[0], x, path[1]])
            elif len(path) == 1:
                segs.append([path[0], x])
    for seg in _chain_segments(segs):
        _run_split(node, [('v', v) for v in seg])
    topo = _Topo(node)
    ids = sorted(set(e for e in (topo.edge(b, x) for b, x in dels) if e is not None))
    if ids:
        cmds.polyDelEdge(['%s.e[%d]' % (node, e) for e in ids], cv=True)
    return removed


def _new_mid(topo, pair, old_nv):
    """The new vertex cut into edge a-c: joined to both and nearest the middle of a-c (a cut
    can also join a new vertex to a, so being a neighbour of both is not enough)."""
    a, c = pair
    mid = _mul(_add(tuple(topo.fn.getPoint(a))[:3], tuple(topo.fn.getPoint(c))[:3]), 0.5)
    best, dist = None, None
    for v in topo.nbrs(a):
        if v >= old_nv and c in topo.nbrs(v):
            d = _len(_sub(tuple(topo.fn.getPoint(v))[:3], mid))
            if dist is None or d < dist:
                best, dist = v, d
    return best


def _increase(node, topo, loops, target, offset):
    chosen, loop_vs = [], set()
    for l in loops:
        loop_vs.update(l.verts)
    for grp in _groups(topo, loops):
        first = grp[0][0]
        pairs0 = first.pairs()
        n, count = len(pairs0), target - first.edges
        # start where the edges touch triangles (a Reduce transition): the new vertices go back
        # where Reduce took them, whatever vertex the loop starts at. Offset counts from there.
        tri = []
        for a, c in pairs0:
            s = 0
            for loop, m in grp:
                p = (m[a], m[c])
                s += sum(1 for f in topo.faces_with(p)
                         if topo.edge_in_face(p[0], p[1], f) and len(topo.fverts(f)) == 3)
            tri.append(s)
        best = max(range(n), key=lambda o: (sum(tri[i] for i in _spread(n, count, o, True)), -o))
        pos = _spread(n, count, best + offset, True)
        for loop, m in grp:
            for i in pos:
                a, c = pairs0[i]
                chosen.append((m[a], m[c]))
    # chains: chosen edges on opposite sides of a quad (between 2 parallel loops). Not through an
    # n-gon: a cylinder's n-gon cap holds every edge of its border loop.
    key = [frozenset(p) for p in chosen]
    efaces = [set(f for f in topo.faces_with(p) if topo.edge_in_face(p[0], p[1], f)) for p in chosen]
    quads = [set(f for f in fs if len(topo.fverts(f)) == 4) for fs in efaces]
    link = dict((i, []) for i in range(len(chosen)))
    for i in range(len(chosen)):
        for j in range(i + 1, len(chosen)):
            if key[i] != key[j] and quads[i] & quads[j]:
                link[i].append(j)
                link[j].append(i)
    done, plans = set(), []
    for i in range(len(chosen)):
        if i in done or len(link[i]) > 1:
            continue
        chain, prev, cur = [i], None, i
        done.add(i)
        while True:
            nxt = [j for j in link[cur] if j != prev and j not in done]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            chain.append(cur)
            done.add(cur)
        plans.append(chain)
    for i in range(len(chosen)):     # chains closed on themselves (rare): take them as they come
        if i not in done:
            plans.append([i])
            done.add(i)

    def end_of(ci, f):
        """Where the new vertex on edge ci goes inside face f (the side away from the chain):
        (x, x2). Triangle: x = its 3rd vertex. Quad: x, x2 = the 2 far corners (a fan of 3
        triangles, the mirror of Reduce's transition). Pentagon: x = the corner opposite the edge
        (2 quads). Bigger n-gon (a cylinder cap): no cut, it only gets the new vertex."""
        a, c = chosen[ci]
        fv = topo.fverts(f)
        rest = [v for v in fv if v not in (a, c)]
        if not rest or len(rest) > 3:
            return None, None
        if len(rest) == 1:
            return rest[0], None
        n = len(fv)
        if len(rest) == 3:
            k = fv.index(c)
            step = 1 if fv[(k + 1) % n] != a else -1
            return fv[(k + 2 * step) % n], None
        k = fv.index(a)
        near_a = fv[(k - 1) % n] if fv[(k + 1) % n] == c else fv[(k + 1) % n]
        k = fv.index(c)
        near_c = fv[(k - 1) % n] if fv[(k + 1) % n] == a else fv[(k + 1) % n]
        return near_a, (near_c if len(rest) == 2 else None)

    def outer_faces(ci, other):
        return sorted(efaces[ci] - (efaces[other] if other is not None else set()))

    paths, ends = [], []    # ends: (edge index, x, x2)
    for chain in plans:
        if len(chain) == 1:
            fs = outer_faces(chain[0], None)[:2]
            se = [end_of(chain[0], f) for f in fs]
            s, s2 = se[0] if se else (None, None)
            e, e2 = se[1] if len(se) > 1 else (None, None)
            ci_s = ci_e = chain[0]
        else:
            fs = outer_faces(chain[0], chain[1])
            s, s2 = end_of(chain[0], fs[0]) if fs else (None, None)
            fs = outer_faces(chain[-1], chain[-2])
            e, e2 = end_of(chain[-1], fs[0]) if fs else (None, None)
            ci_s, ci_e = chain[0], chain[-1]
        path = ([('v', s)] if s is not None else []) + [('m', chosen[i]) for i in chain] + \
               ([('v', e)] if e is not None else [])
        paths.append(path)
        ends += [(ci_s, s, s2), (ci_e, e, e2)]
    old_nv = topo.nv
    lone = []       # an edge between two n-gons: only a new vertex, no cut
    for path in paths:
        if len(path) >= 2:
            _run_split(node, path)
        elif path:
            lone.append(path[0][1])
    if lone:
        topo = _Topo(node)
        es = [topo.edge(a, c) for a, c in lone]
        cmds.polySubdivideEdge(['%s.e[%d]' % (node, e) for e in es if e is not None], dv=1)
    # quads: the second cut, from the new vertex to the other far corner
    seconds = [(ci, x2) for ci, x, x2 in ends if x2 is not None]
    if seconds:
        for ci, x2 in seconds:
            topo = _Topo(node)      # fresh after every cut
            v = _new_mid(topo, chosen[ci], old_nv)
            if v is not None:
                _run_split(node, [('v', v), ('v', x2)])
    # the diagonals a-x / c-x that now close 2 triangles into a quad (undo of Reduce)
    topo = _Topo(node)
    mids = {}
    for a, c in chosen:
        v = _new_mid(topo, (a, c), old_nv)
        if v is not None:
            mids[frozenset((a, c))] = v
    new_vs = set(mids.values())
    dels = set()
    for ci, x, x2 in ends:
        # only triangle ends (a quad end became its own fan)
        if x is None or x2 is not None or frozenset(chosen[ci]) not in mids:
            continue
        v = mids[frozenset(chosen[ci])]
        for n_ in chosen[ci]:
            eid = topo.edge(n_, x)
            if eid is None:
                continue
            fs = [f for f in topo.faces_with((n_, x)) if topo.edge_in_face(n_, x, f)]
            if len(fs) != 2 or any(len(topo.fverts(f)) != 3 for f in fs):
                continue
            other = [f for f in fs if v not in topo.fverts(f)]
            if len(other) != 1:
                continue
            y = [w for w in topo.fverts(other[0]) if w not in (n_, x)][0]
            if y not in loop_vs and y not in new_vs:
                dels.add(eid)
    if dels:
        cmds.polyDelEdge(['%s.e[%d]' % (node, e) for e in sorted(dels)], cv=False)
    return mids


# ---------------------------------------------------------------- Keep Shape
CIRCLE_TOL = 0.005      # every vertex within 0.5% of the radius (and of the plane): a circle
CORNER_DEG = 40.0       # a turn sharper than this, and over twice its neighbours': a corner


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _len(a):
    return _dot(a, a) ** 0.5


def _unit(a):
    n = _len(a)
    return _mul(a, 1.0 / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def _solve3(m, r):
    """3x3 linear system (Cramer). None when singular."""
    def det(a):
        return (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
                - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
                + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    d = det(m)
    if abs(d) < 1e-18:
        return None
    out = []
    for k in range(3):
        mk = [[r[i] if j == k else m[i][j] for j in range(3)] for i in range(3)]
        out.append(det(mk) / d)
    return out


def _fit_circle(pts):
    """(center, radius, u, v) when the points lie on a circle, else None."""
    if len(pts) < 4:
        return None
    n = len(pts)
    cen = _mul(reduce_add(pts), 1.0 / n)
    # Newell normal of the polygon
    nrm = (0.0, 0.0, 0.0)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        nrm = _add(nrm, ((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])))
    nrm = _unit(nrm)
    if _len(nrm) < 0.5:
        return None
    u = _unit(_sub(pts[0], cen))
    u = _unit(_sub(u, _mul(nrm, _dot(u, nrm))))
    if _len(u) < 0.5:
        return None
    v = _cross(nrm, u)
    xy = [(_dot(_sub(p, cen), u), _dot(_sub(p, cen), v)) for p in pts]
    # algebraic fit x^2 + y^2 + D x + E y + F = 0 (least squares)
    sxx = sum(x * x for x, y in xy); sxy = sum(x * y for x, y in xy); syy = sum(y * y for x, y in xy)
    sx = sum(x for x, y in xy); sy = sum(y for x, y in xy)
    zz = [x * x + y * y for x, y in xy]
    sol = _solve3([[sxx, sxy, sx], [sxy, syy, sy], [sx, sy, n]],
                  [-sum(z * x for z, (x, y) in zip(zz, xy)), -sum(z * y for z, (x, y) in zip(zz, xy)), -sum(zz)])
    if sol is None:
        return None
    cx, cy = -sol[0] / 2.0, -sol[1] / 2.0
    r2 = cx * cx + cy * cy - sol[2]
    if r2 <= 0:
        return None
    r = r2 ** 0.5
    for (x, y), p in zip(xy, pts):
        if abs(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 - r) > CIRCLE_TOL * r:
            return None
        if abs(_dot(_sub(p, cen), nrm)) > CIRCLE_TOL * r:
            return None
    return _add(cen, _add(_mul(u, cx), _mul(v, cy))), r, u, v


def reduce_add(pts):
    s = (0.0, 0.0, 0.0)
    for p in pts:
        s = _add(s, p)
    return s


def _turn(prev, p, nxt):
    """Turning angle (degrees) at p."""
    import math
    a, b = _unit(_sub(p, prev)), _unit(_sub(nxt, p))
    return math.degrees(math.acos(max(-1.0, min(1.0, _dot(a, b)))))


def _shape_points(topo, loop):
    """{frozenset((a, c)): position} for every edge a-c of the loop: the point between a and c on
    the loop's curve. A circle: exactly on it. Else the 4-point curve 9/16(a+c) - 1/16(p+n)
    (straight runs stay straight); next to a corner, or at an open end, the side is straight."""
    import math
    vs = loop.verts
    pts = [tuple(topo.fn.getPoint(v))[:3] for v in vs]
    n = len(vs)
    out = {}
    circle = _fit_circle(pts) if loop.closed else None
    if circle:
        cen, r, u, v = circle
        ang = [math.atan2(_dot(_sub(p, cen), v), _dot(_sub(p, cen), u)) for p in pts]
        for i in range(n):
            j = (i + 1) % n
            d = math.atan2(math.sin(ang[j] - ang[i]), math.cos(ang[j] - ang[i]))
            t = ang[i] + d / 2.0
            out[frozenset((vs[i], vs[j]))] = _add(cen, _add(_mul(u, r * math.cos(t)), _mul(v, r * math.sin(t))))
        return out

    def at(i):
        if loop.closed:
            return pts[i % n]
        return pts[i] if 0 <= i < n else None

    turns = []
    for i in range(n):
        p, q = at(i - 1), at(i + 1)
        turns.append(_turn(p, pts[i], q) if p is not None and q is not None else None)
    corner = []
    for i in range(n):
        t = turns[i]
        if t is None:
            corner.append(True)       # open end
            continue
        nb = [turns[k % n] if loop.closed else (turns[k] if 0 <= k < n else None) for k in (i - 1, i + 1)]
        nb = [x for x in nb if x is not None]
        corner.append(t > CORNER_DEG and t > 2.0 * (sum(nb) / len(nb) if nb else 0.0))
    for i in range(n if loop.closed else n - 1):
        j = (i + 1) % n
        a, c = pts[i], pts[j]
        p = None if corner[i] else at(i - 1)
        q = None if corner[j] else (at(i + 2) if loop.closed or i + 2 < n else None)
        if p is not None and q is not None:     # cubic through p, a, c, q
            pos = _sub(_mul(_add(a, c), 9.0 / 16.0), _mul(_add(p, q), 1.0 / 16.0))
        elif q is not None:                     # corner / end at a: quadratic through a, c, q
            pos = _sub(_add(_mul(a, 3.0 / 8.0), _mul(c, 3.0 / 4.0)), _mul(q, 1.0 / 8.0))
        elif p is not None:                     # corner / end at c: quadratic through p, a, c
            pos = _sub(_add(_mul(a, 3.0 / 4.0), _mul(c, 3.0 / 8.0)), _mul(p, 1.0 / 8.0))
        else:                                   # corners at both ends: straight
            pos = _mul(_add(a, c), 0.5)
        out[frozenset((vs[i], vs[j]))] = pos
    return out


# ---------------------------------------------------------------- apply
def describe(sel=None):
    """Text for the window + the edge count of the loops ('' when they differ)."""
    sel = _selected_edges() if sel is None else sel
    if not sel:
        return 'Select edge loops', None
    parts, counts = [], set()
    for node, ids in sel.items():
        loops, err = _build_loops(_Topo(node), ids)
        if err:
            return 'Loop Count: ' + err, None
        for l in loops:
            counts.add(l.edges)
        by = {}
        for l in loops:
            by.setdefault((l.edges, l.closed), 0)
            by[(l.edges, l.closed)] += 1
        for (n, closed), k in sorted(by.items()):
            parts.append('%d loop%s x %d edges%s' % (k, 's' if k > 1 else '', n, '' if closed else ' (open)'))
    return ', '.join(parts), (counts.pop() if len(counts) == 1 else None)


def apply_count(target, offset=0, quiet=False, keep_shape=True):
    """Change every selected loop to target edges. Returns True when something changed.
    keep_shape: new vertices (Increase) go on the loop's curve, not in the middle of the straight edge."""
    sel = _selected_edges()
    if not sel:
        cmds.warning('Loop Count: select edge loops.')
        return False
    before = cmds.ls(sl=True, long=True)
    target = int(target)
    if target < 2:
        cmds.warning('Loop Count: the edge count must be 2 or more.')
        return False
    new_sel, uneven, changed = [], False, False
    cmds.undoInfo(openChunk=True, chunkName=CHUNK)
    try:
        for node, ids in sel.items():
            topo = _Topo(node)
            loops, err = _build_loops(topo, ids)
            if err:
                cmds.warning('Loop Count: ' + err)
                continue
            for l in loops:
                _start_at_max_x(topo, l)
            n = loops[0].edges
            if any(l.edges != n for l in loops):
                cmds.warning('Loop Count: the loops on %s have different edge counts; they all get %d.'
                             % (node.split('|')[-1], target))
            todo_red = [l for l in loops if target < l.edges]
            todo_inc = [l for l in loops if target > l.edges]
            for l in todo_red:
                # removed vertices never touch: closed keeps >= half, open keeps both ends too
                low = (l.edges + 1) // 2 if l.closed else l.edges - l.edges // 2
                if target < max(low, 3 if l.closed else 1):
                    cmds.warning('Loop Count: %d -> %d removes more than half; run it twice (e.g. %d -> %d -> %d).'
                                 % (l.edges, target, l.edges, max(low, target), target))
                    return False
            for l in todo_inc:
                if target > 2 * l.edges:
                    cmds.warning('Loop Count: %d -> %d adds more than double; run it twice.' % (l.edges, target))
                    return False
            for l in todo_red + todo_inc:
                red, inc = nice_counts(l.edges)
                if target not in red + inc:
                    uneven = True
            if todo_red:
                removed = sorted(_reduce(node, topo, todo_red, target, offset))
                changed = True
                topo = _Topo(node)
                for l in todo_red:
                    keep = [v - bisect.bisect_left(removed, v) for v in l.verts if v not in set(removed)]
                    new_sel += _loop_edges(topo, node, keep, l.closed)
            if todo_inc:
                # Keep Shape: where the new vertices go, from the loop as it is now
                places = [_shape_points(topo, l) for l in todo_inc] if keep_shape else []
                mids = _increase(node, topo, todo_inc, target, offset)
                changed = True
                for pl in places:
                    for key, pos in pl.items():
                        if key in mids:
                            cmds.xform('%s.vtx[%d]' % (node, mids[key]), objectSpace=True, translation=pos)
                topo = _Topo(node)
                for l in todo_inc:
                    vs = []
                    for a, c in l.pairs():
                        vs.append(a)
                        if frozenset((a, c)) in mids:
                            vs.append(mids[frozenset((a, c))])
                    if not l.closed:
                        vs.append(l.verts[-1])
                    new_sel += _loop_edges(topo, node, vs, l.closed)
        if new_sel:     # inside the chunk: one Undo takes back the mesh and the selection
            cmds.select(new_sel, r=True)
    finally:
        cmds.undoInfo(closeChunk=True)
    if changed:
        _last.clear()
        _last.update(selection=before, target=target, offset=offset, keep_shape=keep_shape)
        if uneven and not quiet:
            cmds.warning('Loop Count: %d does not divide evenly, the mesh is not regular.' % target)
    return changed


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


def shift_last():
    """Undo the last Apply and do it again with the next offset."""
    if not _last or cmds.undoInfo(q=True, undoName=True) != CHUNK:
        cmds.warning('Loop Count: Shift works right after Apply.')
        return
    cmds.undo()
    cmds.select(_last['selection'], r=True)
    offset = _last['offset'] + 1
    apply_count(_last['target'], offset, keep_shape=_last.get('keep_shape', True))
    if cmds.intField(F_OFFSET, exists=True):
        cmds.intField(F_OFFSET, e=True, v=offset)


# ---------------------------------------------------------------- window
def _token(name, fallback):
    try:
        mel.eval('if (!`exists MAX_ThemeInitCMD`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Theme.mel";'
                 % cmds.internalVar(userAppDir=True))
        mel.eval('MAX_ThemeInitCMD();')
        v = mel.eval('global float $gMAX_%s[]; $tmp_maxlc = $gMAX_%s;' % (name, name))
        if v and len(v) == 3:
            return tuple(v)
    except Exception:
        pass
    return fallback


def _ui_keep():
    return cmds.checkBox(C_KEEP, q=True, v=True) if cmds.checkBox(C_KEEP, exists=True) else True


def _ui_apply(*args):
    apply_count(cmds.intField(F_TARGET, q=True, v=True), cmds.intField(F_OFFSET, q=True, v=True),
                keep_shape=_ui_keep())


def _ui_pick(count):
    def run(*args):
        cmds.intField(F_TARGET, e=True, v=count)
        cmds.intField(F_OFFSET, e=True, v=0)
        apply_count(count, 0, keep_shape=_ui_keep())
    return run


def _ui_refresh(*args):
    if not cmds.window(WINDOW, exists=True):
        return
    text, n = describe()
    cmds.text(T_INFO, e=True, l=text)
    for lay in (L_REDUCE, L_INCREASE):
        for ch in cmds.layout(lay, q=True, ca=True) or []:
            cmds.deleteUI(ch)
    if n is None:
        return
    red, inc = nice_counts(n)
    bg = _token('bgControl', (0.365, 0.365, 0.365))
    for lay, counts in ((L_REDUCE, red[::-1]), (L_INCREASE, inc)):
        for c in counts:
            cmds.button(l=str(c), w=38, h=24, bgc=bg, p=lay, c=_ui_pick(c),
                        ann='%d -> %d edges per loop' % (n, c))
    if cmds.intField(F_TARGET, q=True, v=True) in (0, n):
        cmds.intField(F_TARGET, e=True, v=red[0] if red else n)


def open_loop_count(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    if cmds.windowPref(WINDOW, exists=True):
        cmds.windowPref(WINDOW, remove=True)
    header = _token('headerModel', (0.391, 0.336, 0.287))
    action = _token('cOrange', (0.859, 0.580, 0.337))
    plain = _token('bgControl', (0.365, 0.365, 0.365))
    cmds.window(WINDOW, title=TITLE, rtf=True, mnb=False, mxb=False, w=260)
    cmds.columnLayout(adj=True)
    cmds.frameLayout(l='Loop Count', bgc=header, mw=6, mh=6)
    cmds.columnLayout(adj=True, rs=5)
    cmds.text(T_INFO, l='Select edge loops', al='left')
    cmds.text(l='Reduce', al='left', fn='smallPlainLabelFont')
    cmds.flowLayout(L_REDUCE, wr=True)
    cmds.setParent('..')
    cmds.text(l='Increase', al='left', fn='smallPlainLabelFont')
    cmds.flowLayout(L_INCREASE, wr=True)
    cmds.setParent('..')
    cmds.rowLayout(nc=4, adj=4, cw4=(44, 50, 44, 60), ct4=('both', 'both', 'both', 'both'), co4=(0, 2, 2, 2))
    cmds.text(l='Edges', al='right')
    cmds.intField(F_TARGET, v=0, ann='Edges per loop after Apply')   # 0 = filled from the selection
    cmds.text(l='Offset', al='right')
    cmds.intField(F_OFFSET, v=0, min=0, ann='Moves which vertices are removed / where they are added')
    cmds.setParent('..')
    keep = cmds.optionVar(q=OV_KEEP) if cmds.optionVar(exists=OV_KEEP) else 1
    cmds.checkBox(C_KEEP, l='Keep Shape (Increase)', v=bool(keep),
                  cc=lambda v: cmds.optionVar(iv=(OV_KEEP, int(bool(v)))),
                  ann='New vertices go on the curve of the loop (a circle stays a circle, an ellipse an '
                      'ellipse, straight runs and corners stay). Off: in the middle of the edge.')
    cmds.rowLayout(nc=2, adj=1, ct2=('both', 'both'), co2=(0, 2))
    cmds.button(l='Apply', h=32, bgc=action, c=_ui_apply, ann='Change the selected loops to that edge count')
    cmds.button(l='Shift', h=32, w=60, bgc=plain, c=lambda *a: shift_last(),
                ann='Undo the last Apply and redo it one vertex further along the loop')
    cmds.setParent('..')
    cmds.showWindow(WINDOW)
    cmds.scriptJob(e=['SelectionChanged', _ui_refresh], parent=WINDOW)
    _ui_refresh()


# Pasted in the Script Editor (Python tab) and run: open the window. Imported (the MAX Collections
# button, MAX_RunPythonModuleCMD): nothing runs until the button calls open_loop_count().
if __name__ == "__main__":
    open_loop_count()
