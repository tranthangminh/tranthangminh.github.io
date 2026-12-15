# UV Max Power - are two UV shells the same shape? One place for every tool that asks (Stack Similar
# and step 10 of Auto Unwrap, Check Padding; the Check tab later). Python 2 (Maya 2018) and 3, no
# numpy, no Maya: shells come in as faces (lists of UV ids, in face-vertex order) plus the positions.
#
# How two shells are matched (15/12):
#  1. quick: same number of faces and UVs, same face sizes, box sizes alike.
#  2. a seed: the biggest face of A is laid on each face of B of the same size (every turn of its
#     corners, both directions), placed by the boxes; the few that fit best are tried.
#  3. a walk over the mesh: from the seed, across every shared edge, face by face, each UV of A gets
#     exactly ONE UV of B (one to one: two close points are never merged, unlike Maya's Match UV).
#     The walk follows the faces, not the nearest points, so tiny details still pair up right.
#  4. the shape check: the best move (and uniform scale, when allowed) from A onto B; every UV must
#     then land within tol x the box of B. Turned or mirror-image shells never fit by a move.
# Both directions in step 2-3: a mirror copy whose UVs lie exactly on the other (faces wound the
# other way) is the same shape.
# mirror (check box "Stack Similar: mirrored too"): a shell that is the mirror image of the other
# (flipped across U or across V) matches too; Match.mirror says which ("U" / "V", "" not flipped).
from __future__ import division, print_function

import math

STACK_TOL = 0.01      # points within 1% of the box: the same shape (Stack Similar, Check Padding)
SCALE_MAX = 0.10      # "Scale to fit": sizes up to 10% apart
_SEEDS = 3            # seed placements walked per pair


class Shape(object):
    """A shell as the matcher sees it. faces: [[uv, ...], ...]; pos: {uv: (u, v)} (or a callable)."""

    def __init__(self, faces, pos):
        self.faces = [list(f) for f in faces if len(f) >= 3]
        get = pos if callable(pos) else pos.__getitem__
        self.uvs = sorted(set(u for f in self.faces for u in f))
        self.pos = dict((u, get(u)) for u in self.uvs)
        us = [p[0] for p in self.pos.values()] or [0.0]
        vs = [p[1] for p in self.pos.values()] or [0.0]
        self.box = (min(us), min(vs), max(us), max(vs))
        self.w, self.h = self.box[2] - self.box[0], self.box[3] - self.box[1]
        self.cu, self.cv = (self.box[0] + self.box[2]) / 2.0, (self.box[1] + self.box[3]) / 2.0
        self.size = max(self.w, self.h, 1e-12)
        self.sig = (len(self.faces), len(self.uvs), tuple(sorted(len(f) for f in self.faces)))
        self._edges = None
        self._seed = None

    def flipped(self, axis):
        """The same faces mirrored across U ("U": u -> -u) or across V ("V": v -> -v)."""
        if axis == "U":
            return Shape(self.faces, dict((u, (-p[0], p[1])) for u, p in self.pos.items()))
        return Shape(self.faces, dict((u, (p[0], -p[1])) for u, p in self.pos.items()))

    def edges(self):
        """{(a, b) with a < b: [face index, ...]}"""
        if self._edges is None:
            e = {}
            for i, f in enumerate(self.faces):
                n = len(f)
                for k in range(n):
                    a, b = f[k], f[(k + 1) % n]
                    if a != b:
                        e.setdefault((a, b) if a < b else (b, a), []).append(i)
            self._edges = e
        return self._edges

    def seed(self):
        """Index of the face with the biggest UV area (the most telling one to start from)."""
        if self._seed is None:
            best, area = 0, -1.0
            for i, f in enumerate(self.faces):
                a = abs(_area(f, self.pos))
                if a > area:
                    best, area = i, a
            self._seed = best
        return self._seed


def _area(face, pos):
    s = 0.0
    n = len(face)
    for k in range(n):
        x0, y0 = pos[face[k]]
        x1, y1 = pos[face[(k + 1) % n]]
        s += x0 * y1 - x1 * y0
    return s / 2.0


class Match(object):
    """pairs {uv of A: uv of B}; A placed on B by u' = s * u + tu, v' = s * v + tv; err: the
    farthest UV after that, as a part of B's box (0.004 = 0.4%)."""

    def __init__(self, pairs, s, tu, tv, err):
        self.pairs, self.s, self.tu, self.tv, self.err = pairs, s, tu, tv, err
        self.mirror = ""


def _fit(a, b, pairs, scale):
    """Best move (+ uniform scale) of A onto B for these pairs: (s, tu, tv, err as a part of B's box)."""
    n = float(len(pairs))
    au = sum(a.pos[x][0] for x in pairs) / n
    av = sum(a.pos[x][1] for x in pairs) / n
    bu = sum(b.pos[y][0] for y in pairs.values()) / n
    bv = sum(b.pos[y][1] for y in pairs.values()) / n
    s = 1.0
    if scale:
        num = den = 0.0
        for x, y in pairs.items():
            dx, dy = a.pos[x][0] - au, a.pos[x][1] - av
            num += dx * (b.pos[y][0] - bu) + dy * (b.pos[y][1] - bv)
            den += dx * dx + dy * dy
        s = num / den if den > 1e-30 else 1.0
    tu, tv = bu - s * au, bv - s * av
    worst = 0.0
    for x, y in pairs.items():
        d = math.hypot(s * a.pos[x][0] + tu - b.pos[y][0], s * a.pos[x][1] + tv - b.pos[y][1])
        if d > worst:
            worst = d
    return s, tu, tv, worst / b.size


