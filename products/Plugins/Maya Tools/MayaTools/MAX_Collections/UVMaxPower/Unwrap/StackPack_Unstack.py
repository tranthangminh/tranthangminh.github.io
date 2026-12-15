# UV Max Power - Unwrap tab, Stack / Pack. Step 12 of Auto Unwrap (pack_shells: each mesh packed into a square, stacks
# kept) and the Unstack button (unstack_selected: the same packing, groups kept, Shell padding between the pieces).
# Python 2 (Maya 2018) and 3. Part of the UVMaxPower package (MAX_Collections/UVMaxPower).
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
from UVMaxPower.UVMaxPower_Blocks import block_box, held_text, move_blocks, picked_blocks
from UVMaxPower.UVMaxPower_MeshData import _Union, _shell_data, _write
from UVMaxPower.UVMaxPower_Shells import _plural
from UVMaxPower.Unwrap.StackPack_StackSimilar import _stacks


# ---------------------------------------------------------------- pack each mesh (step 12)
# The pieces of a mesh (a stack = one piece, never pulled apart) into the smallest SQUARE: MaxRects,
# each piece at the free spot highest up, then furthest left, where it fits (holes beside and under
# big pieces get filled); the square's side is found by a binary search, 3 orders tried per size
# (longest side, area, height; biggest first). No turn, no scale, a 2% gap (the Unstack button:
# the Shell padding).
PACK_GAP = 0.02


def _maxrects(boxes, side, order):
    """{index: (x, y)} (y down) of boxes (w, h) in a side x side square, or None when one does not fit."""
    free = [(0.0, 0.0, side, side)]
    spots = {}
    eps = 1e-9
    for i in order:
        w, h = boxes[i]
        best = None
        for fx, fy, fw, fh in free:
            if w <= fw + eps and h <= fh + eps and (best is None or (fy, fx) < best):
                best = (fy, fx)
        if best is None:
            return None
        py, px = best
        spots[i] = (px, py)
        keep, added = [], []
        for fr in free:
            fx, fy, fw, fh = fr
            if px >= fx + fw - eps or px + w <= fx + eps or py >= fy + fh - eps or py + h <= fy + eps:
                keep.append(fr)
                continue
            if px > fx + eps:
                added.append((fx, fy, px - fx, fh))
            if px + w < fx + fw - eps:
                added.append((px + w, fy, fx + fw - px - w, fh))
            if py > fy + eps:
                added.append((fx, fy, fw, py - fy))
            if py + h < fy + fh - eps:
                added.append((fx, py + h, fw, fy + fh - py - h))

        def inside(a, b):
            return (a[0] >= b[0] - eps and a[1] >= b[1] - eps and a[0] + a[2] <= b[0] + b[2] + eps
                    and a[1] + a[3] <= b[1] + b[3] + eps)

        new_added = []
        for k, a in enumerate(added):
            if any(inside(a, b) for b in keep):
                continue
            if any(inside(a, b) and (a != b or j < k) for j, b in enumerate(added) if j != k):
                continue
            new_added.append(a)
        keep = [b for b in keep if not any(inside(b, a) for a in new_added)]
        free = keep + new_added
    return spots


def _square_pack(boxes, gap):
    """Offsets (x, y) with v up (0, 0 = bottom left) of boxes (w, h) in the smallest square found,
    and its side."""
    if not boxes:
        return [], 0.0
    big = [(w + gap, h + gap) for w, h in boxes]
    n = len(big)
    orders = [sorted(range(n), key=lambda i: (-max(big[i]), -big[i][0] * big[i][1], i)),
              sorted(range(n), key=lambda i: (-big[i][0] * big[i][1], i)),
              sorted(range(n), key=lambda i: (-big[i][1], -big[i][0], i))]

    def fit(side):
        for order in orders:
            spots = _maxrects(big, side, order)
            if spots is not None:
                return spots
        return None

    lo = max(math.sqrt(sum(w * h for w, h in big)), max(w for w, h in big), max(h for w, h in big))
    hi = lo * 1.15
    best = fit(hi)
    while best is None:
        lo, hi = hi, hi * 1.3
        best = fit(hi)
    for _ in range(12):
        if hi - lo <= 0.003 * hi:
            break
        mid = (lo + hi) / 2.0
        spots = fit(mid)
        if spots is None:
            lo = mid
        else:
            hi, best = mid, spots
    side = max(max(best[i][0] + big[i][0] for i in range(n)), max(best[i][1] + big[i][1] for i in range(n)))
    return [(best[i][0], side - best[i][1] - big[i][1]) for i in range(n)], side


