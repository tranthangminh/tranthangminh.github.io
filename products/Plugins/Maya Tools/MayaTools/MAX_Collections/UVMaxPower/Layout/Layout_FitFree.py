# UV Max Power - Layout tab, Fit into Free Space: the selected blocks (shells, or whole groups /
# pins / stacks as the two check boxes at the top of the panel say) are put into the free space of
# the 0-1 tile; every other shell of the meshes shown (selected or highlighted) stays where it is.
# Sizes are kept (texel). Its own Rotate (16/12): Off, 90 deg (quarter turns), Free (every 15 degrees plus
# the turn that puts each block in its smallest box).
# The tile is a grid of cells held in ONE Python int (row y = bits y*N .. y*N+N-1), so it runs
# without numpy (Maya 2018 / 2019 too): the free spots of a shape over the whole tile are a few
# shifts of that int per rectangle of the shape (_Tile.free). Shapes are drawn conservatively (every
# cell a triangle touches) and grown by half the padding: the gaps are never under the padding.
# Search (16/12), inside the Layout Time (Esc keeps the best so far), stops once everything is in:
#   - orders: biggest area / tallest / widest / longest side first, then shuffles of the best ones
#   - where a block goes: the lowest spot, or the snuggest one (the spot where the block touches
#     something on the most sides: a hole that fits it, then a corner; small holes get filled
#     first, big room is kept for big blocks)
#   - a block that finds no room: a smaller block placed before is taken out, the big one put in,
#     the small one placed again elsewhere (kept only when both are in)
#   - first on a grid of ~2 px (fast, many tries), then the best orders again on a grid of 1 px
#     (tighter gaps: a hole that is just big enough)
# The best try = most blocks in, then most area in, then the lowest top edge.
# Python 2 and 3.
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
import random
import time

import maya.cmds as cmds

from UVMaxPower.UVMaxPower_Shells import Progress, _mesh_transforms, _min_area_angle, _plural, _read_all, _selected_meshes, _unique_shells
from UVMaxPower.UVMaxPower_Blocks import held_text, picked_blocks
from UVMaxPower.Layout.Layout_Run import auto_grid, grid_params
from UVMaxPower.Layout.SelectionInfo_Measure import coverage_rows

GRID_TARGET = 1024      # cells across the tile for the fast tries (2048 map: 2 px a cell)
FINE_MAX = 2048         # the fine tries: 1 px cells, at most this many
FINE_SHARE = 0.7        # part of the time for the fine tries (only they solve holes with little slack)
FINE_ORDERS = 3         # best orders of the fast tries tried again on the fine grid
FREE_STEP = 15.0        # Free rotate: every 15 degrees, plus the turn to the block's smallest box
REPAIR_TRIES = 8        # smaller blocks taken out to make room for one that did not fit

_pop = getattr(int, "bit_count", None) or (lambda x: bin(x).count("1"))


def _pow2(n):
    """Largest power of 2 <= n (n >= 1)."""
    return 1 << (n.bit_length() - 1)


# ---------------------------------------------------------------- drawing
def _strip_span(tri, y0, y1):
    """(xmin, xmax) of a triangle cut to the strip y0 <= y <= y1, None when it misses it."""
    xs = [p[0] for p in tri if y0 <= p[1] <= y1]
    for i in range(3):
        (ax, ay), (bx, by) = tri[i], tri[(i + 1) % 3]
        if ay == by:
            continue
        lo, hi = min(ay, by), max(ay, by)
        for yl in (y0, y1):
            if lo < yl < hi:
                xs.append(ax + (bx - ax) * (yl - ay) / (by - ay))
    if not xs:
        return None
    return min(xs), max(xs)


def _or(rows):
    out = 0
    for r in rows:
        out |= r
    return out


def _grow(rows, n):
    """Rows grown by n cells on every side (square, corners too); the caller left room for it."""
    if n <= 0:
        return list(rows)
    out = []
    for r in rows:
        g = r
        for _ in range(n):
            g |= (g << 1) | (g >> 1)
        out.append(g)
    return [_or(out[max(0, j - n):j + n + 1]) for j in range(len(out))]


def _runs(row):
    """[(start, length)] of the set bits of one row."""
    out, x = [], 0
    while row:
        tz = (row & -row).bit_length() - 1
        row >>= tz
        x += tz
        n = (~row & (row + 1)).bit_length() - 1      # length of the run of ones
        out.append((x, n))
        row >>= n
        x += n
    return out


