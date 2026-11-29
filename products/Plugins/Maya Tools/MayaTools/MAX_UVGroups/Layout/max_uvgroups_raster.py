# MAX UV Groups - the grid of the MAX packer (needs numpy, Maya 2022+): pieces drawn into cells
# (_raster), the occupancy grid (_Atlas: lowest free spot, or the spot near the piece's part), one
# packing pass (_one_pass), pins drawn into the grid. The search is in max_uvgroups_search, the
# final exact slide in max_uvgroups_tighten.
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


# ---------------------------------------------------------------- rasterising
def _raster(tris, grow):
    """Boolean mask of triangles given in cell coordinates (already shifted to start near 0).
    Conservative: cell centres inside, plus every cell an edge or a corner passes through,
    then grown by `grow` cells (8-neighbourhood, square) so neighbours keep the padding.
    All triangles at once (numpy): one cell list per triangle's box, one sample list per edge."""
    t = np.asarray(tris, dtype=float).reshape(-1, 3, 2)
    mx = int(math.ceil(t[:, :, 0].max())) + 1
    my = int(math.ceil(t[:, :, 1].max())) + 1
    mask = np.zeros((my + 2 * grow + 1, mx + 2 * grow + 1), dtype=bool)
    off = grow
    x0, y0, x1, y1, x2, y2 = t[:, 0, 0], t[:, 0, 1], t[:, 1, 0], t[:, 1, 1], t[:, 2, 0], t[:, 2, 1]
    bx0 = np.floor(t[:, :, 0].min(axis=1)).astype(int)
    bx1 = np.floor(t[:, :, 0].max(axis=1)).astype(int)
    by0 = np.floor(t[:, :, 1].min(axis=1)).astype(int)
    by1 = np.floor(t[:, :, 1].max(axis=1)).astype(int)
    # centres inside (edge functions, either winding), for triangles wider than one cell
    idx = np.nonzero((bx1 > bx0) | (by1 > by0))[0]
    if len(idx):
        w = (bx1 - bx0 + 1)[idx]
        c = w * (by1 - by0 + 1)[idx]
        tri = np.repeat(idx, c)
        k = np.arange(int(c.sum())) - np.repeat(np.cumsum(c) - c, c)
        ww = np.repeat(w, c)
        cx = bx0[tri] + k % ww
        cy = by0[tri] + k // ww
        gx = cx + 0.5
        gy = cy + 0.5
        X0, Y0, X1, Y1, X2, Y2 = x0[tri], y0[tri], x1[tri], y1[tri], x2[tri], y2[tri]
        e0 = (X1 - X0) * (gy - Y0) - (Y1 - Y0) * (gx - X0)
        e1 = (X2 - X1) * (gy - Y1) - (Y2 - Y1) * (gx - X1)
        e2 = (X0 - X2) * (gy - Y2) - (Y0 - Y2) * (gx - X2)
        inside = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
        mask[cy[inside] + off, cx[inside] + off] = True
    # edges (and corners): sample every quarter cell, like np.linspace(0, 1, n) per edge
    ax = np.concatenate([x0, x1, x2])
    ay = np.concatenate([y0, y1, y2])
    dx = np.concatenate([x1, x2, x0]) - ax
    dy = np.concatenate([y1, y2, y0]) - ay
    n = (np.maximum(np.abs(dx), np.abs(dy)) * 4).astype(int) + 2
    edge = np.repeat(np.arange(len(n)), n)
    j = np.arange(int(n.sum())) - np.repeat(np.cumsum(n) - n, n)
    last = n[edge] - 1
    s = j * (1.0 / last)
    s[j == last] = 1.0
    px = np.floor(ax[edge] + dx[edge] * s).astype(int) + off
    py = np.floor(ay[edge] + dy[edge] * s).astype(int) + off
    mask[py, px] = True
    if grow > 0:
        mask = _dilate(mask, grow)
    return mask


