# MAX Loop Rebuild - shape: circle / arc fit, Circle / Corners / Freeform, where new vertices go
# on the curve (Keep Shape) and the last step (Circle, Even Spacing, Smart Spacing).
from __future__ import division, print_function

import math
from bisect import bisect_right

from max_loop_rebuild_base import (
    ARC_MIN_DEG, BEND_MIN_DEG, CIRCLE_TOL, CORNER_DEG, _add, _bbox_center, _cross, _dot, _len, _mul, _newell,
    _sides, _solve3, _sub, _turn, _unit, reduce_add)
from max_loop_rebuild_loops import _loop_pts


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


def _corner_flags(pts, closed, deg):
    """Per vertex: a corner (turn over deg degrees; the 2 ends of an open loop)."""
    n = len(pts)
    out = []
    for i in range(n):
        if not closed and (i == 0 or i == n - 1):
            out.append(True)
        else:
            out.append(_turn(pts[i - 1], pts[i], pts[(i + 1) % n]) > deg)
    return out


def _arc(pts):
    """(centre, radius, u, v, start angle, signed sweep) when an open run of 4+ points goes one
    way along a circle for ARC_MIN_DEG or more, else None (a nearly straight run also fits a huge
    circle: the sweep keeps it out)."""
    fit = _fit_circle(pts)
    if not fit:
        return None
    cen, r, u, v = fit
    ang = [math.atan2(_dot(_sub(p, cen), v), _dot(_sub(p, cen), u)) for p in pts]
    steps = [math.atan2(math.sin(b - a), math.cos(b - a)) for a, b in zip(ang, ang[1:])]
    if not (all(s > 1e-9 for s in steps) or all(s < -1e-9 for s in steps)):
        return None
    sweep = sum(steps)
    if abs(sweep) < math.radians(ARC_MIN_DEG):
        return None
    return cen, r, u, v, ang[0], sweep


def _bend_arc(pts):
    """The arc nearest to an open run that is not one yet, through its 2 ends: same values as _arc.
    None for a (nearly) straight run, an S with as much on both sides, or ends that meet."""
    a, b = pts[0], pts[-1]
    half = _len(_sub(b, a)) / 2.0
    size = sum(_len(_sub(q, p)) for p, q in zip(pts, pts[1:]))
    if len(pts) < 3 or half <= 1e-4 * size:
        return None
    x = _unit(_sub(b, a))
    area = (0.0, 0.0, 0.0)          # between the run and its chord: gives the plane and the side
    for p, q in zip(pts, pts[1:]):
        area = _add(area, _cross(_sub(q, a), _sub(p, a)))
    area = _sub(area, _mul(x, _dot(area, x)))
    nrm = _unit(area)
    if _len(area) <= 1e-6 * size * size or _len(nrm) < 0.5:
        return None
    y = _cross(nrm, x)              # the side the run bulges to
    mid = _mul(_add(a, b), 0.5)
    xy = [(_dot(_sub(p, mid), x), _dot(_sub(p, mid), y)) for p in pts]
    # centre (0, k), through (-half, 0) and (half, 0): x^2 + y^2 - 2 k y = half^2 (least squares)
    k = sum(v * (u * u + v * v - half * half) for u, v in xy) / (2.0 * sum(v * v for u, v in xy))
    r = (half * half + k * k) ** 0.5
    side = math.pi / 2.0 - math.atan2(-k, half)     # from the top of the arc to an end
    if 2.0 * side < math.radians(BEND_MIN_DEG):
        return None
    return _add(mid, _mul(y, k)), r, x, y, math.pi / 2.0 + side, -2.0 * side


def _deg(value, kind):
    """The corner angle: one number for every loop, or per shape ({'corners': .., 'freeform': ..})."""
    if isinstance(value, dict):
        return float(value.get(kind, CORNER_DEG))
    return float(value)


