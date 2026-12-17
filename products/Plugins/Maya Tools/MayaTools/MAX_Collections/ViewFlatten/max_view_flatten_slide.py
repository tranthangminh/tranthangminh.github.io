# MAX View Flatten - slide: reach the target along the edges or the surface, so the shape around the
# points stays. The height of a point can change. Everything is worked out on the mesh as it was.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _sys.path.insert(0, _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ViewFlatten")
    import max_view_flatten as _tool
    _tool.open_view_flatten()

from bisect import bisect_left, bisect_right

from max_view_flatten_base import add, dot, length, sub
from max_view_flatten_target import free

FLAT = 0.1          # an edge / surface this close to parallel with the target (about 6 degrees) cannot lead there
FAR = 1.0 / FLAT    # a slide is at most this many times as long as the straight move


def along_edges(mesh, t, ids=None):
    """Each point along one of its edges that leave the selection: the one that reaches the plane
    before its other end, nearest first; else an edge made longer (the open end of a tube). Points with
    only selected ones around (the middle of a cap) go the way their neighbours go.
    ids: the points going to this plane (an edge piece), default all selected ones; the other selected
    points still count as the selection (no slide along an edge to them).
    Returns ({vertex: place}, how many moved straight, how many went past the next point)."""
    ids = mesh.ids if ids is None else ids
    inside = set(mesh.ids)
    links = mesh.neighbours()
    way, past = {}, 0               # way: the move per 1 cm towards the plane
    for v in ids:
        p = mesh.pts[v]
        gap = t.c - dot(t.n, p)
        best = None
        for w in links[v]:
            if w in inside:
                continue
            e = sub(mesh.pts[w], p)
            rise = dot(t.n, e)
            if abs(rise) <= FLAT * length(e):
                continue
            k = gap / rise          # 0 = here, 1 = the other end of the edge
            rank = (not 0.0 <= k < 0.999, length(e) / abs(rise))
            if best is None or rank < best[0]:
                best = (rank, k, tuple(x / rise for x in e))
        if best:
            way[v] = best[2]
            past += best[1] >= 0.999
    todo = [v for v in ids if v not in way]
    while todo:
        found = {}
        for v in todo:
            near = [way[w] for w in links[v] if w in way]
            if near:
                found[v] = tuple(sum(s[i] for s in near) / len(near) for i in range(3))
        if not found:
            break
        way.update(found)
        todo = [v for v in todo if v not in found]
    straight = tuple(x / dot(t.n, t.move) for x in t.move)
    out = dict((v, add(mesh.pts[v], way.get(v, straight), t.c - dot(t.n, mesh.pts[v]))) for v in ids)
    return out, len(todo), past


def _cut(mesh, tris, t):
    """The mesh cut by the plane: [(a, b, a is on an open edge, b is, normal)]."""
    d = [dot(t.n, p) - t.c for p in mesh.pts]
    rows, uses = [], {}
    for tri in tris:
        up = [d[v] >= 0 for v in tri]
        if up[0] == up[1] == up[2]:
            continue
        ends = []
        for i in range(3):
            a, b = tri[i], tri[i - 2]
            if up[i] != up[i - 2]:
                a, b = min(a, b), max(a, b)
                uses[(a, b)] = uses.get((a, b), 0) + 1
                ends.append(((a, b), add(mesh.pts[a], sub(mesh.pts[b], mesh.pts[a]), d[a] / (d[a] - d[b]))))
        rows.append((ends, mesh.tri_normal(tri)))
    return [(x[1], y[1], uses[x[0]] == 1, uses[y[0]] == 1, n) for (x, y), n in rows]


def _nearest(cuts, goal, normal):
    """(place on the cut nearest to goal, it is where the surface ends)"""
    best = None
    for a, b, open_a, open_b, n in cuts:
        if dot(n, normal) <= 0:     # the other side of a thin wall
            continue
        e = sub(b, a)
        size = dot(e, e)
        k = max(0.0, min(1.0, dot(sub(goal, a), e) / size)) if size else 0.0
        q = add(a, e, k)
        far = length(sub(goal, q))
        if best is None or far < best[0]:
            best = (far, q, (k == 0.0 and open_a) or (k == 1.0 and open_b))
    return best


def _hits(mesh, tris, spots, axes):
    """Where the line of sight through each spot goes through the mesh: {spot: [(place, normal)]}."""
    right, up, back = axes
    flat = [(dot(p, right), dot(p, up)) for p in mesh.pts]
    row = sorted((dot(s, right), dot(s, up), s) for s in spots)
    xs = [r[0] for r in row]
    out = dict((s, []) for s in spots)
    for tri in tris:
        corners = [flat[v] for v in tri]
        x0, x1 = min(f[0] for f in corners), max(f[0] for f in corners)
        more = 1e-6 * (x1 - x0)
        for i in range(bisect_left(xs, x0 - more), bisect_right(xs, x1 + more)):
            x, y, s = row[i]
            a, b, c = [(f[0] - x, f[1] - y) for f in corners]
            k = [b[0] * c[1] - b[1] * c[0], c[0] * a[1] - c[1] * a[0], a[0] * b[1] - a[1] * b[0]]
            size = k[0] + k[1] + k[2]
            if abs(size) < 1e-12 or min(w / size for w in k) < -1e-6:
                continue
            p = (0.0, 0.0, 0.0)
            for w, v in zip(k, tri):
                p = add(p, mesh.pts[v], w / size)
            out[s].append((add(s, back, dot(p, back)), mesh.tri_normal(tri)))
    return out


def along_surface(mesh, goals, axes):
    """goals: {vertex: its Target}: one line or point for all, a line per edge piece, or a point per
    group. Each vertex to the place on the mesh nearest to its straight move. Where the surface ends,
    the surface is taken as going on flat. Returns ({vertex: place}, how many moved straight)."""
    if not goals:
        return {}, 0
    tris = mesh.triangles()
    normals = mesh.normals(tris)
    spots = set(t.spot for t in goals.values() if t.spot)
    found = _hits(mesh, tris, spots, axes) if spots else None
    cuts = {}                       # the mesh cut by each line's plane, once per line
    out, plain = {}, 0
    for v, t in goals.items():
        p, normal = mesh.pts[v], normals[v]
        goal = free(t, p, axes[2])
        limit = FAR * length(sub(goal, p)) + 1e-6
        q = None
        if t.spot:
            hits = [h for h, n in found[t.spot] if dot(n, normal) > 0 and length(sub(h, p)) <= limit]
            if hits:
                q = min(hits, key=lambda h: length(sub(h, p)))
        else:
            if t not in cuts:
                cuts[t] = _cut(mesh, tris, t)
            near = _nearest(cuts[t], goal, normal)
            if near and (not near[2] or near[0] < 1e-6) and length(sub(near[1], p)) <= limit:
                q = near[1]
            else:
                side = add(normal, t.n, -dot(normal, t.n))
                if length(side) > FLAT:
                    q = add(goal, side, -dot(normal, sub(goal, p)) / dot(side, side))
        plain += q is None
        out[v] = q or goal
    return out, plain
