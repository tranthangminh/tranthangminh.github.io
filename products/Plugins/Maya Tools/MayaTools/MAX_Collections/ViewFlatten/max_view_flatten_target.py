# MAX View Flatten - target: where the points go, as seen in the view.
# A line on the screen is a plane seen from its edge: normal n (in the screen), n . p = c. A point moved
# along one screen direction until it is on that plane keeps the other direction and its depth.
from __future__ import division, print_function

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the whole tool.
    import sys as _sys
    import maya.mel as _mel
    _sys.path.insert(0, _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ViewFlatten")
    import max_view_flatten as _tool
    _tool.open_view_flatten()

import math

from max_view_flatten_base import FlattenError, add, dot

SAME = 0.002        # points this close to an end (part of the line's length) are averaged: the same end, seen in depth
STEEP = 0.1         # the line must lean at least this much (about 6 degrees) away from the way the points move


class Target(object):
    """n, c: the plane (None for Point); move: the screen direction the points move along; spot: Point,
    a place on the line of sight all points go to."""

    def __init__(self, n=None, c=0.0, move=None, spot=None):
        self.n, self.c, self.move, self.spot = n, c, move, spot


def ends(flat):
    """The 2 points furthest apart on the screen."""
    pts = sorted(set(flat))
    if len(pts) < 2:
        raise FlattenError('the points already are one point in this view.')

    def half(points):
        hull = []
        for p in points:
            while len(hull) > 1 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                     <= (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])):
                hull.pop()
            hull.append(p)
        return hull
    hull = list(set(half(pts) + half(pts[::-1])))
    hull.sort()
    return max(((a, b) for i, a in enumerate(hull) for b in hull[i + 1:]),
               key=lambda ab: (ab[0][0] - ab[1][0]) ** 2 + (ab[0][1] - ab[1][1]) ** 2)


def target(kind, points, axes):
    """kind: 'line_h' / 'line_v' / 'line_p' (points move left-right / up-down / the shortest way, square to
    the line, onto the line between the 2 ends), 'point'."""
    right, up, back = axes
    flat = [(dot(p, right), dot(p, up)) for p in points]
    if kind == 'point':
        mid = [(min(f[i] for f in flat) + max(f[i] for f in flat)) / 2.0 for i in (0, 1)]
        return Target(spot=add(add((0.0, 0.0, 0.0), right, mid[0]), up, mid[1]))
    if len(points) < 3:
        raise FlattenError('select 3 points or more.')
    a, b = ends(flat)
    size = math.hypot(b[0] - a[0], b[1] - a[1])

    def middle(e):
        near = [f for f in flat if math.hypot(f[0] - e[0], f[1] - e[1]) <= SAME * size]
        return [sum(f[i] for f in near) / len(near) for i in (0, 1)]
    a, b = middle(a), middle(b)
    size = math.hypot(b[0] - a[0], b[1] - a[1])
    x, y = -(b[1] - a[1]) / size, (b[0] - a[0]) / size
    n = add(add((0.0, 0.0, 0.0), right, x), up, y)
    move = {'line_h': right, 'line_v': up, 'line_p': n}[kind]
    if abs(dot(n, move)) < STEEP:
        raise FlattenError('the 2 ends are %s in this view, use %s.' % (
            ('level', 'Vertical or Perpendicular') if kind == 'line_h' else ('above each other', 'Horizontal or Perpendicular')))
    return Target(n, x * a[0] + y * a[1], move)


def free(t, p, back):
    """Where p goes without sliding."""
    if t.spot:
        return add(t.spot, back, dot(p, back))
    return add(p, t.move, (t.c - dot(t.n, p)) / dot(t.n, t.move))
