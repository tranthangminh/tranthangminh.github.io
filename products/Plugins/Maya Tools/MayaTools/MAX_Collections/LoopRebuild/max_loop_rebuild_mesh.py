# MAX Loop Rebuild - mesh: the cuts. Reduce (remove vertices, triangle transitions), Increase
# (insert vertices, fans), pentagon fix after a second pass.
from __future__ import division, print_function

import maya.cmds as cmds

from max_loop_rebuild_base import _add, _len, _mul, _sub
from max_loop_rebuild_loops import _Topo, _groups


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


def _reduce(node, topo, loops, pick):
    """Every loop goes to loop.goal edges. pick(first loop, count): vertex indices to remove."""
    removed, ring_of = set(), {}
    for grp in _groups(topo, loops):
        first = grp[0][0]
        rem0 = [first.verts[i] for i in pick(first, first.edges - first.goal)]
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


def _increase(node, topo, loops, pick):
    """Every loop goes to loop.goal edges. pick(first loop, count, tri): edge indices to cut
    (tri: per edge, how many of its faces are triangles)."""
    chosen, loop_vs = [], set()
    for l in loops:
        loop_vs.update(l.verts)
    for grp in _groups(topo, loops):
        first = grp[0][0]
        pairs0 = first.pairs()
        count = first.goal - first.edges
        tri = []
        for a, c in pairs0:
            s = 0
            for loop, m in grp:
                p = (m[a], m[c])
                s += sum(1 for f in topo.faces_with(p)
                         if topo.edge_in_face(p[0], p[1], f) and len(topo.fverts(f)) == 3)
            tri.append(s)
        pos = pick(first, count, tri)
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
    dels, used = set(), set()     # used: a face merged once already (twice would make a pentagon)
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
            if y not in loop_vs and y not in new_vs and not (set(fs) & used):
                dels.add(eid)
                used.update(fs)
    if dels:
        cmds.polyDelEdge(['%s.e[%d]' % (node, e) for e in sorted(dels)], cv=False)
    return mids


def _fix_pentagons(node, kept):
    """A second Reduce removes vertices whose spokes already end in transition triangles: their
    faces merge into pentagons next to the loop. Each one becomes a fan of 3 triangles, the
    transition Reduce makes: from the corner opposite a loop edge (2 loop vertices), from the
    middle loop vertex (3 in a row), else one cut (a triangle + a quad)."""
    loop_vs = set(v for verts, _ in kept for v in verts)
    skip = set()
    for _ in range(4 * len(loop_vs) + 4):
        topo = _Topo(node)
        cuts, key = None, None
        for v in sorted(loop_vs):
            for f in topo.vfaces(v):
                fv = topo.fverts(f)
                if len(fv) == 5 and frozenset(fv) not in skip:
                    cuts, key = _pentagon_cuts(fv, loop_vs), frozenset(fv)
                    break
            if cuts:
                break
        if not cuts:
            return
        skip.add(key)
        for a, b in cuts:
            t = _Topo(node)
            # only across a face they share (polySplit between 2 faces would add vertices)
            if t.edge(a, b) is None and t.faces_with((a, b)):
                _run_split(node, [('v', a), ('v', b)])


def _pentagon_cuts(fv, loop_vs):
    on = [v in loop_vs for v in fv]
    for k in range(5):      # 3 loop vertices in a row: fan from the middle one
        if on[k - 1] and on[k] and on[(k + 1) % 5] and on.count(True) == 3:
            return [(fv[k], fv[(k + 2) % 5]), (fv[k], fv[(k + 3) % 5])]
    for k in range(5):      # a loop edge: fan from the opposite corner
        if on[k] and on[(k + 1) % 5]:
            m = fv[(k + 3) % 5]
            return [(fv[k], m), (fv[(k + 1) % 5], m)]
    k = on.index(True)
    return [(fv[k], fv[(k + 2) % 5])]
