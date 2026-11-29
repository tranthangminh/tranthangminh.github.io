# MAX UV Groups - exact gaps after the grid (needs numpy). The grid keeps at least the padding,
# but a shell edge that only clips a cell takes the whole cell, so real gaps come out up to one
# cell wider on each side. tighten() slides the real outlines together (down, then left) until
# the true distance is the padding; gap_stats() measures the gaps.
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put the tool's folders on sys.path,
    # then load the whole tool and open it (MAX_UVGroupsLib.mel). Imported as a module: skipped.
    import os as _os
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_UVGroups"
    for _p in [_root] + [_os.path.join(_root, _f) for _f in ("Common", "Groups", "Layout", "Info", "Unwrap")]:
        if _p not in _sys.path:
            _sys.path.append(_p)
    _mel.eval('source "' + _root + '/MAX_UVGroupsLib.mel"')

import math
import random
import time

import numpy as np

import max_uvgroups_raster as _base


# ---------------------------------------------------------------- exact gaps (after the grid)
# The grid keeps at least the padding, but a shell edge that only clips a cell takes the whole
# cell, so real gaps come out up to one cell wider on each side. tighten() works on the real
# outlines: every piece slides down, then left, until its true distance to the neighbours (or the
# tile padding) is exactly the padding; the freed room at the top / right is used by scaling the
# whole layout up (no pins only) and the slide is repeated.
class _Outline(object):
    """Boundary of one piece in UV: vertices V (k, 2), segments V[ia] -> V[ib], bounding box."""

    def __init__(self, core, shells, pos):
        index = {}
        verts, ia, ib = [], [], []
        for s in core._unique_shells(shells, pos):
            for a, b in core._boundary_edges(s):
                for key in ((s.mesh, a), (s.mesh, b)):
                    if key not in index:
                        index[key] = len(verts)
                        verts.append(pos[key])
                ia.append(index[(s.mesh, a)])
                ib.append(index[(s.mesh, b)])
        if not verts:   # no open border (should not happen in UV space): the points only
            verts = [pos[(s.mesh, uv)] for s in shells for uv in s.uvs]
        self.V = np.array(verts, dtype=float).reshape(-1, 2)
        self.ia = np.array(ia, dtype=int)
        self.ib = np.array(ib, dtype=int)
        self.box()

    def box(self):
        self.lo = self.V.min(axis=0)
        self.hi = self.V.max(axis=0)

    def segs(self):
        return self.V[self.ia], self.V[self.ib]

    def move(self, t):
        self.V += t
        self.lo = self.lo + t
        self.hi = self.hi + t


_CHUNK = 400000


