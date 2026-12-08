# Mirror Helper, seam tools - check: what is wrong on the mirror plane. Nothing is changed here.
# The distance alone cannot tell a middle point that slipped from a detail modelled close to the
# middle, so the edges decide:
# - whole mesh (before Delete half): a good middle line = no edge and no face goes through the plane.
#   Where one does: an end much nearer to the plane than the other (and inside the Check range)
#   slipped; else there is no point there, the mesh must be cut.
# - half mesh (before a merge): the open edges are followed along the plane. Open edges that leave it
#   (a neck, a sleeve) or lie elsewhere (a hole) are not looked at.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/ToolsAroundTheWorld/"
    _sys.path.insert(0, _dir + "MirrorSeam")
    _mel.eval('source "' + _dir + 'MirrorHelper.mel"')

from max_mh_base import Mesh, length, sub

SLIP = 0.25         # whole mesh: the near end is at most this part of the edge away from the plane
SLOPE = 0.2         # half mesh: an open edge leaving the plane flatter than this still is the seam
BUMP = 0.25         # half mesh: one point out of line by up to this part of the gap it sits in


class Report(object):
    """issues: [(text, components to select, fixable)]; snap: vertices to drop onto the plane;
    cut: the faces through the plane must be cut; seam: there are open edges at the plane;
    nearest: distance of the nearest open point (None: a closed mesh)."""

    def __init__(self, node, plane, whole):
        self.node, self.plane, self.whole = node, plane, whole
        self.issues, self.snap, self.cut, self.seam, self.nearest = [], [], False, False, None

    def fixable(self):
        return bool(self.snap or self.cut)


def _groups(links):
    """Connected groups of {node: set of nodes}."""
    left, out = set(links), []
    while left:
        todo, group = [left.pop()], set()
        while todo:
            v = todo.pop()
            group.add(v)
            for w in links[v]:
                if w in left:
                    left.discard(w)
                    todo.append(w)
        out.append(group)
    return out


def crossing(mesh, d):
    """(edges, faces) going through the plane; d = distance of each vertex."""
    edges = [e for e, (a, b) in enumerate(mesh.edges) if min(d[a], d[b]) < -mesh.eps and max(d[a], d[b]) > mesh.eps]
    faces = [f for f, vs in enumerate(mesh.faces)
             if min(d[v] for v in vs) < -mesh.eps and max(d[v] for v in vs) > mesh.eps]
    return edges, faces


def _many(n, one, more):
    return '%d %s' % (n, one if n == 1 else more)


def _off_text(d, ids):
    return _many(len(ids), 'point', 'points') + ' off the plane (max %.4g cm)' % max(abs(d[v]) for v in ids)


def check_whole(node, plane, rng):
    mesh = Mesh(node)
    r = Report(node, plane, True)
    d = [plane.dist(p) for p in mesh.pts]
    off = set()
    for e in crossing(mesh, d)[0]:
        a, b = sorted(mesh.edges[e], key=lambda v: abs(d[v]))
        if abs(d[a]) <= rng and abs(d[a]) <= SLIP * (abs(d[a]) + abs(d[b])):
            off.add(a)
    if off:
        r.snap = sorted(off)
        r.issues.append((_off_text(d, off), mesh.vtx(off), True))
    edges, faces = crossing(mesh, [0.0 if v in off else x for v, x in enumerate(d)])
    r.cut = bool(faces)
    if edges:
        r.issues.append((_many(len(edges), 'edge crosses', 'edges cross') + ' the plane with no point there',
                         ['%s.e[%d]' % (node, e) for e in edges], True))
    hit = set(f for e in edges for f in mesh.edge_faces[e])
    only = [f for f in faces if f not in hit]
    if only:
        r.issues.append((_many(len(only), 'face crosses', 'faces cross') + ' the plane with no edge there',
                         ['%s.f[%d]' % (node, f) for f in only], True))
    return r


def check_half(node, plane, rng):
    mesh = Mesh(node)
    r = Report(node, plane, False)
    d = [plane.dist(p) for p in mesh.pts]
    side = 1.0 if sum(d) >= 0 else -1.0
    on = set(v for v, x in enumerate(d) if abs(x) <= mesh.eps)
    border = [mesh.edges[e] for e in mesh.border()]
    links = {}
    for a, b in border:
        links.setdefault(a, set()).add(b)
        links.setdefault(b, set()).add(a)
    if links:
        r.nearest = min(abs(d[v]) for v in links)

    def gap(a, b):
        return length(sub(mesh.pts[a], mesh.pts[b]))

    def flat(a, b):
        """An open edge along the plane, both ends inside the Check range."""
        return max(abs(d[a]), abs(d[b])) <= rng and abs(d[a] - d[b]) <= SLOPE * gap(a, b)

    off, bump = set(), set()
    for group in _groups(dict((v, links[v] - on) for v in links if v not in on)):
        ends = set(w for v in group for w in links[v] if w in on)
        if len(ends) >= 2 and max(abs(d[v]) for v in group) <= rng:
            off |= group                    # between 2 good points: part of the seam
            continue
        if len(ends) == 2 and len(group) == 1:
            a, b = ends
            if abs(d[min(group)]) <= BUMP * gap(a, b):
                bump |= group
                continue
        # the rest of the border leaves the plane (a neck, a sleeve): followed only while it is flat
        todo, seen = list(ends), set()
        while todo:
            v = todo.pop()
            for w in links[v]:
                if w in group and w not in seen and flat(v, w):
                    seen.add(w)
                    todo.append(w)
        off |= seen
    good = on | off
    r.seam = any(a in good and b in good for a, b in border)
    # a whole seam beside the plane: a row of 2 or more flat open edges with no good point on it
    rest = dict((v, set(w for w in links[v] if w not in good and flat(v, w))) for v in links if v not in good)
    rows = set(v for g in _groups(rest) if len(g) >= 3 for v in g)
    if rows and not r.seam:
        off |= rows
        rows, r.seam = set(), True

    def add(ids, one, more, comp='vtx', fix=False):
        if ids:
            r.issues.append((_many(len(ids), one, more), ['%s.%s[%d]' % (node, comp, i) for i in sorted(ids)], fix))
    if off:
        r.snap = sorted(off)
        r.issues.append((_off_text(d, off), mesh.vtx(off), True))
    add(bump, 'point far off the plane, between 2 good ones', 'points far off the plane, between good ones')
    add(rows, '', 'open points in a row beside the plane (a second seam?)')
    add([v for v, x in enumerate(d) if x * side < -mesh.eps and v not in off and v not in bump],
        'point on the other side of the plane', 'points on the other side of the plane')
    add([f for f, vs in enumerate(mesh.faces) if all(v in on for v in vs)],
        'face lies on the plane (a wall inside after a merge)', 'faces lie on the plane (walls inside after a merge)', 'f')
    cells = {}
    for v in links:
        if v in on or v in off:
            cells.setdefault(tuple(int(round(x / mesh.eps)) for x in plane.drop(mesh.pts[v])), []).append(v)
    add([v for vs in cells.values() if len(vs) > 1 for v in vs], '', 'seam points share a place (they stay apart)')
    return r


def is_whole(node, plane):
    """A whole mesh (a good part of it on both sides), not a half."""
    d = [plane.dist(p) for p in Mesh(node).pts]
    lo, hi = max(0.0, -min(d)), max(0.0, max(d))
    return min(lo, hi) > 0.2 * max(lo, hi)
