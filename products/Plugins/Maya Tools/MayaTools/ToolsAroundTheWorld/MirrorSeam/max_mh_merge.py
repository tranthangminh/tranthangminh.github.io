# Mirror Helper, seam tools - merge: join a half and its mirrored copy, point by point.
# The mesh holds both: vertex i and its mirrored copy i + N (checked for every vertex). Only open
# edges lying on the plane are the seam, and a seam point is only ever merged with its own copy:
# there is no search by distance. The counts are checked afterwards, a surprise is taken back.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/ToolsAroundTheWorld/"
    _sys.path.insert(0, _dir + "MirrorSeam")
    _mel.eval('source "' + _dir + 'MirrorHelper.mel"')

import maya.cmds as cmds

from max_mh_base import Mesh, SeamError, length, place, short, sub, ui

TINY = 1e-5         # cm: merge distance, at least (a point and its copy are put on the very same place first)


def merge_pairs(node, plane, loose):
    """loose: slack() of the mesh before it was mirrored. Returns how many pairs were merged (0: no open edge on the plane, nothing done)."""
    mesh = Mesh(node)
    total = len(mesh.pts)
    n = total // 2
    d = [plane.dist(p) for p in mesh.pts]
    border = [mesh.edges[e] for e in mesh.border()]
    seam = [ab for ab in border if max(ab) < n and all(abs(d[v]) <= mesh.eps + loose for v in ab)]
    if not seam:
        return 0
    size = mesh.size()
    tol = max(1e-3, 2e-5 * mesh.far) + 2 * loose
    tiny = max(TINY, 1e-6 * mesh.far)        # float precision far from the origin
    if total % 2 or any(length(sub(plane.mirror(mesh.pts[i]), mesh.pts[i + n])) > tol for i in range(n)):
        raise SeamError('%s: the 2 halves do not match point by point.' % short(node))
    pairs = set(frozenset(ab) for ab in border)
    if any(frozenset((a + n, b + n)) not in pairs for a, b in seam):
        raise SeamError('%s: the 2 halves do not have the same open edges.' % short(node))
    ids = sorted(set(v for ab in seam for v in ab))
    goal = dict((v, plane.drop(mesh.pts[v])) for v in ids)
    # A pair not yet on the very same place is moved aside, merged there and put on the plane at the
    # end: polyMergeVertex forgets moves under about 1e-5. 2 different seam points (nearly) on one
    # place: one pair is parked further away, so they never meet.
    step, cell = max(1.0, size), max(mesh.eps, 4 * tiny)
    cells, aside, parked = set(), {}, 0
    for v in ids:
        x, y, z = [int(round(c / cell)) for c in goal[v]]
        if any((x + i, y + j, z + k) in cells for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)):
            parked += 1
            aside[v] = tuple(c + step * (2 * parked + 1) * a for c, a in zip(goal[v], plane.n))
        else:
            cells.add((x, y, z))
            if mesh.pts[v] != mesh.pts[v + n] or abs(d[v]) > 1e-7:
                aside[v] = tuple(c + step * a for c, a in zip(goal[v], plane.n))
    for v, p in aside.items():
        place(node, v, p)
        place(node, v + n, p)
    cmds.polyMergeVertex(mesh.vtx(ids + [v + n for v in ids]), distance=ui(tiny), alwaysMergeTwoVertices=False, ch=True)
    new = Mesh(node)
    # the copies go, the originals keep their numbers
    ok = (len(new.pts) == total - len(ids) and len(new.faces) == len(mesh.faces)
          and len(new.edges) == len(mesh.edges) - len(seam)
          and all(length(sub(new.pts[v], aside.get(v, goal[v]))) <= tol for v in ids))
    edges = [new.edge_id.get(frozenset(ab)) for ab in seam] if ok else []
    if not ok or any(e is None or len(new.edge_faces[e]) != 2 for e in edges):
        raise SeamError('%s: the merge did not come out as planned (%d pairs, %d points went).'
                        % (short(node), len(ids), total - len(new.pts)))
    for v in aside:
        place(node, v, goal[v])
    cmds.polySoftEdge(['%s.e[%d]' % (node, e) for e in edges], angle=180, ch=True)
    return len(ids)