def _dilate(mask, r):
    """Square dilation by r cells: rows first, then columns (corners included, so two pieces
    that sit diagonally also keep the full padding)."""
    out = mask.copy()
    for _ in range(r):
        grown = out.copy()
        grown[:, 1:] |= out[:, :-1]
        grown[:, :-1] |= out[:, 1:]
        out = grown
    for _ in range(r):
        grown = out.copy()
        grown[1:, :] |= out[:-1, :]
        grown[:-1, :] |= out[1:, :]
        out = grown
    return out


def _rotate_point(x, y, k, w, h):
    """Where point (x, y) of a w x h mask goes when the mask is turned by np.rot90(mask, k)."""
    k %= 4
    if k == 0:
        return x, y
    if k == 1:
        return y, w - x
    if k == 2:
        return w - x, h - y
    return h - y, x


def _runs(mask):
    """Horizontal runs of a mask as 3 arrays (row, start, end exclusive), longest first (they
    reject the most candidate spots early)."""
    h, w = mask.shape
    padded = np.zeros((h, w + 2), dtype=np.int8)
    padded[:, 1:-1] = mask
    d = np.diff(padded, axis=1)
    starts = np.argwhere(d == 1)
    ends = np.argwhere(d == -1)
    rows = starts[:, 0]
    a = starts[:, 1]
    b = ends[:, 1]
    order = np.argsort(a - b)
    return rows[order], a[order], b[order]