def _hits(P, d, V, A, B, r):
    """Smallest t >= 0 at which one of the points P, moving along the unit vector d, comes within
    r of the outline (vertices V, segments A -> B); inf when none does. A point that already is a
    hair closer than r only blocks when it would move closer still."""
    best = np.inf
    n = len(P)
    if not n:
        return best
    dx, dy = d
    step = max(1, _CHUNK // n)
    px = P[:, 0:1]
    py = P[:, 1:2]
    # round ends: circles of radius r around the vertices
    for k in range(0, len(V), step):
        C = V[k:k + step]
        wx = px - C[None, :, 0]
        wy = py - C[None, :, 1]
        b = wx * dx + wy * dy
        c = wx * wx + wy * wy - r * r
        disc = b * b - c
        sq = np.sqrt(np.maximum(disc, 0.0))
        t = np.where((disc >= 0.0) & (sq - b > 1e-12), np.maximum(-b - sq, 0.0), np.inf)
        t = np.where((c < 0.0) & (b >= 0.0), np.inf, t)      # inside but moving away
        if t.size:
            best = min(best, float(t.min()))
    # sides: the segment pushed out by r on both sides
    for k in range(0, len(A), step):
        a = A[k:k + step]
        e = B[k:k + step] - a
        L = np.hypot(e[:, 0], e[:, 1])
        good = L > 1e-15
        if not good.all():
            a, e, L = a[good], e[good], L[good]
        if not len(L):
            continue
        ex = e[:, 0] / L
        ey = e[:, 1] / L
        nx, ny = -ey, ex
        dn = dx * nx + dy * ny
        de = dx * ex + dy * ey
        hx = px - a[None, :, 0]
        hy = py - a[None, :, 1]
        h = hx * nx + hy * ny
        lam0 = hx * ex + hy * ey
        with np.errstate(divide="ignore", invalid="ignore"):
            for sgn in (1.0, -1.0):
                t = (sgn * r - h) / dn
                lam = lam0 + t * de
                ok = (sgn * dn < -1e-15) & (t >= -1e-12) & (lam >= 0.0) & (lam <= L)
                t = np.where(ok, np.maximum(t, 0.0), np.inf)
                if t.size:
                    best = min(best, float(t.min()))
        inside = (np.abs(h) < r) & (lam0 >= 0.0) & (lam0 <= L) & (h * dn < 0.0)
        if inside.any():
            return 0.0
    return best


def _slide(i, d, outl, ids, r, floor, eps):
    """Move outline i along d (down or left) as far as the padding allows. Returns the distance."""
    o = outl[i]
    axis = 1 if d[1] else 0
    side = 1 - axis
    limit = o.lo[axis] - floor          # down to the tile padding
    if limit <= eps:
        return 0.0
    D = np.array(d, dtype=float)
    band_lo, band_hi = o.lo[side] - r, o.hi[side] + r
    reach = o.lo[axis] - limit - r
    t = limit
    Ai = Bi = None
    for j in ids:
        if j == i:
            continue
        q = outl[j]
        if q.hi[side] < band_lo or q.lo[side] > band_hi or q.hi[axis] < reach or q.lo[axis] > o.hi[axis] + r:
            continue
        if Ai is None:
            Ai, Bi = o.segs()
        Aq, Bq = q.segs()
        t = min(t, _hits(o.V, D, q.V, Aq, Bq, r))
        if t > eps:
            t = min(t, _hits(q.V, -D, o.V, Ai, Bi, r))
        if t <= eps:
            return 0.0
    t -= eps
    if t <= eps:
        return 0.0
    o.move(D * t)
    return t


def tighten(clusters, newpos, movable, pins, pad_uv, margin_uv, deadline, allow_scale=True, bar=None):
    """Pull the gaps down to the real padding (see above). Returns (newpos, rounds)."""
    import max_uvgroups_shells as core

    t0 = time.time()
    outl = {}
    for c in list(movable) + list(pins):
        outl[c] = _Outline(core, clusters[c], newpos)
    ids = list(outl)
    r = max(pad_uv, 1e-6)
    eps = r * 1e-3
    centre = np.array([margin_uv, margin_uv])
    F = 1.0
    T = dict((c, np.zeros(2)) for c in movable)
    room = 1.0 - 2.0 * margin_uv
    rounds = 0
    for rounds in range(1, 25):
        moved = 0.0
        for d in ((0.0, -1.0), (-1.0, 0.0)):
            axis = 1 if d[1] else 0
            for i in sorted(movable, key=lambda c: outl[c].lo[axis]):
                if time.time() > deadline:
                    break
                t = _slide(i, d, outl, ids, r, margin_uv, eps)
                if t:
                    T[i] += np.array(d) * t
                    moved += t
        if bar is not None:
            bar.update(0.99, "Tightening gaps - round %d (%.1fs)" % (rounds, time.time() - t0))
        if time.time() > deadline or (bar is not None and bar.cancelled()):
            break
        grown = False
        if allow_scale and movable:
            hi = np.max([outl[c].hi for c in movable], axis=0)
            f = min(room / max(hi[0] - margin_uv, 1e-9), room / max(hi[1] - margin_uv, 1e-9))
            if f > 1.0005:
                f = 1.0 + (f - 1.0) * 0.999
                for c in movable:
                    o = outl[c]
                    o.V = centre + f * (o.V - centre)
                    o.box()
                    T[c] = T[c] * f
                F *= f
                grown = True
        if _base.DEBUG:
            print("  tighten round %d: moved %.4f, scale x%.4f, %.2fs" % (rounds, moved, F, time.time() - t0))
        if not grown and moved < r * 0.05:
            break
    out = dict(newpos)
    for c in movable:
        tx, ty = T[c]
        for s in clusters[c]:
            for uv in s.uvs:
                u, v = newpos[(s.mesh, uv)]
                out[(s.mesh, uv)] = (margin_uv + F * (u - margin_uv) + tx, margin_uv + F * (v - margin_uv) + ty)
    return out, rounds


def _seg_dist(P, A, B):
    """Smallest distance from any point P to any segment A -> B."""
    best = np.inf
    if not len(P) or not len(A):
        return best
    step = max(1, _CHUNK // len(P))
    for k in range(0, len(A), step):
        a = A[k:k + step]
        e = B[k:k + step] - a
        ee = np.maximum((e * e).sum(axis=1), 1e-30)
        wx = P[:, 0:1] - a[None, :, 0]
        wy = P[:, 1:2] - a[None, :, 1]
        s = np.clip((wx * e[None, :, 0] + wy * e[None, :, 1]) / ee, 0.0, 1.0)
        dx = wx - s * e[None, :, 0]
        dy = wy - s * e[None, :, 1]
        best = min(best, float(np.sqrt((dx * dx + dy * dy).min())))
    return best


def gap_stats(clusters, newpos, movable, pins, reach_uv):
    """(smallest gap, median of each piece's nearest gap) in UV between the real outlines; pieces
    with no neighbour closer than reach_uv are left out of the median. (None, None) if no pairs."""
    import max_uvgroups_shells as core

    outl = {}
    for c in list(movable) + list(pins):
        outl[c] = _Outline(core, clusters[c], newpos)
    ids = list(outl)
    nearest = []
    for i in movable:
        o = outl[i]
        Ai, Bi = o.segs()
        best = np.inf
        for j in ids:
            if j == i:
                continue
            q = outl[j]
            if (q.lo[0] > o.hi[0] + reach_uv or q.hi[0] < o.lo[0] - reach_uv
                    or q.lo[1] > o.hi[1] + reach_uv or q.hi[1] < o.lo[1] - reach_uv):
                continue
            Aq, Bq = q.segs()
            best = min(best, _seg_dist(o.V, Aq, Bq), _seg_dist(q.V, Ai, Bi))
        if best <= reach_uv:
            nearest.append(best)
    if not nearest:
        return None, None
    nearest.sort()
    return nearest[0], nearest[len(nearest) // 2]
