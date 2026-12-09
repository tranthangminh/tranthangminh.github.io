# UV Max Power - Unwrap tab, Keep Straight. The relax solver of Straighten Locked: ARAP (as rigid as
# possible) with the straight lines built into the unknowns, so relaxing and keeping straight happen in
# ONE solve. Pure Python (no Maya, no numpy): Python 2 (Maya 2018) and 3.
# Part of the UVMaxPower package (MAX_Collections/UVMaxPower).
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put MAX_Collections on sys.path
    # (UVMaxPower is a package there), then load the whole tool and open it (UVMaxPowerLib.mel).
    # Imported as a module: skipped.
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections"
    if _root not in _sys.path:
        _sys.path.append(_root)
    _mel.eval('source "' + _root + '/UVMaxPower/UVMaxPowerLib.mel"')

import math

# ARAP (Liu et al. 2008, local / global): every triangle wants its 3D shape, only turned.
#   local:  the best turn of each triangle from where its UVs are now,
#   global: the UVs that fit all those turned triangles best (a linear system, the same matrix every
#           round: cotangent weights of the 3D triangles).
# Straight lines: all points of a U line share ONE v unknown, all points of a V line ONE u unknown (a
# joint is in both), so every solve gives straight lines and moves them freely: lines shift, points
# slide along them. Pinned UVs keep their place (large weight). The u and v systems are solved apart
# (conjugate gradients, warm started).
ITERATIONS = 40       # most local / global rounds
SETTLED = 2e-4        # ... stop once no point moved more than this (part of the shell's size) in a round
CG_STEPS = 200        # most conjugate gradient steps per solve
CG_TOL = 1e-7         # stop when the residual (squared, relative) is below this (each round is warm started)


def _frames(tris, pos3, flip):
    """Per triangle: (i, j, k) indices, its 3D shape laid flat [(x, y)] * 3, half-cotangent weights of
    its edges (ij, jk, ki). flip: the UVs are mirrored against the 3D order (frames mirrored too)."""
    out = []
    for i, j, k in tris:
        p0, p1, p2 = pos3[i], pos3[j], pos3[k]
        e1 = [p1[n] - p0[n] for n in range(3)]
        e2 = [p2[n] - p0[n] for n in range(3)]
        l1 = math.sqrt(sum(c * c for c in e1))
        cx = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
        area2 = math.sqrt(sum(c * c for c in cx))
        if l1 < 1e-12 or area2 < 1e-12 * max(l1 * l1, 1e-24):
            continue
        x = [(0.0, 0.0), (l1, 0.0), (sum(e1[n] * e2[n] for n in range(3)) / l1, area2 / l1 * (-1.0 if flip else 1.0))]

        def cot(a, b, c):
            # cotangent of the angle at a
            u = (b[0] - a[0], b[1] - a[1])
            v = (c[0] - a[0], c[1] - a[1])
            cr = abs(u[0] * v[1] - u[1] * v[0])
            return (u[0] * v[0] + u[1] * v[1]) / cr if cr > 1e-18 else 0.0
        # weight of an edge: half the cotangent of the angle opposite it, kept positive
        w_ij = max(0.5 * cot(x[2], x[0], x[1]), 1e-3)
        w_jk = max(0.5 * cot(x[0], x[1], x[2]), 1e-3)
        w_ki = max(0.5 * cot(x[1], x[2], x[0]), 1e-3)
        out.append(((i, j, k), x, (w_ij, w_jk, w_ki)))
    return out


def _vars(n, groups):
    """Unknown index of each point: points of one group (or of groups sharing a point) share one."""
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for g in groups:
        g = list(g)
        for p in g[1:]:
            ra, rb = find(g[0]), find(p)
            if ra != rb:
                parent[rb] = ra
    roots, var = {}, []
    for p in range(n):
        var.append(roots.setdefault(find(p), len(roots)))
    return var, len(roots)


def _matrix(frames, var, nvar):
    """The global matrix in the merged unknowns, as rows [(col, value)] and its diagonal."""
    rows = [dict() for _ in range(nvar)]
    for (i, j, k), _x, ws in frames:
        for (a, b), w in zip(((i, j), (j, k), (k, i)), ws):
            va, vb = var[a], var[b]
            if va == vb:
                continue
            rows[va][va] = rows[va].get(va, 0.0) + w
            rows[vb][vb] = rows[vb].get(vb, 0.0) + w
            rows[va][vb] = rows[va].get(vb, 0.0) - w
            rows[vb][va] = rows[vb].get(va, 0.0) - w
    return rows


def _cg(rows, diag, b, x, steps, tol):
    """Solve A x = b (A symmetric positive definite, given as rows of (col, value)); x is the start."""
    n = len(b)

    def mul(v):
        return [sum([a * v[c] for c, a in row]) for row in rows]
    ax = mul(x)
    r = [b[i] - ax[i] for i in range(n)]
    z = [r[i] / diag[i] for i in range(n)]
    p = list(z)
    rz = sum(r[i] * z[i] for i in range(n))
    bb = sum(v * v for v in b) or 1.0
    for _s in range(steps):
        if sum(v * v for v in r) / bb < tol:
            break
        ap = mul(p)
        pap = sum(p[i] * ap[i] for i in range(n))
        if pap <= 0:
            break
        a = rz / pap
        for i in range(n):
            x[i] += a * p[i]
            r[i] -= a * ap[i]
        z = [r[i] / diag[i] for i in range(n)]
        rz_new = sum(r[i] * z[i] for i in range(n))
        beta = rz_new / rz if rz else 0.0
        rz = rz_new
        p = [z[i] + beta * p[i] for i in range(n)]
    return x