# ---------------------------------------------------------------- placing
class _Atlas(object):
    def __init__(self, width, height, inner):
        self.w = width
        self.h = height
        self.inner = inner           # rows that really belong to the tile
        self.occ = np.zeros((height, width), dtype=bool)
        self.top = 0                 # highest used row (exclusive)
        # row prefix sums and integral image of occ, kept up to date by put() (only the rows a
        # piece touches are summed again, the rows above get the difference added)
        self.pre = np.zeros((height, width + 1), dtype=np.int32)
        self.ii = np.zeros((height + 1, width + 1), dtype=np.int32)

    def clone(self):
        """Copy to try other pieces on top of what is placed (top polish)."""
        other = _Atlas.__new__(_Atlas)
        other.w, other.h, other.inner, other.top = self.w, self.h, self.inner, self.top
        other.occ, other.pre, other.ii = self.occ.copy(), self.pre.copy(), self.ii.copy()
        return other

    def rebuild(self):
        """Prefix sums of the whole grid (after cells were set directly, e.g. pins)."""
        np.cumsum(self.occ, axis=1, out=self.pre[:, 1:])
        np.cumsum(self.pre, axis=0, out=self.ii[1:, :])

    def integral(self, reach=1):
        """Integral image + per-row prefix sums of the used rows (views). Rows above self.top are
        empty; 'reach' of them are included so tall masks can test spots near the top."""
        rows = min(self.h, self.top + reach)
        return self.ii[:rows + 1], self.pre[:rows], rows

    def find(self, mask, runs, ii, pre, rows):
        """Lowest (then leftmost) free spot for `mask`: (y, x) or None.
        runs = (row, start, end) of the mask's horizontal runs (_runs). A spot is free when no run
        covers a used cell; that is tested for all candidate spots at once with the row prefix sums."""
        mh, mw = mask.shape
        if mw > self.w:
            return None
        # every spot at or above the current top is free: the answer is never higher than self.top
        ylim = min(self.top, self.h - mh)
        if ylim < 0:
            return None
        if self.top == 0:
            return (0, 0)
        ny = min(ylim + 1, rows - mh + 1)
        nx = self.w - mw + 1
        if ny <= 0:
            return (ylim, 0)
        # occupied cells inside the mask's bounding box, for every spot (integral image)
        cnt = (ii[mh:mh + ny, mw:mw + nx] - ii[0:ny, mw:mw + nx]
               - ii[mh:mh + ny, 0:nx] + ii[0:ny, 0:nx])
        holes = mh * mw - int(mask.sum())
        free_rows = np.nonzero((cnt == 0).any(axis=1))[0]
        y_free = int(free_rows[0]) if len(free_rows) else ny
        # spots lower than the first fully free box can only fit through the mask's holes
        if holes > 0 and y_free > 0:
            cand = np.argwhere(cnt[:y_free] <= holes)
            if len(cand):
                ys = cand[:, 0]
                xs = cand[:, 1]
                rr, ra, rb = runs
                for j in range(len(rr)):
                    row = ys + rr[j]
                    keep = (pre[row, xs + rb[j]] - pre[row, xs + ra[j]]) == 0
                    ys = ys[keep]
                    xs = xs[keep]
                    if not len(ys):
                        break
                if len(ys):
                    return int(ys[0]), int(xs[0])   # argwhere order = lowest row, then leftmost
        if len(free_rows):
            return y_free, int(np.nonzero(cnt[y_free] == 0)[0][0])
        return ylim, 0

    def find_near(self, mask, runs, ii, pre, rows, target, weight):
        """Keep parts together: among ALL free spots, the one with the lowest
        (top row of the mask) + weight * (distance of its centre to `target`), in cells.
        Returns ((y, x), score) or (None, None)."""
        mh, mw = mask.shape
        if mw > self.w:
            return None, None
        ylim = min(self.top, self.h - mh)
        if ylim < 0:
            return None, None
        ny = min(ylim + 1, rows - mh + 1)
        nx = self.w - mw + 1
        if ny <= 0 or self.top == 0:
            ys = np.arange(max(ylim, 0), max(ylim, 0) + 1)
            gy, gx = np.meshgrid(ys, np.arange(nx), indexing="ij")
            ys, xs = gy.ravel(), gx.ravel()
        else:
            cnt = (ii[mh:mh + ny, mw:mw + nx] - ii[0:ny, mw:mw + nx]
                   - ii[mh:mh + ny, 0:nx] + ii[0:ny, 0:nx])
            free = np.argwhere(cnt == 0)
            ys, xs = free[:, 0], free[:, 1]
            holes = mh * mw - int(mask.sum())
            if holes > 0:
                cand = np.argwhere((cnt > 0) & (cnt <= holes))
                hy, hx = cand[:, 0], cand[:, 1]
                rr, ra, rb = runs
                for j in range(len(rr)):
                    if not len(hy):
                        break
                    row = hy + rr[j]
                    keep = (pre[row, hx + rb[j]] - pre[row, hx + ra[j]]) == 0
                    hy, hx = hy[keep], hx[keep]
                ys = np.concatenate([ys, hy])
                xs = np.concatenate([xs, hx])
            if ylim >= ny:          # the row right on top of everything is free too
                ys = np.concatenate([ys, np.full(nx, ylim)])
                xs = np.concatenate([xs, np.arange(nx)])
        if not len(ys):
            return None, None
        tx, ty = target
        score = (ys + mh) + weight * np.hypot(xs + mw * 0.5 - tx, ys + mh * 0.5 - ty)
        k = int(np.argmin(score))
        return (int(ys[k]), int(xs[k])), float(score[k])

    def put(self, mask, y, x):
        mh, mw = mask.shape
        self.occ[y:y + mh, x:x + mw] |= mask
        self.top = max(self.top, y + mh)
        new = np.zeros((mh, self.w + 1), dtype=np.int32)
        np.cumsum(self.occ[y:y + mh], axis=1, out=new[:, 1:])
        change = np.cumsum(new - self.pre[y:y + mh], axis=0)
        self.pre[y:y + mh] = new
        self.ii[y + 1:y + mh + 1] += change
        self.ii[y + mh + 1:] += change[-1]


# ---------------------------------------------------------------- pack
def _piece_triangles(shells, pos, centre, pre, angle):
    """Triangles of the (unique) shells in piece space: centred, pre-scaled, pre-rotated."""
    cx, cy = centre
    kc, ks = math.cos(angle) * pre, math.sin(angle) * pre
    tris = []
    for s in shells:
        for _face, uvs in s.faces:
            pts = []
            for uv in uvs:
                u, v = pos[(s.mesh, uv)]
                u -= cx
                v -= cy
                pts.append((u * kc - v * ks, u * ks + v * kc))
            for i in range(1, len(pts) - 1):
                tris.append((pts[0], pts[i], pts[i + 1]))
    return tris