def pack_shells(meshes):
    """Step 12: each mesh's pieces (stacks move as one) packed into the smallest square found,
    at the low corner of those pieces. Returns 'pieces'."""
    total = 0
    for mesh in meshes:
        shells, us, vs, _pts = _shell_data(mesh)
        groups = _stacks(shells, us, vs)
        boxes, lows, ids = [], [], []
        for g in groups:
            members = [u for s in g for u in shells[s][0]]
            pu = [us[u] for u in members]
            pv = [vs[u] for u in members]
            boxes.append((max(pu) - min(pu), max(pv) - min(pv)))
            lows.append((min(pu), min(pv)))
            ids.append(members)
        if not boxes:
            continue
        total += len(boxes)
        size = math.sqrt(sum(w * h for w, h in boxes))
        offsets, _side = _square_pack(boxes, PACK_GAP * size)
        x0 = min(l[0] for l in lows)
        y0 = min(l[1] for l in lows)
        table = {}
        for members, (ox, oy), (lu, lv) in zip(ids, offsets, lows):
            du, dv = x0 + ox - lu, y0 + oy - lv
            for u in members:
                table[u] = (us[u] + du, vs[u] + dv)
        _write(mesh, table)
    return "%d" % total


def _stack_ties(data, shells):
    """The stacks (_stacks) of every mesh as lists of (mesh, face), for picked_blocks."""
    by_mesh = {}
    for s in shells:
        by_mesh.setdefault(s.mesh, []).append(s)
    out = []
    for mesh, mine in by_mesh.items():
        _fn, us, vs = data[mesh]
        for g in _stacks([(s.uvs, s.faces) for s in mine], us, vs):
            if len(g) > 1:
                out.append([(mesh, mine[i].faces[0][0]) for i in g])
    return out


def unstack_selected(gap_px=8, map_size=2048, groups=(), pins=(), stacks=True, locked=()):
    """Unstack button: the selected pieces packed into a square where they lie, gap_px pixels of
    map_size between them. A piece = a shell with what lies on it on purpose (always, whatever the
    check box `stacks` says: shells of the same shape stacked, and shells lying wholly inside a
    bigger one, build_clusters auto, 15/12) and its group / pin (groups, pins: sets kept whole;
    none = check box off). Shells that only partly overlap are taken apart: that is what this
    button does. Each mesh on its own, meshes tied by a group together. Returns a message."""
    data, blocks, held = picked_blocks(groups, pins, True, locked, ties=_stack_ties)
    if not blocks:
        return "Unstack: nothing moved%s." % held_text(held) if held else "Select UV shells (or meshes) to unstack."
    tied = _Union()
    for b in blocks:
        for s in b:
            tied.join(b[0].mesh, s.mesh)
    parts = {}
    for b in blocks:
        parts.setdefault(tied.find(b[0].mesh), []).append(b)
    moves = []
    gap = max(0.0, float(gap_px)) / float(map_size)
    for mine in parts.values():
        boxes = [block_box(b, data) for b in mine]
        offsets, _side = _square_pack([(b[2] - b[0], b[3] - b[1]) for b in boxes], gap)
        u0, v0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        for b, box, (ox, oy) in zip(mine, boxes, offsets):
            moves.append((b, u0 + ox - box[0], v0 + oy - box[1]))
    move_blocks(moves, data)
    return "Unstack: %s packed, %g px apart%s." % (_plural(len(blocks), "piece"), float(gap_px), held_text(held))
