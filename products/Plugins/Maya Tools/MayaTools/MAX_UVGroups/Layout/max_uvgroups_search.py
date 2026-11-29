# MAX UV Groups - the MAX packer's search (needs numpy): scale search (bisection), mutations of
# the piece order (pieces sticking up into the ragged top go earlier), size tiers, Keep parts
# together, the kept results (up to 5). pack() is called by max_uvgroups_layout.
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

from max_uvgroups_raster import _Piece, _TIMEOUT, _one_pass, _piece_triangles, _pin_mask, _rotate_point, _tri_area, grid_params
from max_uvgroups_raster import _new_atlas, _place, _place_best_fit

# Stuck mutations: (failed tries since the last fit, step) - smaller steps once the big one keeps failing
STEPS = ((0, 1.012), (20, 1.005), (50, 1.0025))
POLISH_AFTER = 30     # failed mutations before a top polish (Colt 357: more often only cost time)
POLISH_TIME = 4.0     # seconds one top polish may take (at most 13% of the Time)
POLISH_BAND = 0.2     # top polish: pieces whose top edge is in the highest 20% of the used rows


class _Result(object):
    """Best packing of one grid: scale (cells per piece unit), order, placements, grid settings."""

    def __init__(self, scale, order, placed, grid, grow, margin):
        self.scale, self.order, self.placed = scale, order, placed
        self.grid, self.grow, self.margin = grid, grow, margin


def _search(ctx, grid, scale0, order0, deadline, label):
    """Scale search (bisection) with order0, then mutations (other orders slightly above the best
    scale) until `deadline`. scale0 = start scale (from a coarser grid) or None."""
    grow, margin = grid_params(grid, ctx.map_size, ctx.padding_px, ctx.margin_px)
    inner = grid - 2 * margin
    pin_mask = _pin_mask(ctx.core, ctx.clusters, ctx.pins, ctx.pos, grid, margin, grow)
    free_frac = 1.0 - pin_mask.mean() if pin_mask is not None else 1.0
    best = None

    def attempt(scale, order, step_label):
        ctx.passes += 1
        t0 = time.time()
        top, placed = _one_pass(ctx.pieces, scale, grid, margin, grow, ctx.rotations, order, pin_mask,
                                ctx.report_bar, step_label, deadline, ctx.together)
        if placed is _TIMEOUT:
            return _TIMEOUT
        ok = top is not None and placed is not None and top <= inner
        if _base.DEBUG:
            print("  %-34s grid %4d scale %9.3f top %s / %d  %s  %.2fs" % (
                step_label, grid, scale, top, inner, "fits" if ok else "-", time.time() - t0))
        last_top[0] = top
        if ok:
            ctx.pool.append(_Result(scale, list(order), placed, grid, grow, margin))
        return placed if ok else None

    last_top = [None]

    # 1) scale search
    scale = scale0 or math.sqrt(0.62 * free_frac * inner * inner / ctx.total_area)
    order = order0
    lo, hi = 0.0, None
    for step in range(14):
        if ctx.cancelled() or time.time() > deadline:
            break
        placed = attempt(scale, order, "%sScale search %d" % (label, step + 1))
        if placed is _TIMEOUT:        # cut by the clock: says nothing about the scale
            break
        if placed is not None:
            if best is None or scale > best.scale:
                best = _Result(scale, order, placed, grid, grow, margin)
            lo = scale
            if hi is None and scale0:
                # refining a rough result: jump by the free rows left at the top
                room = math.sqrt(inner / float(max(last_top[0] or inner, 1)))
                new = scale * min(1.08, max(1.01, room * 1.005))
            elif hi is None:
                new = scale * 1.15
            else:
                new = (lo + hi) / 2.0
        else:
            hi = scale
            new = (lo + hi) / 2.0 if lo > 0.0 else scale * (0.97 if scale0 else 0.85)
        if hi is not None and lo > 0.0 and (hi - lo) / hi < 0.004:
            break
        scale = new

    # size tiers: classes from the size the pieces get at the scale found, order kept by class
    if best is not None and ctx.tiered and ctx.tier is None:
        ctx.tier = _tiers(ctx, best.scale, grid)
        best.order = sorted(best.order, key=lambda i: ctx.tier[i])

    # 2) mutations: other orders, tried slightly bigger; the last part of the time looks for
    #    other layouts at the same size (choices for the 5 results) when there are not 5 yet.
    #    Stuck (no fit for a while): smaller steps, and from time to time a top polish.
    stuck = 0           # failed tries since the last fit
    since_polish = 0
    while best is not None and not ctx.cancelled() and time.time() < deadline:
        variant = time.time() > ctx.variant_time and len(_choices(ctx.pool)) < 5
        step = STEPS[0][1]
        for after, s in STEPS:
            if stuck >= after:
                step = s
        if not variant and not ctx.tiered and since_polish >= POLISH_AFTER:
            since_polish = 0
            res, tries = _polish(ctx, best, best.scale * step, pin_mask,
                                 min(deadline, time.time() + ctx.polish_time), label)
            ctx.passes += tries
            if res is not None:
                best = res
                ctx.pool.append(res)
                stuck = 0
            continue
        order = _mutate(ctx, best)
        # a variant is tried 1.5% smaller (3% less coverage): at the exact best size hardly any fits
        trial = best.scale * 0.985 if variant else best.scale * step
        placed = attempt(trial, order, "%s%s %d" % (label, "Variant" if variant else "Mutation", ctx.passes))
        if placed is _TIMEOUT:
            break
        if placed is not None and not variant:
            best = _Result(trial, order, placed, grid, grow, margin)
            stuck = 0
        elif not variant:
            stuck += 1
            since_polish += 1
    return best