def _walk(a, b, fa, fb, rot, step):
    """UV pairs from face fa of A laid on face fb of B (corner 0 of fa on corner rot of fb, going
    the same (step 1) or the other way (-1)), spread face by face over the shared edges. None when
    the two meshes part ways (not the same layout of faces)."""
    m, inv = {}, {}

    def pair(x, y):
        if x in m:
            return m[x] == y
        if y in inv:
            return inv[y] == x
        m[x] = y
        inv[y] = x
        return True

    fl, gl = a.faces[fa], b.faces[fb]
    n = len(fl)
    for k in range(n):
        if not pair(fl[k], gl[(rot + step * k) % n]):
            return None
    ea, eb = a.edges(), b.edges()
    done = {fa: fb}
    used = set([fb])
    todo = [fa]
    while todo:
        f = todo.pop()
        g = done[f]
        fl = a.faces[f]
        n = len(fl)
        for k in range(n):
            x, y = fl[k], fl[(k + 1) % n]
            if x == y:
                continue
            for nf in ea.get((x, y) if x < y else (y, x), ()):
                if nf == f or nf in done:
                    continue
                mx, my = m[x], m[y]
                nl = a.faces[nf]
                cands = [g2 for g2 in eb.get((mx, my) if mx < my else (my, mx), ())
                         if g2 != g and g2 not in used and len(b.faces[g2]) == len(nl)]
                if len(cands) != 1:
                    return None
                g2 = cands[0]
                ml = b.faces[g2]
                c = len(nl)
                ia, ib = nl.index(x), ml.index(mx)
                sa = 1 if nl[(ia + 1) % c] == y else (-1 if nl[(ia - 1) % c] == y else 0)
                sb = 1 if ml[(ib + 1) % c] == my else (-1 if ml[(ib - 1) % c] == my else 0)
                if not sa or not sb:
                    return None
                for j in range(c):
                    if not pair(nl[(ia + sa * j) % c], ml[(ib + sb * j) % c]):
                        return None
                done[nf] = g2
                used.add(g2)
                todo.append(nf)
    if len(done) != len(a.faces) or len(m) != len(a.uvs):
        return None     # faces joined at a corner only: not followed; such shells are left apart
    return m


def match(a, b, scale=False, tol=STACK_TOL, scale_max=SCALE_MAX, mirror=False):
    """Match of A onto B (Shape) when they are the same shape, else None. scale: sizes may differ by
    up to scale_max (the shape must still fit within tol after scaling). mirror: A flipped across U
    or V may match too (only when it does not match as it is)."""
    m = _match(a, b, scale, tol, scale_max)
    if m is not None or not mirror:
        return m
    best = None
    for axis in ("U", "V"):
        m = _match(a.flipped(axis), b, scale, tol, scale_max)
        if m is not None and (best is None or m.err < best.err):
            m.mirror = axis
            best = m
    return best


def _match(a, b, scale, tol, scale_max):
    """match() without the mirror."""
    if a.sig != b.sig or not a.faces:
        return None
    if scale:
        r = b.size / a.size
        if abs(r - 1.0) > scale_max + tol:
            return None
        if abs(a.w * r - b.w) > 2 * tol * b.size or abs(a.h * r - b.h) > 2 * tol * b.size:
            return None
    else:
        r = 1.0
        if abs(a.w - b.w) > 2 * tol * b.size or abs(a.h - b.h) > 2 * tol * b.size:
            return None
    # seed placements: A's biggest face on each face of B, scored by the boxes
    fa = a.seed()
    fl = a.faces[fa]
    n = len(fl)
    pts = [((a.pos[x][0] - a.cu) * r + b.cu, (a.pos[x][1] - a.cv) * r + b.cv) for x in fl]
    tries = []
    for fb, gl in enumerate(b.faces):
        if len(gl) != n:
            continue
        q = [b.pos[y] for y in gl]
        for step in (1, -1):
            for rot in range(n):
                d = 0.0
                for k in range(n):
                    qx, qy = q[(rot + step * k) % n]
                    d += (pts[k][0] - qx) ** 2 + (pts[k][1] - qy) ** 2
                tries.append((d, fb, rot, step))
    tries.sort(key=lambda t: t[0])
    best = None
    for _d, fb, rot, step in tries[:_SEEDS]:
        pairs = _walk(a, b, fa, fb, rot, step)
        if pairs is None:
            continue
        s, tu, tv, err = _fit(a, b, pairs, scale)
        if scale and abs(s - 1.0) > scale_max + tol:
            continue
        if err <= tol and (best is None or err < best.err):
            best = Match(pairs, s, tu, tv, err)
            if err < 1e-6:
                break
    return best


def in_place(m, a, b):
    """Farthest distance (UV units) between the paired UVs as they lie now (0: exactly stacked)."""
    return max(math.hypot(a.pos[x][0] - b.pos[y][0], a.pos[x][1] - b.pos[y][1]) for x, y in m.pairs.items())