def classify(pts, closed, deg=CORNER_DEG):
    """'circle' (closed on a circle, or open on an arc of ARC_MIN_DEG+), 'corners' (any other
    closed loop) or 'freeform' (any other open loop). deg: not used (the corner angle only says
    which vertices of a Corners / Freeform loop stay sharp); kept for old callers."""
    if closed:
        return 'circle' if _fit_circle(pts) else 'corners'
    return 'circle' if len(pts) >= 4 and _arc(pts) else 'freeform'


def _mid4(p, a, c, q):
    """The point between a and c on the curve through p, a, c, q (p / q None at a corner / end)."""
    if p is not None and q is not None:     # cubic through p, a, c, q
        return _sub(_mul(_add(a, c), 9.0 / 16.0), _mul(_add(p, q), 1.0 / 16.0))
    if q is not None:                       # corner / end at a: quadratic through a, c, q
        return _sub(_add(_mul(a, 3.0 / 8.0), _mul(c, 3.0 / 4.0)), _mul(q, 1.0 / 8.0))
    if p is not None:                       # corner / end at c: quadratic through p, a, c
        return _sub(_add(_mul(a, 3.0 / 4.0), _mul(c, 3.0 / 8.0)), _mul(p, 1.0 / 8.0))
    return _mul(_add(a, c), 0.5)            # corners at both ends: straight


def _refine(pts, closed):
    """The curve with a point between every 2 (ends of an open run: corners)."""
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        a, c = pts[i], pts[(i + 1) % n]
        if closed:
            p, q = pts[i - 1], pts[(i + 2) % n]
        else:
            p = pts[i - 1] if i > 0 else None
            q = pts[i + 2] if i + 2 < n else None
        out += [a, _mid4(p, a, c, q)]
    return out if closed else out + [pts[-1]]


def _resample(poly, count, weights=None):
    """count + 1 points evenly along the polyline (its 2 ends included). weights: one per piece of
    the polyline, its length counts that many times (Smart Spacing: more points where it is high)."""
    acc = [0.0]
    for i, (a, b) in enumerate(zip(poly, poly[1:])):
        acc.append(acc[-1] + _len(_sub(b, a)) * (weights[i] if weights else 1.0))
    out, j = [], 0
    for k in range(count + 1):
        t = acc[-1] * k / count
        while j < len(poly) - 2 and acc[j + 1] < t:
            j += 1
        seg = acc[j + 1] - acc[j]
        f = (t - acc[j]) / seg if seg > 1e-12 else 0.0
        out.append(_add(poly[j], _mul(_sub(poly[j + 1], poly[j]), max(0.0, min(1.0, f)))))
    return out


# Smart Spacing: more points where the curve turns hard. Each piece of the curve counts
#   (1 - f) + f * (its curvature / the mean curvature of the run), f = Focus (0 = Even Spacing),
# and the points go evenly along that sum. So a straight part is never sparser than 1 / (1 - f)
# times Even Spacing.
SMART_MAX = 4.0         # curvature / mean is cut off here: no pile of tiny edges in one spot
SMART_BLUR = 0.06       # curvature is averaged over this part of the run each way (or one edge of
                        # the result when longer), so the spacing changes step by step
SMART_FULL = 30.0       # a run turning less than this (degrees) in total gets less Focus: nearly
                        # straight runs stay even


def _curvature(pts, closed, corner):
    """Turn per length (radians) at each vertex. A corner / open end has no curvature of its own
    (it stays where it is): None."""
    n = len(pts)
    out = []
    for i in range(n):
        if corner[i]:
            out.append(None)
            continue
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        size = (_len(_sub(b, a)) + _len(_sub(c, b))) / 2.0
        out.append(math.radians(_turn(a, b, c)) / size if size > 1e-12 else 0.0)
    return out