class _Shape(object):
    """One block at one turn, drawn on a grid: rows of bits (bit i of rows[j] = cell (x0+i, y0+j)),
    the same as rectangles (a, j, width, height) (runs that repeat on the rows below are one
    rectangle), its area in cells."""

    def __init__(self, tris, grow):
        ox = int(math.floor(min(p[0] for t in tris for p in t)))
        oy = int(math.floor(min(p[1] for t in tris for p in t)))
        h = int(math.floor(max(p[1] for t in tris for p in t))) - oy + 1 + 2 * grow
        rows = [0] * h
        for t in tris:
            ys = [p[1] for p in t]
            for r in range(int(math.floor(min(ys))), int(math.floor(max(ys))) + 1):
                span = _strip_span(t, r, r + 1)
                if span is None:
                    continue
                a = int(math.floor(span[0])) - ox + grow
                b = int(math.floor(span[1])) - ox + grow
                rows[r - oy + grow] |= ((1 << (b - a + 1)) - 1) << a
        self.w = max(r.bit_length() for r in rows) + grow
        self.rows = _grow(rows, grow)
        self.h = h
        self.x0, self.y0 = ox - grow, oy - grow
        self.area = sum(_pop(r) for r in self.rows)
        rects, open_ = [], {}
        for j, r in enumerate(self.rows + [0]):
            now = set(_runs(r))
            for run in list(open_):
                if run not in now:
                    j0 = open_.pop(run)
                    rects.append((run[0], j0, run[1], j - j0))
            for run in now:
                if run not in open_:
                    open_[run] = j
        self.rects = rects
        self._boards = {}

    def board(self, n):
        """The rows as one int, rows n bits apart."""
        b = self._boards.get(n)
        if b is None:
            b = 0
            for j, r in enumerate(self.rows):
                b |= r << (j * n)
            self._boards[n] = b
        return b


# ---------------------------------------------------------------- the tile
def _rows_int(rows, n):
    """Rows of n bits as one int (row y at bit y * n)."""
    return int("".join(format(r, "0%db" % n) for r in reversed(rows)) or "0", 2)