def _polish(ctx, best, trial, pin_mask, deadline, label=""):
    """Top polish: the pieces of the ragged top (top edge in the highest POLISH_BAND of the used
    rows) are taken out; the rest is placed once at `trial`, then only the top pieces are tried
    again in many orders on copies of that grid (cheap: a few dozen pieces). A fit = the whole
    layout fits at `trial`. Returns (result or None, tries)."""
    grid, grow, margin = best.grid, best.grow, best.margin
    inner = grid - 2 * margin
    tops = {}
    for i, (k, y, x, (bh, bw)) in best.placed.items():
        tops[i] = y + (bh if k % 2 == 0 else bw)
    if not tops:
        return None, 0
    limit = max(tops.values()) - POLISH_BAND * inner
    band = [i for i in best.order if tops.get(i, 0) > limit]
    if len(band) < 2:
        return None, 0
    in_band = set(band)
    keep = [i for i in best.order if i not in in_band]
    t0 = time.time()
    atlas = _new_atlas(grid, margin, pin_mask)
    centres = {}
    top, placed = _place(atlas, ctx.pieces, trial, grow, ctx.rotations, keep, deadline, ctx.together, centres)
    if placed is None or placed is _TIMEOUT or top > inner:
        return None, 1
    pieces = ctx.pieces
    firsts = [sorted(band, key=lambda i: -pieces[i].area),
              sorted(band, key=lambda i: -pieces[i].h),
              sorted(band, key=lambda i: -pieces[i].w),
              sorted(band, key=lambda i: -max(pieces[i].w, pieces[i].h))]
    rnd = ctx.rnd
    tries = 1
    found = None
    lowest = 10 ** 9
    # 1) best fit (the piece that keeps the top lowest, step by step), unless Keep parts together
    if not ctx.together:
        top2, placed2, order2 = _place_best_fit(atlas.clone(), pieces, trial, grow, ctx.rotations, band,
                                                deadline, dict(placed))
        if top2 is not None:
            lowest = top2
        if placed2 is not None and placed2 is not _TIMEOUT and top2 <= inner:
            found = _Result(trial, keep + order2, placed2, grid, grow, margin)
    # 2) fixed orders: by size, then shuffles
    while found is None and time.time() < deadline:
        if tries - 1 < len(firsts):
            order = firsts[tries - 1]
        else:
            order = list(firsts[0])
            if rnd.random() < 0.5:
                rnd.shuffle(order)
            else:
                for _ in range(max(1, len(order) // 4)):
                    a = rnd.randrange(len(order))
                    b = min(len(order) - 1, a + rnd.randint(1, 3))
                    order[a], order[b] = order[b], order[a]
        tries += 1
        top2, placed2 = _place(atlas.clone(), pieces, trial, grow, ctx.rotations, order, deadline,
                               ctx.together, dict((k, list(v)) for k, v in centres.items()), dict(placed))
        if placed2 is _TIMEOUT:
            break
        if top2 is not None:
            lowest = min(lowest, top2)
        if placed2 is not None and top2 <= inner:
            found = _Result(trial, keep + order, placed2, grid, grow, margin)
            break
    if _base.DEBUG:
        print("  %-34s grid %4d scale %9.3f band %d pieces, rest top %d, %d tries, lowest top %d / %d  %s  %.2fs" % (
            label + "Top polish", grid, trial, len(band), top, tries, lowest, inner, "fits" if found else "-",
            time.time() - t0))
    return found, tries + 1


def _tiers(ctx, scale, grid):
    """Size class of every piece at this scale, by its area on the 2048 map in 8 x 8 px cells:
    0 large (> 512 cells, > 0.78% of the tile), 1 medium (16-512 cells), 2 small (4-16 cells),
    3 tiny (<= 4 cells, <= 0.0061% of the tile). As a share of the tile, so any map size."""
    out = {}
    for p in ctx.pieces:
        frac = p.area * scale * scale / float(grid * grid)
        cells = frac * (2048.0 * 2048.0) / 64.0
        out[p.index] = 0 if cells > 512 else 1 if cells > 16 else 2 if cells > 4 else 3
    return out


def _mutate(ctx, best):
    """Next order to try. Pieces that stick up into the highest 12% of the used rows (the ragged
    top) move earlier, by a random amount, so they go down while the floor is still low; 30% of
    the time a few neighbours are swapped too, to leave dead ends. With size tiers a piece never
    leaves its class."""
    rnd = ctx.rnd
    o = list(best.order)
    n = len(o)
    if n < 2:
        return o
    tier = ctx.tier if ctx.tiered else None
    tops = {}
    for i, (k, y, x, (bh, bw)) in best.placed.items():
        tops[i] = y + (bh if k % 2 == 0 else bw)
    if tops:
        band = max(tops.values()) - 0.12 * (best.grid - 2 * best.margin)
        first = {}
        if tier:
            for j, i in enumerate(o):
                first.setdefault(tier[i], j)
        peaks = [i for i, t in tops.items() if t >= band]
        for i in sorted(peaks, key=lambda i: -ctx.pieces[i].area):
            j = o.index(i)
            low = first.get(tier[i], 0) if tier else 0
            o.insert(max(low, j - rnd.randint(1, max(2, n // 3))), o.pop(j))
    if not tops or rnd.random() < 0.3:
        for _ in range(max(1, n // 16)):
            a = rnd.randrange(n)
            b = min(n - 1, a + rnd.randint(1, 4))
            if not tier or tier[o[a]] == tier[o[b]]:
                o[a], o[b] = o[b], o[a]
    return o


def _choices(pool, keep=5, within=0.95):
    """The best different results (coverage ~ (scale / grid)^2), at most `keep`, each within
    `within` of the best coverage. Same placements count once."""
    ranked = sorted(pool, key=lambda r: -(r.scale / r.grid) ** 2)
    out, seen = [], set()
    for r in ranked:
        if out and (r.scale / r.grid) ** 2 < within * (out[0].scale / out[0].grid) ** 2:
            break
        key = (r.grid, tuple(sorted((i, v[0], v[1], v[2]) for i, v in r.placed.items())))
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
        if len(out) >= keep:
            break
    return out


ROUGH_GRID = 512      # finer grids are searched on this one first


ROUGH_SHARE = 0.4     # share of the time for that rough search


VARIANT_SHARE = 0.15  # last share of the time: other layouts near the best size (the 5 results)


TOGETHER = 4.0        # Keep parts together 100% = this many cells of height per cell of distance


def pack(clusters, pos, pre, angles, rotate=True, padding_px=8, margin_px=8, map_size=2048,
         budget=30.0, pins=(), bar=None, grid=None, seed=1, tiers=False, together=0.0):
    """Returns (newpos {(mesh, uv): (u, v)}, report) or ({}, report with "error").
    grid = cells across the tile (core.auto_grid). Above 512 the search runs first on a 512 grid (fast),
    then the best order / scale is refined on the full grid.
    tiers: size tiers (large, medium, small, tiny keep that order, see _tiers).
    together: Keep parts together, 0-1 (pieces of one mesh are pulled near each other).
    report["choices"]: up to 5 results [{"coverage", "newpos"}], the best first (newpos)."""
    # local import (the shells file, as 'core': helpers of the shells)
    import max_uvgroups_shells as core

    start = time.time()
    deadline = start + max(1.0, budget)
    if grid is None:
        grid = 1024 if map_size >= 1024 else int(map_size)
    grid = int(grid)
    rotations = (0, 1, 2, 3) if rotate else (0,)
    pins = set(pins or ())

    # pieces in piece space
    pieces = []
    for c, shells in enumerate(clusters):
        p = _Piece()
        p.index = c
        uniq = core._unique_shells(shells, pos)
        keys = [(s.mesh, uv) for s in uniq for uv in s.uvs]
        p.centre = (sum(pos[k][0] for k in keys) / len(keys), sum(pos[k][1] for k in keys) / len(keys))
        p.pre = pre[c]
        p.angle = angles[c] if rotate else 0.0
        p.tris = _piece_triangles(uniq, pos, p.centre, p.pre, p.angle)
        xs = [q[0] for t in p.tris for q in t]
        ys = [q[1] for t in p.tris for q in t]
        p.minx, p.miny = min(xs), min(ys)
        p.w, p.h = max(xs) - p.minx, max(ys) - p.miny
        p.area = sum(_tri_area(t) for t in p.tris)
        p.uv_area = sum(core._poly_area(s, pos) for s in uniq)
        # 180 / 270 degrees only help pieces with dents (a box looks the same turned over)
        p.concave = p.area < 0.8 * max(p.w * p.h, 1e-12)
        # part = mesh of the biggest shell (Keep parts together)
        p.part = max(uniq, key=lambda s: len(s.faces)).mesh if uniq else None
        pieces.append(p)

    movable = [p.index for p in pieces if p.index not in pins]
    if not movable:
        return {}, {"error": "Every piece is pinned, nothing to pack."}
    total_area = sum(pieces[i].area for i in movable)
    if total_area <= 0:
        return {}, {"error": "The pieces have no UV area."}

    def orders():
        """Piece orders: big first, then variations (the 'mutations')."""
        yield sorted(movable, key=lambda i: -pieces[i].area)
        yield sorted(movable, key=lambda i: -max(pieces[i].w, pieces[i].h))
        yield sorted(movable, key=lambda i: -pieces[i].h)
        rnd = random.Random(seed)
        base = sorted(movable, key=lambda i: -pieces[i].area)
        while True:
            o = list(base)
            for _ in range(max(1, len(o) // 8)):
                a = rnd.randrange(len(o))
                b = min(len(o) - 1, a + rnd.randint(1, 4))
                o[a], o[b] = o[b], o[a]
            yield o

    ctx = _Piece()
    ctx.core, ctx.clusters, ctx.pos, ctx.pins = core, clusters, pos, pins
    ctx.pieces, ctx.rotations, ctx.total_area = pieces, rotations, total_area
    ctx.map_size, ctx.padding_px, ctx.margin_px = map_size, padding_px, margin_px
    ctx.passes = 0
    ctx.order_gen = orders()
    ctx.rnd = random.Random(seed)
    ctx.pool = []
    ctx.tiered, ctx.tier = bool(tiers), None
    ctx.together = max(0.0, float(together)) * TOGETHER
    ctx.variant_time = start + budget * (1.0 - VARIANT_SHARE)
    ctx.polish_time = max(1.0, min(POLISH_TIME, budget * 0.13))

    def report_bar(done, n, label):
        if bar is not None:
            bar.update(min(0.99, (time.time() - start) / max(budget, 0.001)),
                       "%s - placing %d / %d pieces" % (label, done, n))

    def cancelled():
        return bar is not None and bar.cancelled()

    ctx.report_bar, ctx.cancelled = report_bar, cancelled

    first = next(ctx.order_gen)
    coarse = min(grid, ROUGH_GRID)
    if coarse < grid:
        rough = _search(ctx, coarse, None, first, start + budget * ROUGH_SHARE, "Rough grid - ")
        best = None
        if rough is not None and not cancelled():
            best = _search(ctx, grid, rough.scale * grid / float(coarse), rough.order, deadline, "Fine grid - ")
        # keep the fine result only when it really is bigger (coverage ~ (scale / grid)^2)
        if best is None or (rough is not None and best.scale / best.grid < rough.scale / rough.grid):
            best = rough
    else:
        best = _search(ctx, grid, None, first, deadline, "")

    if best is None:
        return {}, {"error": "Could not fit the pieces (time ran out or a piece is bigger than the tile).",
                    "passes": ctx.passes}

    def to_uv(res):
        """Placements of a result -> new UV of every UV (pins stay), and its coverage."""
        scale, g, grow, margin = res.scale, res.grid, res.grow, res.margin
        newpos = {}
        for c in pins:
            for s in clusters[c]:
                for uv in s.uvs:
                    newpos[(s.mesh, uv)] = pos[(s.mesh, uv)]
        for i, (k, y, x, (bh, bw)) in res.placed.items():
            p = pieces[i]
            kc, ks = math.cos(p.angle) * p.pre, math.sin(p.angle) * p.pre
            cx, cy = p.centre
            for s in clusters[i]:
                for uv in s.uvs:
                    u, v = pos[(s.mesh, uv)]
                    u -= cx
                    v -= cy
                    px = (u * kc - v * ks - p.minx) * scale + grow
                    py = (u * ks + v * kc - p.miny) * scale + grow
                    rx, ry = _rotate_point(px, py, k, bw, bh)
                    newpos[(s.mesh, uv)] = ((rx + x + margin) / g, (ry + y + margin) / g)
        area = sum(pieces[i].area for i in res.placed) * scale * scale / (g * g)
        area += sum(pieces[c].uv_area for c in pins)
        return newpos, area

    # the best result first, then up to 4 other layouts of nearly the same size
    picks = [best] + [r for r in _choices(ctx.pool) if r is not best and r.placed is not best.placed][:4]
    choices = []
    for r in picks:
        newpos_r, area_r = to_uv(r)
        choices.append({"coverage": area_r, "newpos": newpos_r, "grid": r.grid})
    if _base.DEBUG:
        print("  choices: " + ", ".join("%.1f%%" % (c["coverage"] * 100) for c in choices))
    return choices[0]["newpos"], {"coverage": choices[0]["coverage"], "passes": ctx.passes, "grid": best.grid,
                                  "fine": best.grid == grid, "pins": len(pins), "hulls": [],
                                  "cancelled": cancelled(), "choices": choices,
                                  "tiers": _tier_counts(ctx) if tiers else None}


def _tier_counts(ctx):
    """'large 15, medium 124, small 99, tiny 57' for the report."""
    if not ctx.tier:
        return None
    names = ("large", "medium", "small", "tiny")
    return ", ".join("%s %d" % (names[t], sum(1 for v in ctx.tier.values() if v == t)) for t in range(4))