def _smart_weights(dense, curv, count, closed, focus):
    """Weights for _resample(dense, count): dense = a run refined 3 times (8 pieces per edge),
    curv = _curvature of the run's vertices. None = plain Even Spacing."""
    curv = list(curv)
    if curv[0] is None:         # an end: as curved as the vertex next to it
        curv[0] = curv[1] if curv[1] is not None else 0.0
    if curv[-1] is None:
        curv[-1] = curv[-2] if curv[-2] is not None else 0.0
    per = (len(dense) - 1) // (len(curv) - 1)
    at = [0.0]
    for a, b in zip(dense, dense[1:]):
        at.append(at[-1] + _len(_sub(b, a)))
    total = at[-1]
    m = len(dense) - 1
    k = []
    for j in range(m):
        i, t = j // per, (j % per + 0.5) / per
        k.append(curv[i] * (1.0 - t) + curv[i + 1] * t)
    turn = sum(x * (b - a) for x, a, b in zip(k, at, at[1:]))
    focus = max(0.0, min(0.9, focus)) * min(1.0, math.degrees(turn) / SMART_FULL)
    if total <= 1e-12 or focus <= 1e-6:
        return None
    half = max(total / count, SMART_BLUR * total) / 2.0
    for _ in range(2):          # a box average, twice
        acc = [0.0]
        for x, a, b in zip(k, at, at[1:]):
            acc.append(acc[-1] + x * (b - a))

        def area(s):
            """Sum of the curvature from 0 to s (a closed curve goes on round)."""
            turns = 0
            if closed:
                turns = math.floor(s / total)
                s -= turns * total
            j = max(0, min(m - 1, bisect_right(at, s) - 1))
            return turns * acc[-1] + acc[j] + k[j] * (s - at[j])
        new = []
        for a, b in zip(at, at[1:]):
            lo, hi = (a + b) / 2.0 - half, (a + b) / 2.0 + half
            if not closed:
                lo, hi = max(0.0, lo), min(total, hi)
            new.append((area(hi) - area(lo)) / (hi - lo))
        k = new
    mean = sum(x * (b - a) for x, a, b in zip(k, at, at[1:])) / total
    if mean <= 1e-12:
        return None
    return [(1.0 - focus) + focus * min(SMART_MAX, x / mean) for x in k]


def _shape_points(topo, loop, kind=None, deg=CORNER_DEG):
    """{frozenset((a, c)): position} for every edge a-c of the loop: the point between a and c on
    the loop's curve. A circle: exactly on it. Else the 4-point curve 9/16(a+c) - 1/16(p+n)
    (straight runs stay straight); next to a corner, or at an open end, the side is straight."""
    vs = loop.verts
    pts = _loop_pts(topo, loop)
    n = len(vs)
    out = {}
    circle = None
    if kind == 'circle' or (kind is None and loop.closed):
        circle = _fit_circle(pts) if loop.closed else _arc(pts)
    if circle:
        cen, r, u, v = circle[:4]
        ang = [math.atan2(_dot(_sub(p, cen), v), _dot(_sub(p, cen), u)) for p in pts]
        for i in range(n if loop.closed else n - 1):
            j = (i + 1) % n
            d = math.atan2(math.sin(ang[j] - ang[i]), math.cos(ang[j] - ang[i]))
            t = ang[i] + d / 2.0
            out[frozenset((vs[i], vs[j]))] = _add(cen, _add(_mul(u, r * math.cos(t)), _mul(v, r * math.sin(t))))
        return out
    corner = _corner_flags(pts, loop.closed, deg)

    def at(i):
        if loop.closed:
            return pts[i % n]
        return pts[i] if 0 <= i < n else None

    for i in range(n if loop.closed else n - 1):
        j = (i + 1) % n
        p = None if corner[i] else at(i - 1)
        q = None if corner[j] else at(i + 2)
        out[frozenset((vs[i], vs[j]))] = _mid4(p, pts[i], pts[j], q)
    return out


def _circle_frame(pts):
    """(centre, radius, normal, exact): the fitted circle, else Ari Circle Vertex's (bounding box
    centre on the loop's plane, mean radius). None for a loop with no plane."""
    nrm = _newell(pts)
    if _len(nrm) < 0.5:
        return None
    fit = _fit_circle(pts)
    if fit:
        return fit[0], fit[1], nrm, True
    cen = _bbox_center(pts)
    mean = _mul(reduce_add(pts), 1.0 / len(pts))
    cen = _sub(cen, _mul(nrm, _dot(_sub(cen, mean), nrm)))
    r = sum(_len(_sub(p, cen)) for p in pts) / len(pts)
    return cen, r, nrm, False


