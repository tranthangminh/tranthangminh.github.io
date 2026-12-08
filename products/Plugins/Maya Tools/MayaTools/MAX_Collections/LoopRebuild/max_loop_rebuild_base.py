# MAX Loop Rebuild - base: shared names, edge counts (2^x, 3*2^x, 9*2^x) and where to
# remove / insert vertices along a loop (spread evenly, mirror-symmetric, run by run), and the
# small vector maths. Plain Python, no Maya.
from __future__ import division, print_function

import math


CHUNK = 'MAX Loop Rebuild'
MODES = (('circle', 'Circle'), ('corners', 'Corners'), ('freeform', 'Freeform'))


def _is_nice(c):
    """2^x, 3*2^x or 9*2^x (3 and up)."""
    if c < 3:
        return False
    for b in (1, 3, 9):
        if c % b == 0 and (c // b) & (c // b - 1) == 0:
            return True
    return False


def nice_counts(n):
    """(reduce counts, increase counts) for a loop of n edges: 2^x, 3*2^x, 9*2^x from n/4 to 4n."""
    vals = [c for c in range(3, 4 * n + 1) if _is_nice(c)]
    return [c for c in vals if (n + 3) // 4 <= c < n], [c for c in vals if c > n]


def _round(x):
    return int(math.floor(x + 0.5))


def _plain_spread(n, count, edges):
    half = -0.5 if edges else 0.0
    return sorted(set(_round((j + 0.5) * n / count + half) % n for j in range(count)))


def _sym_spread(n, count, edges=False):
    """count places out of n, evenly spread and mirror-symmetric about place 0.
    Vertices (edges=False): 1..n-1, never 2 side by side, i <-> n-i (closed loop: about the
    fixed vertex 0; a run between 2 fixed vertices 0 and n: about its middle).
    Edges: 0..n-1 (edge i = vertex i to i+1), i <-> n-1-i."""
    if count <= 0:
        return []
    if count >= n:
        return list(range(n))
    half = -0.5 if edges else 0.0
    out = set()
    for j in range(count // 2):
        i = _round((j + 0.5) * n / count + half)
        out.add(i)
        out.add((n - 1 - i) if edges else (n - i))
    if count % 2:
        out.add(_round((count // 2 + 0.5) * n / count + half))
    out = sorted(out)
    ok = len(out) == count and all(0 <= i < n for i in out)
    if ok and not edges:
        ok = out[0] >= 1 and all(b - a > 1 for a, b in zip(out, out[1:]))
    return out if ok else _plain_spread(n, count, edges)


def _sides(n, closed, fixed):
    """[(first vertex, edge count)] of the runs between fixed vertex indices. n: loop edges."""
    f = sorted(set(fixed))
    if closed:
        return [(f[k], (f[(k + 1) % len(f)] - f[k] - 1) % n + 1) for k in range(len(f))]
    return [(f[k], f[k + 1] - f[k]) for k in range(len(f) - 1)]


def _apportion(sizes, caps, total):
    """total split over the runs in proportion to their sizes, each within its cap."""
    tot = float(sum(sizes)) or 1.0
    want = [total * s / tot for s in sizes]
    got = [min(int(w), c) for w, c in zip(want, caps)]
    left = total - sum(got)
    order = sorted(range(len(sizes)), key=lambda k: (-(want[k] - int(want[k])), -sizes[k], k))
    while left > 0:
        grew = False
        for k in order:
            if left > 0 and got[k] < caps[k]:
                got[k] += 1
                left -= 1
                grew = True
        if not grew:
            break
    return got


def _pick_runs(n, closed, count, fixed, edges):
    """Corners: count vertices (edges=False) / edges spread over the runs between the fixed
    vertices, symmetric inside each run; the fixed ones never move."""
    out = []
    runs = _sides(n, closed, fixed)
    sizes = [s for _, s in runs]
    caps = [s if edges else s // 2 for s in sizes]
    for (st, s), c in zip(runs, _apportion(sizes, caps, count)):
        for i in _sym_spread(s, c, edges):
            out.append((st + i) % n if closed else st + i)
    return sorted(set(out))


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


CIRCLE_TOL = 0.01       # every vertex within 1% of the radius (and of the plane): a circle
CORNER_DEG = 65.0       # default (a hexagon turns 60: still a circle): a turn sharper than this is a corner (the window can change it)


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


def reduce_add(pts):
    s = (0.0, 0.0, 0.0)
    for p in pts:
        s = _add(s, p)
    return s


def _newell(pts):
    """Unit normal of the loop (Newell), (0,0,0) when it has none."""
    nrm = (0.0, 0.0, 0.0)
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        nrm = _add(nrm, ((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])))
    return _unit(nrm)


def _bbox_center(pts):
    return tuple((min(p[k] for p in pts) + max(p[k] for p in pts)) / 2.0 for k in range(3))


def _turn(prev, p, nxt):
    """Turning angle (degrees) at p."""
    a, b = _unit(_sub(p, prev)), _unit(_sub(nxt, p))
    return math.degrees(math.acos(max(-1.0, min(1.0, _dot(a, b)))))


ARC_MIN_DEG = 45.0      # an open loop is a Circle (an arc) only from this sweep up
BEND_MIN_DEG = 10.0     # an open loop switched to Circle: under this sweep it is straight, not bent