def arap(tris, pos3, uv, u_lines, v_lines, pinned=(), iterations=ITERATIONS):
    """Relax a UV shell keeping its lines straight.
    tris: [(i, j, k)] point indices; pos3: [(x, y, z)] 3D position of each point; uv: [(u, v)] start
    (a free unfold works best); u_lines: lists of points sharing one v (lines along U); v_lines: lists
    sharing one u; pinned: points that keep their place. Returns [(u, v)]."""
    n = len(uv)
    sa = 0.0
    for i, j, k in tris:
        sa += (uv[j][0] - uv[i][0]) * (uv[k][1] - uv[i][1]) - (uv[k][0] - uv[i][0]) * (uv[j][1] - uv[i][1])
    frames = _frames(tris, pos3, sa < 0)
    if not frames:
        return list(uv)
    out = [list(p) for p in uv]
    pinned = set(pinned)
    systems = []
    for c, groups in ((0, v_lines), (1, u_lines)):       # u: V lines share u; v: U lines share v
        var, nvar = _vars(n, groups)
        rows = _matrix(frames, var, nvar)
        members = [0] * nvar
        for p in range(n):
            members[var[p]] += 1
        mean = sum(sum(abs(v) for v in r.values()) for r in rows) / max(1, nvar) or 1.0
        eps = 1e-7 * mean                                # keeps the system solvable (shell's place)
        heavy = [False] * nvar
        for p in pinned:
            heavy[var[p]] = True
        reg = [(1e6 * mean if heavy[q] else eps * members[q]) for q in range(nvar)]
        for q in range(nvar):
            rows[q][q] = rows[q].get(q, 0.0) + reg[q]
        rows = [sorted(r.items()) for r in rows]
        diag = [dict(r).get(q, 1.0) for q, r in enumerate(rows)]
        systems.append((c, var, nvar, rows, diag, reg))
    # start: each line on the mean of its points
    for c, var, nvar, _rows, _diag, _reg in systems:
        acc, cnt = [0.0] * nvar, [0] * nvar
        for p in range(n):
            acc[var[p]] += out[p][c]
            cnt[var[p]] += 1
        for p in range(n):
            out[p][c] = acc[var[p]] / cnt[var[p]]
    keep = [list(p) for p in uv]
    size = max(max(p[0] for p in uv) - min(p[0] for p in uv), max(p[1] for p in uv) - min(p[1] for p in uv), 1e-12)
    for it in range(iterations):
        last = [tuple(p) for p in out]
        # local: best turn per triangle
        turns = []
        for (i, j, k), x, ws in frames:
            s00 = s01 = s10 = s11 = 0.0
            for (a, b, xa, xb), w in zip(((i, j, x[0], x[1]), (j, k, x[1], x[2]), (k, i, x[2], x[0])), ws):
                du, dv = out[a][0] - out[b][0], out[a][1] - out[b][1]
                dx, dy = xa[0] - xb[0], xa[1] - xb[1]
                s00 += w * du * dx
                s01 += w * du * dy
                s10 += w * dv * dx
                s11 += w * dv * dy
            t = math.atan2(s10 - s01, s00 + s11)
            turns.append((math.cos(t), math.sin(t)))
        # global: both systems
        for c, var, nvar, rows, diag, reg in systems:
            b = [0.0] * nvar
            for ((i, j, k), x, ws), (co, si) in zip(frames, turns):
                for (a, bb, xa, xb), w in zip(((i, j, x[0], x[1]), (j, k, x[1], x[2]), (k, i, x[2], x[0])), ws):
                    dx, dy = xa[0] - xb[0], xa[1] - xb[1]
                    d = (co * dx - si * dy) if c == 0 else (si * dx + co * dy)
                    b[var[a]] += w * d
                    b[var[bb]] -= w * d
            # regularisation / pins pull towards the start place (a pinned point: exactly there)
            start = [0.0] * nvar
            cnt = [0] * nvar
            for p in range(n):
                start[var[p]] += (keep[p][c] if p in pinned else out[p][c])
                cnt[var[p]] += 1
            for q in range(nvar):
                b[q] += reg[q] * start[q] / cnt[q]
            x0 = [0.0] * nvar
            for p in range(n):
                x0[var[p]] = out[p][c]
            sol = _cg(rows, diag, b, x0, CG_STEPS, CG_TOL)
            for p in range(n):
                out[p][c] = sol[var[p]]
        moved = max(max(abs(out[p][0] - last[p][0]), abs(out[p][1] - last[p][1])) for p in range(n))
        if it >= 4 and moved < SETTLED * size:
            break
    return [tuple(p) for p in out]