def _final_positions(topo, loop, kind, even, deg, forced=False):
    """{vertex: position} for the last step: Circle (even: every vertex evenly round, the fixed
    one on the mirror line; an open arc: evenly along it between its ends; not even: a loop
    switched to Circle that is not round yet is pushed onto the circle), Corners / Freeform with
    even (each run between corners / ends / the fixed vertex evenly along its curve).
    even: True / False, or ('smart', focus 0-0.9) = Smart Spacing (on a Circle: the same as even,
    it turns the same everywhere)."""
    vs, pts = loop.verts, _loop_pts(topo, loop)
    n = len(vs)
    out = {}
    if kind == 'circle' and not loop.closed:
        arc = _arc(pts) if n >= 3 else None
        m = n - 1
        at = [float(k) / m for k in range(n)]
        if arc and not even:
            arc = None                  # an arc already, its vertices stay
        elif not arc and forced:        # switched to Circle: bent, the 2 ends stay
            arc = _bend_arc(pts)
            if arc and not even:        # each vertex as far along as it was
                at = [0.0]
                for p, q in zip(pts, pts[1:]):
                    at.append(at[-1] + _len(_sub(q, p)))
                at = [x / at[-1] for x in at]
        if arc:
            cen, r, u, v, a0, sweep = arc
            for k in range(1, m):
                t = a0 + sweep * at[k]
                out[vs[k]] = _add(cen, _add(_mul(u, r * math.cos(t)), _mul(v, r * math.sin(t))))
        return out
    if kind == 'circle' and loop.closed and n >= 3:
        fr = _circle_frame(pts)
        if not fr:
            return out
        cen, r, nrm, exact = fr
        if even:
            d = loop.axis if loop.axis is not None else _sub(pts[0], cen)
            d = _unit(_sub(d, _mul(nrm, _dot(d, nrm))))
            if _len(d) < 0.5:
                return out
            if _dot(_sub(pts[0], cen), d) < 0:
                d = _mul(d, -1.0)
            w = _cross(nrm, d)
            sgn = 1.0 if _dot(_cross(_sub(pts[0], cen), _sub(pts[1], cen)), nrm) >= 0 else -1.0
            for k in range(n):
                t = sgn * 2.0 * math.pi * k / n
                out[vs[k]] = _add(cen, _add(_mul(d, r * math.cos(t)), _mul(w, r * math.sin(t))))
        elif forced and not exact:
            for v, p in zip(vs, pts):
                q = _sub(p, cen)
                q = _unit(_sub(q, _mul(nrm, _dot(q, nrm))))
                if _len(q) > 0.5:
                    out[v] = _add(cen, _mul(q, r))
        return out
    if kind not in ('corners', 'freeform') or not even:
        return out
    flags = _corner_flags(pts, loop.closed, deg)
    fixed = [i for i, f in enumerate(flags) if f]
    focus = even[1] if isinstance(even, tuple) else 0.0
    curv = _curvature(pts, loop.closed, flags) if focus else None
    if loop.closed and not fixed:       # no corner: one smooth closed curve from the fixed vertex
        dense = pts
        for _ in range(3):
            dense = _refine(dense, True)
        dense = dense + [dense[0]]
        w = _smart_weights(dense, curv + [curv[0]], n, True, focus) if focus else None
        for k, p in enumerate(_resample(dense, n, w)[1:-1]):
            out[vs[k + 1]] = p
        return out
    if loop.closed:
        fixed.append(0)
    m = n if loop.closed else n - 1
    for st, s in _sides(m, loop.closed, fixed):
        idx = [(st + k) % n for k in range(s + 1)]
        dense = [pts[i] for i in idx]
        for _ in range(3):
            dense = _refine(dense, False)
        w = _smart_weights(dense, [curv[i] for i in idx], s, False, focus) if focus and s > 1 else None
        for k, p in enumerate(_resample(dense, s, w)[1:-1]):
            out[vs[idx[k + 1]]] = p
    return out