class _Tile(object):
    """The tile in cells with a wall around it (index = cell + 1; wall = 1 cell + the Tile padding),
    all of it one int `t`. A spot is free when the shape hits no shell and no wall."""

    def __init__(self, grid, margin, others=()):
        n = self.n = grid + 2
        self.lo = 1 + margin                     # first free index
        self.hi = 1 + grid - margin              # first wall index after the free part
        full = (1 << n) - 1
        side = ((1 << self.lo) - 1) | (full & ~((1 << self.hi) - 1))
        rows = [full if y < self.lo or y >= self.hi else side for y in range(n)]
        for shape_rows, x, y in others:          # shells that stay, cut to the tile
            for j, r in enumerate(shape_rows):
                yy = y + j
                if 0 <= yy < n and r:
                    rows[yy] |= (r << x if x >= 0 else r >> -x) & full
        self.t = _rows_int(rows, n)
        self.cache = {}         # (p, q) -> the tile spread p cells left and q rows down (_spread)
        self.valid = {}         # (w, h) -> spots where a w x h box stays inside the tile

    def copy(self):
        other = _Tile.__new__(_Tile)
        other.__dict__.update(self.__dict__)
        other.cache = dict(self.cache)
        return other

    def draw(self, shape, x, y, on=True):
        """The shape with its first cell at index (x, y); on=False takes it out again (blocks never
        share cells, so that leaves the rest as it was)."""
        b = shape.board(self.n) << (y * self.n + x)
        self.t = (self.t | b) if on else (self.t & ~b)
        self.cache = {}

    def _spread(self, p, q):
        """Bit i set when any cell of the p x q box starting at cell i is used (p, q powers of 2)."""
        key = (p, q)
        got = self.cache.get(key)
        if got is None:
            if p > 1:
                s = self._spread(p // 2, q)
                got = s | (s >> (p // 2))
            elif q > 1:
                s = self._spread(1, q // 2)
                got = s | (s >> ((q // 2) * self.n))
            else:
                got = self.t
            self.cache[key] = got
        return got

    def _valid(self, w, h):
        key = (w, h)
        got = self.valid.get(key)
        if got is None:
            xhi, yhi = self.hi - w, self.hi - h
            got = 0
            if xhi >= self.lo and yhi >= self.lo:
                row = ((1 << (xhi - self.lo + 1)) - 1) << self.lo
                count = yhi - self.lo + 1
                got, done = row, 1
                while done * 2 <= count:
                    got |= got << (done * self.n)
                    done *= 2
                if done < count:
                    got |= got << ((count - done) * self.n)
                got <<= self.lo * self.n
            self.valid[key] = got
        return got

    def free(self, shape):
        """Every free spot of the shape (bit = index of its first cell)."""
        valid = self._valid(shape.w, shape.h)
        if not valid:
            return 0
        n = self.n
        bad = 0
        for a, j, w, h in shape.rects:
            p, q = _pow2(w), _pow2(h)
            s = self._spread(p, q)
            for dy in set((j, j + h - q)):
                for dx in set((a, a + w - p)):
                    bad |= s >> (dy * n + dx)
        return valid & ~bad

    def find(self, shape, snug=False):
        """Spot (x, y, rank) of the shape, None when there is none; lower rank = better spot.
        Not snug: the lowest, then leftmost (rank 0). Snug (best fit):
          1. the tightest hole: spots from which the shape can slide less than k cells both across
             and up / down (k = 2, 3, 5, 9, 17, 33: the smallest k found wins),
          2. then a tight corridor: less than k cells one way,
          3. then the spots touching something on the most sides (corners),
        each time a corner of those spots first, then the lowest."""
        f = self.free(shape)
        if not f:
            return None
        rank, pick = 0, f
        if snug:
            n = self.n
            l, r = f & ~(f << 1), f & ~(f >> 1)
            d, u = f & ~(f << n), f & ~(f >> n)
            corners = (l & (r | d | u)) | (r & (d | u)) | (d & u)
            rank, pick = None, None
            ks = (2, 3, 5, 9, 17, 33)
            across, updown = [], []
            for i, k in enumerate(ks):          # smallest k first: stop at the first hole found
                across.append(_tight(f, k, 1))
                updown.append(_tight(f, k, n))
                both = across[i] & updown[i]
                if both:
                    rank, pick = i, (both & corners) or both
                    break
            if pick is None:
                for i in range(4):
                    one = across[i] | updown[i]
                    if one:
                        rank, pick = 10 + i, (one & corners) or one
                        break
            if pick is None:
                for k, m in ((20, l & r & d & u), (21, (l & r & (d | u)) | (d & u & (l | r))),
                             (22, corners), (23, l | r | d | u), (24, f)):
                    if m:
                        rank, pick = k, m
                        break
        y, x = divmod((pick & -pick).bit_length() - 1, self.n)
        return x, y, rank


def _tight(f, k, step):
    """Spots of f NOT inside a run of k or more free spots along `step` (1: across, n: up / down):
    from there the shape can slide less than k cells that way."""
    e, done = f, 1                  # e: a run of k free spots starts here
    while done * 2 <= k:
        e &= e >> (done * step)
        done *= 2
    if done < k:
        e &= e >> ((k - done) * step)
    d, done = e, 1                  # d: inside such a run
    while done * 2 <= k:
        d |= d << (done * step)
        done *= 2
    if done < k:
        d |= d << ((k - done) * step)
    return f & ~d


# ---------------------------------------------------------------- blocks
def _turn(p, angle, c):
    """Point p turned by angle (degrees) about c (exact for multiples of 90)."""
    k = int(round(angle / 90.0))
    x, y = p[0] - c[0], p[1] - c[1]
    if abs(angle - 90.0 * k) < 1e-9:
        for _ in range(k % 4):
            x, y = -y, x
    else:
        a = math.radians(angle)
        x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    return (c[0] + x, c[1] + y)


def _block_tris(block, pos, grid, angle, centre):
    tris = []
    for s in _unique_shells(block, pos):
        for _face, uvs in s.faces:
            pts = [_turn(pos[(s.mesh, uv)], angle, centre) for uv in uvs]
            pts = [(u * grid, v * grid) for u, v in pts]
            for i in range(1, len(pts) - 1):
                tris.append((pts[0], pts[i], pts[i + 1]))
    return tris


def _shown_meshes():
    """Meshes the UV Editor shows: the selected ones and the highlighted ones (component mode)."""
    out = list(_selected_meshes())
    for m in sorted(_mesh_transforms(cmds.ls(hilite=True, long=True) or [])):
        if m not in out:
            out.append(m)
    return out


class _Board(object):
    """One grid: the tile with the shells that stay, each block at each turn (drawn when asked)."""

    def __init__(self, grid, map_size, padding_px, margin_px, others, blocks, pos, angles):
        self.grid = grid
        self.grow, margin = grid_params(grid, map_size, padding_px, margin_px)
        stay = []
        for s in others:
            tris = _block_tris([s], pos, grid, 0.0, (0.0, 0.0))
            if tris:
                sh = _Shape(tris, self.grow)
                stay.append((sh.rows, sh.x0 + 1, sh.y0 + 1))
        self.base = _Tile(grid, margin, stay)
        self.blocks, self.pos, self.angles = blocks, pos, angles     # angles: per block, degrees
        self.n = len(blocks)
        self._shapes = {}
        self._kinds = {}

    def shape(self, i, t):
        sh = self._shapes.get((i, t))
        if sh is None:
            b, centre = self.blocks[i]
            sh = self._shapes[(i, t)] = _Shape(_block_tris(b, self.pos, self.grid, self.angles[i][t], centre), self.grow)
        return sh

    def kinds(self, i):
        """Turns of block i that give another drawing (a rectangle turned 180 degrees is itself)."""
        got = self._kinds.get(i)
        if got is None:
            got, seen = [], set()
            for t in range(len(self.angles[i])):
                sh = self.shape(i, t)
                key = (sh.w, sh.h, tuple(sh.rows))
                if key not in seen:
                    seen.add(key)
                    got.append(t)
            self._kinds[i] = got
        return got

    def place(self, tile, i, snug):
        """Best spot of block i over its turns: (score, turn index, x, y) or None."""
        best = None
        for t in self.kinds(i):
            sh = self.shape(i, t)
            spot = tile.find(sh, snug)
            if spot is None:
                continue
            x, y, rank = spot
            score = (rank, y + sh.h, x, t)
            if best is None or score < best[0]:
                best = (score, t, x, y)
        return best


def _greedy(board, tile, order, snug, placed, deadline):
    """Put the blocks of `order` in turn; placed: {block: (turn, x, y)} (filled in). Returns the
    blocks left out."""
    missed = []
    for i in order:
        if time.time() > deadline:
            missed.append(i)
            continue
        got = board.place(tile, i, snug)
        if got is None:
            missed.append(i)
            continue
        _s, t, x, y = got
        tile.draw(board.shape(i, t), x, y)
        placed[i] = (t, x, y)
    return missed


def _repair(board, tile, placed, missed, areas, snug, deadline):
    """Make room for the blocks left out (biggest first): take out a smaller placed block, put the
    big one in, place the small one again; kept only when both are in. Returns the blocks still out."""
    out = []
    for m in sorted(missed, key=lambda i: -areas[i]):
        done = False
        smaller = sorted((i for i in placed if areas[i] < areas[m]), key=lambda i: -areas[i])
        for p in smaller[:REPAIR_TRIES]:
            if time.time() > deadline:
                break
            t, x, y = placed[p]
            tile.draw(board.shape(p, t), x, y, on=False)
            got = board.place(tile, m, snug)
            if got is not None:
                _s, tm, xm, ym = got
                tile.draw(board.shape(m, tm), xm, ym)
                again = board.place(tile, p, snug)
                if again is not None:
                    _s, tp, xp, yp = again
                    tile.draw(board.shape(p, tp), xp, yp)
                    placed[p] = (tp, xp, yp)
                    placed[m] = (tm, xm, ym)
                    done = True
                    break
                tile.draw(board.shape(m, tm), xm, ym, on=False)
            tile.draw(board.shape(p, t), x, y)
        if not done:
            out.append(m)
    return out


def _orders(board):
    """Fixed orders (biggest area, tallest, widest, longest side first)."""
    sh0 = [board.shape(i, 0) for i in range(board.n)]
    keys = (lambda i: -sh0[i].area, lambda i: (-sh0[i].h, -sh0[i].area), lambda i: (-sh0[i].w, -sh0[i].area),
            lambda i: (-max(sh0[i].w, sh0[i].h), -sh0[i].area))
    seen = []
    for k in keys:
        o = sorted(range(board.n), key=k)
        if o not in seen:
            seen.append(o)
    return seen


def _shuffle(order, rng):
    o = list(order)
    if len(o) > 1:
        for _ in range(rng.randint(1, max(1, len(o) // 4))):
            i = rng.randrange(len(o))
            j = min(len(o) - 1, max(0, i + rng.randint(-3, 3)))
            o[i], o[j] = o[j], o[i]
    return o


def _score(board, placed, areas):
    top = max([y + board.shape(i, t).h for i, (t, _x, y) in placed.items()] or [0])
    return (len(placed), sum(areas[i] for i in placed), -top)


def _ruin(board, tile, placed, areas, rng, deadline):
    """One step of ruin and recreate: take 1-4 placed blocks out, put one block that is still out in
    first, then the ones taken out (snug, biggest first). Returns (tile, placed) of the new state."""
    out = sorted((i for i in range(board.n) if i not in placed), key=lambda i: -areas[i])
    m = out[rng.randrange(min(3, len(out)))]
    others = list(placed)
    take = rng.sample(others, rng.randint(1, min(4, len(others)))) if others else []
    tile = tile.copy()
    placed = dict(placed)
    for p in take:
        t, x, y = placed.pop(p)
        tile.draw(board.shape(p, t), x, y, on=False)
    order = [m] + sorted(take, key=lambda i: -areas[i])
    if rng.random() < 0.3:
        rng.shuffle(order)
    _greedy(board, tile, order, True, placed, deadline)
    return tile, placed


def _search(board, budget, bar, plans, label, done_before=0):
    """Tries on one board for `budget` seconds: the plans (order, snug) first, then ruin and
    recreate on the best one (now and then a shuffled order from scratch). Returns (tries sorted
    best first: [(score, order, snug, placed)], count)."""
    start = time.time()
    deadline = start + budget
    areas = [board.shape(i, 0).area for i in range(board.n)]
    rng = random.Random(7)
    tried, count, queue = [], 0, list(plans)
    seen, repeats = set(), 0
    cur = None                          # (score, tile, placed) the ruin steps start from
    while time.time() < deadline and not bar.cancelled():
        if not queue and cur is not None and board.n > 1 and rng.random() < 0.85:
            tile, placed = _ruin(board, cur[1], cur[2], areas, rng, deadline)
            count += 1
            score = _score(board, placed, areas)
            # better: kept; as many blocks in: kept half the time (moves around, finds new room)
            if score > cur[0] or (score[0] == cur[0][0] and rng.random() < 0.5):
                cur = (score, tile, placed)
                if score > tried[0][0]:
                    tried.insert(0, (score, tried[0][1], True, placed))
                    del tried[8:]
        else:
            if queue:
                order, snug = queue.pop(0)
            elif tried and board.n > 2:
                _sc, base, snug, _p = tried[rng.randrange(min(3, len(tried)))]
                order = _shuffle(base, rng)
            else:
                break
            key = (tuple(order), snug)
            if key in seen:
                repeats += 1
                if repeats > 200:           # few blocks: every order was tried
                    break
                continue
            seen.add(key)
            tile = board.base.copy()
            placed = {}
            missed = _greedy(board, tile, order, snug, placed, deadline)
            if missed:
                _repair(board, tile, placed, missed, areas, snug, deadline)
            count += 1
            score = _score(board, placed, areas)
            tried.append((score, order, snug, placed))
            tried.sort(key=lambda x: x[0], reverse=True)
            del tried[8:]
            if cur is None or score > cur[0]:
                cur = (score, tile, placed)
        bar.update(min(1.0, (time.time() - start) / max(budget, 0.001)),
                   "%s: try %d, %d of %d blocks in" % (label, done_before + count, tried[0][0][0], board.n))
        if tried[0][0][0] == board.n:
            break
    return tried, count


def fit_free(groups=(), pins=(), stacks=True, locked=(), rotate=False, rotate_step=90.0,
             padding_px=8, margin_px=4, map_size=2048, budget=30.0, padding_offset=0, free_rotate=False):
    """Fit into Free Space (one undo step). Returns 'Label<TAB>value' rows for Layout Result, or
    'Error<TAB>...'; a 'Picked' row lists the faces of every block it was given (the MEL side
    selects them all again, placed or not)."""
    start = time.time()
    data, blocks, held = picked_blocks(groups, pins, stacks, locked)
    if not blocks:
        return "Error\t%s" % ("Fit: nothing moved%s." % held_text(held) if held
                             else "Select the UV shells (or meshes) to fit into the free space.")
    moving = set((s.mesh, s.id) for b in blocks for s in b)
    meshes = _shown_meshes()
    for b in blocks:
        for s in b:
            if s.mesh not in meshes:
                meshes.append(s.mesh)
    data2, shells = _read_all(meshes)
    others = [s for s in shells if (s.mesh, s.id) not in moving]
    pos = {}
    for m, (_fn, us, vs) in data2.items():
        for i in range(len(us)):
            pos[(m, i)] = (us[i], vs[i])
    with_centre = []
    for b in blocks:
        us = [pos[(s.mesh, uv)][0] for s in b for uv in s.uvs]
        vs = [pos[(s.mesh, uv)][1] for s in b for uv in s.uvs]
        with_centre.append((b, ((min(us) + max(us)) / 2.0, (min(vs) + max(vs)) / 2.0)))
    step = float(rotate_step) if rotate and rotate_step > 0 else 360.0
    if free_rotate:
        step = FREE_STEP
    turns = [k * step for k in range(max(1, int(round(360.0 / step))))]
    angles = []
    for b, _c in with_centre:
        mine = list(turns)
        if free_rotate:
            # the turn that puts the block in its smallest box, and its quarter turns
            keys = [(s.mesh, uv) for s in b for uv in s.uvs]
            snug = math.degrees(_min_area_angle(keys, pos)) % 90.0
            mine += [snug + 90.0 * k for k in range(4) if min(abs(snug - a % 90.0) for a in turns) > 0.5]
        angles.append(mine)

    bar = Progress("UV Max Power - Fit into Free Space", True, budget)
    try:
        grid = auto_grid(map_size, padding_px, GRID_TARGET)
        bar.update(0.0, "Drawing the tile (grid %d)..." % grid)
        board = _Board(grid, map_size, padding_px, margin_px, others, with_centre, pos, angles)
        fine_grid = min(int(map_size), FINE_MAX)
        fast_time = budget * (1.0 - FINE_SHARE) if fine_grid > grid else budget
        plans = [(o, snug) for o in _orders(board) for snug in (True, False)]
        tried, tries = _search(board, max(0.3, fast_time - (time.time() - start)), bar, plans, "Grid %d" % grid)
        best_board, best = board, tried[0] if tried else None
        if fine_grid > grid and (best is None or best[0][0] < len(blocks)) and not bar.cancelled():
            fine = _Board(fine_grid, map_size, padding_px, margin_px, others, with_centre, pos, angles)
            plans = [(o, snug) for _sc, o, snug, _p in tried[:FINE_ORDERS]] + [(o, True) for o in _orders(fine)]
            ftried, more = _search(fine, max(0.5, budget - (time.time() - start)), bar, plans,
                                   "Grid %d" % fine_grid, tries)
            tries += more
            if ftried and (best is None or ftried[0][0][0] >= best[0][0]):
                best_board, best = fine, ftried[0]
    finally:
        bar.close()

    placed = best[3] if best else {}
    new, old = {}, {}
    turned = 0
    for i, (t, x, y) in placed.items():
        b, centre = with_centre[i]
        angle, sh = best_board.angles[i][t], best_board.shape(i, t)
        du, dv = float(x - 1 - sh.x0) / best_board.grid, float(y - 1 - sh.y0) / best_board.grid
        turned += angle != 0
        for s in b:
            table = new.setdefault(s.mesh, {})
            for uv in s.uvs:
                p = _turn(pos[(s.mesh, uv)], angle, centre)
                table[uv] = (p[0] + du, p[1] + dv)
                old[(s.mesh, uv)] = pos[(s.mesh, uv)]
    if new:
        from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
        apply_uvs(new, old, "UV Max Power fit")
        from UVMaxPower.Layout.LayoutResult_Choices import _CHOICES
        _CHOICES.clear()      # the kept MAX results do not match the UVs any more

    left = [i for i in range(len(blocks)) if i not in placed]
    rows = [("Shells", "%d placed of %s (%d shells)" % (len(placed), _plural(len(blocks), "block"),
                                                      sum(len(b) for b in blocks)))]
    if placed:
        _d, shown = _read_all(meshes)
        rows.extend(coverage_rows([[s] for s in shown], padding_px, margin_px, map_size))
    rows.append(("Time", "%.1f s, %d tries, grid %d" % (time.time() - start, tries, best_board.grid)))
    if left:
        rows.append(("Warning", "%s did not fit, left where %s" % (
            _plural(len(left), "block"), "it was" if len(left) == 1 else "they were")))
    if turned:
        rows.append(("Note", "%s turned" % _plural(turned, "block")))
    if held:
        rows.append(("Note", "%s with a locked pin left alone" % _plural(held, "block")))
    if padding_offset:
        rows.append(("Note", "gaps %g px (Padding %+d)" % (padding_px, padding_offset)))
    # every block it was given, placed or not (16/12): the MEL side selects them again
    from UVMaxPower.Check.Check_Run import _comps
    rows.append(("Picked", " ".join(_comps([(s.mesh, f) for b in blocks for s in b for f, _u in s.faces], "f"))))
    return "\n".join("%s\t%s" % r for r in rows)