class _Piece(object):
    pass


def _mask_of(p, scale, grow):
    """The piece drawn at this scale (grown by the padding), kept on the piece: the search tries
    many orders at the same scale, and drawing was over half the time of a pass. The last few
    scales are kept."""
    cache = getattr(p, "masks", None)
    if cache is None:
        cache = p.masks = {}
    key = (scale, grow)
    shape = cache.get(key)
    if shape is None:
        tris = [((a[0] * scale - p.minx * scale, a[1] * scale - p.miny * scale),
                 (b[0] * scale - p.minx * scale, b[1] * scale - p.miny * scale),
                 (c[0] * scale - p.minx * scale, c[1] * scale - p.miny * scale)) for a, b, c in p.tris]
        if len(cache) >= 4:
            cache.clear()
        shape = cache[key] = {"base": _raster(tris, grow), "turned": {}}
    return shape


def _turned(shape, k):
    """(mask turned by k * 90 degrees, its horizontal runs), kept with the shape."""
    got = shape["turned"].get(k)
    if got is None:
        mask = np.rot90(shape["base"], k) if k else shape["base"]
        got = shape["turned"][k] = (mask, _runs(mask))
    return got


_TIMEOUT = "timeout"


def _new_atlas(grid, margin, pin_mask):
    """Empty grid of the tile (twice as tall: a pass may go over, then the scale is too big),
    with the pins drawn in."""
    inner = grid - 2 * margin
    atlas = _Atlas(inner, inner * 2, inner)
    if pin_mask is not None:
        atlas.occ[:inner] |= pin_mask
        rows = np.nonzero(pin_mask.any(axis=1))[0]
        atlas.top = int(rows[-1]) + 1 if len(rows) else 0
        atlas.rebuild()
    return atlas


def _one_pass(pieces, scale, grid, margin, grow, rotations, order, pin_mask, bar, label, deadline,
              together=0.0):
    """Pack every piece at `scale` (cells per piece unit). Returns (top row used, placements),
    (None, None) when a piece does not fit, or (None, _TIMEOUT) when time ran out.
    together > 0 (Keep parts together): a piece whose part (mesh) already has pieces down is put
    at the free spot that best trades height against the distance to them (Atlas.find_near)."""
    atlas = _new_atlas(grid, margin, pin_mask)
    return _place(atlas, pieces, scale, grow, rotations, order, deadline, together, bar=bar, label=label)


def _place_best_fit(atlas, pieces, scale, grow, rotations, items, deadline, placements):
    """Best fit (top polish): at each step, of the pieces left, put the one whose lowest spot gives
    the lowest top edge (bigger piece on a tie). Fills the last rows better than any fixed order.
    Returns (top, placements, order) like _place, plus the order it chose."""
    left = list(items)
    order = []
    while left:
        if time.time() > deadline:
            return None, _TIMEOUT, order
        reach = max(max(_mask_of(pieces[i], scale, grow)["base"].shape) for i in left) + 1
        ii, prefix, rows = atlas.integral(reach)
        best = None
        for i in left:
            p = pieces[i]
            shape = _mask_of(p, scale, grow)
            for k in (rotations if p.concave else rotations[:2]):
                mask, runs = _turned(shape, k)
                spot = atlas.find(mask, runs, ii, prefix, rows)
                if spot is None:
                    continue
                score = (spot[0] + mask.shape[0], -p.area, spot[1])
                if best is None or score < best[0]:
                    best = (score, i, k, spot[0], spot[1], mask, shape["base"].shape)
        if best is None:
            return None, None, order
        _score, i, k, y, x, mask, base_shape = best
        atlas.put(mask, y, x)
        if atlas.top > atlas.inner:
            return atlas.top, None, order
        placements[i] = (k, y, x, base_shape)
        left.remove(i)
        order.append(i)
    return atlas.top, placements, order


def _place(atlas, pieces, scale, grow, rotations, order, deadline, together=0.0, centres=None,
           placements=None, bar=None, label=""):
    """Put the pieces of `order` into `atlas` (it may already hold pieces: centres / placements of
    those). Same returns as _one_pass."""
    placements = {} if placements is None else placements
    centres = {} if centres is None else centres    # part -> [cells, sum x, sum y] placed so far
    n = len(order)
    for count, i in enumerate(order):
        if time.time() > deadline:
            return None, _TIMEOUT
        p = pieces[i]
        shape = _mask_of(p, scale, grow)
        base = shape["base"]
        ii, prefix, rows = atlas.integral(max(base.shape) + 1)
        part = getattr(p, "part", None)
        near = centres.get(part) if together > 0 else None
        best = None
        for k in (rotations if p.concave else rotations[:2]):
            mask, runs = _turned(shape, k)
            if near is not None:
                spot, value = atlas.find_near(mask, runs, ii, prefix, rows,
                                              (near[1] / near[0], near[2] / near[0]), together)
                if spot is None:
                    continue
                score = (value, 0)
            else:
                spot = atlas.find(mask, runs, ii, prefix, rows)
                if spot is None:
                    continue
                score = (spot[0] + mask.shape[0], spot[1])
            y, x = spot
            if best is None or score < best[0]:
                best = (score, k, y, x, mask)
        if best is None:
            return None, None
        _score, k, y, x, mask = best
        atlas.put(mask, y, x)
        if atlas.top > atlas.inner:
            return atlas.top, None          # over the tile already: this scale is too big
        placements[i] = (k, y, x, base.shape)
        if together > 0:
            w = float(mask.sum())
            c = centres.setdefault(part, [0.0, 0.0, 0.0])
            c[0] += w
            c[1] += w * (x + mask.shape[1] * 0.5)
            c[2] += w * (y + mask.shape[0] * 0.5)
        if bar is not None and (count % 16 == 0 or count == n - 1):
            bar(count + 1, n, label)
    return atlas.top, placements


def grid_params(grid, map_size, padding_px, margin_px):
    """(grow, margin) in cells. grow = cells each mask is grown by (half the padding, rounded up);
    the masks already carry 'grow' cells of padding on every side, so the border needs less."""
    # 1% slack: auto_grid rounds the grid to whole cells, so 6 px / 2.9985 px cells is 2 cells
    cell_px = float(map_size) / grid
    grow = max(1, int(math.ceil(padding_px / cell_px / 2.0 * 0.99)))
    margin = max(0, int(math.ceil(margin_px / cell_px * 0.99)) - grow)
    return grow, margin


def _pin_mask(core, clusters, pins, pos, grid, margin, grow):
    """Pinned pieces drawn where they are, in tile cells (None without pins)."""
    if not pins:
        return None
    inner = grid - 2 * margin
    pin_mask = np.zeros((inner, inner), dtype=bool)
    for c in pins:
        uniq = core._unique_shells(clusters[c], pos)
        tris = []
        for s in uniq:
            for _face, uvs in s.faces:
                pts = [((pos[(s.mesh, uv)][0] * grid - margin), (pos[(s.mesh, uv)][1] * grid - margin)) for uv in uvs]
                for i in range(1, len(pts) - 1):
                    tris.append((pts[0], pts[i], pts[i + 1]))
        if not tris:
            continue
        ox = int(math.floor(min(q[0] for t in tris for q in t)))
        oy = int(math.floor(min(q[1] for t in tris for q in t)))
        local = [tuple((q[0] - ox, q[1] - oy) for q in t) for t in tris]
        m = _raster(local, grow)
        x0, y0 = ox - grow, oy - grow
        sx0, sy0 = max(0, -x0), max(0, -y0)
        x0c, y0c = max(0, x0), max(0, y0)
        x1c = min(inner, x0 + m.shape[1])
        y1c = min(inner, y0 + m.shape[0])
        if x1c > x0c and y1c > y0c:
            pin_mask[y0c:y1c, x0c:x1c] |= m[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)]
    return pin_mask


def _tri_area(t):
    (x0, y0), (x1, y1), (x2, y2) = t
    return abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)) * 0.5

DEBUG = False         # print every pass and every tighten round (Script Editor)

