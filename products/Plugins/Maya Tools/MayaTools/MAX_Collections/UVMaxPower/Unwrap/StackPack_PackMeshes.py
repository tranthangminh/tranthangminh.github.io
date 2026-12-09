# UV Max Power - Unwrap tab, Stack / Pack. Pack Meshes = steps 13-14 of Auto Unwrap: one scale, a block per mesh in 0-1.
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
import maya.api.OpenMaya as om
from UVMaxPower.UVMaxPower_MeshData import _dag


# ---------------------------------------------------------------- blocks (steps 13-14 of Auto Unwrap)
# One scale for every mesh (same texel). The longest UV box side of all meshes sets it: that mesh
# fills a k x k block of cells (10 cells per tile side), every other mesh takes the smallest
# block it fits (1..k cells). Blocks are packed big first, each at the first free spot (rows from
# the top, left to right), so small blocks fill the gaps.
# k starts from the mesh count, k0 = floor(10 / ceil(sqrt(n))) (100 -> 1, 25 -> 2, 9 -> 3, 4 -> 5,
# 1 -> 10): n blocks of k0 always fit. Then k grows while every mesh still fits in the 0-1 tile.
# More than 100 meshes: the 4 tiles U / V 0-2 (0-1 first), then finer cells (20, 40... per tile).
PADDING = 0.05      # of a block, each side


TILES = ((0, 0), (1, 0), (0, 1), (1, 1))     # 0-1 first, then right, up, up-right


def _pack(needs, cells, tiles):
    """Place square blocks (needs[i] cells per side) on `tiles` grids of cells x cells, biggest
    first, each at the first free spot of the first tile that has one. [(tile, row, col)] per
    block, or None when one does not fit."""
    order = sorted(range(len(needs)), key=lambda i: (-needs[i], i))
    grids = [[[False] * cells for _r in range(cells)] for _t in range(tiles)]
    spots = [None] * len(needs)
    for i in order:
        k = needs[i]
        placed = False
        for t in range(tiles):
            g = grids[t]
            for r in range(cells - k + 1):
                for c in range(cells - k + 1):
                    if any(g[rr][cc] for rr in range(r, r + k) for cc in range(c, c + k)):
                        continue
                    for rr in range(r, r + k):
                        for cc in range(c, c + k):
                            g[rr][cc] = True
                    spots[i] = (t, r, c)
                    placed = True
                    break
                if placed:
                    break
            if placed:
                break
        if not placed:
            return None
    return spots


def _needs(sizes, longest, k):
    """Block side (cells) of each mesh when the longest one takes k: the smallest that holds it."""
    out = []
    for s in sizes:
        n = int(math.ceil(s / longest * k - 1e-6)) if longest > 0 else 1
        out.append(max(1, min(k, n)))
    return out


def plan_blocks(sizes):
    """(k, cells per tile, tiles, spots) for these longest box sides: see above."""
    n = len(sizes)
    longest = max(sizes) if sizes else 0.0
    modes = [(10, 1), (10, 4)] + [(10 * 2 ** m, 4) for m in range(1, 8)]
    for cells, tiles in modes:
        per_tile = int(math.ceil(float(n) / tiles))
        k0 = cells // int(math.ceil(math.sqrt(per_tile)))
        if k0 < 1:
            continue
        best = None
        for k in range(k0, 0, -1):                  # k0 should fit; smaller if packing says no
            spots = _pack(_needs(sizes, longest, k), cells, tiles)
            if spots:
                best = (k, spots)
                break
        if not best:
            continue
        k, spots = best
        while k < cells:                            # grow while everything still fits
            more = _pack(_needs(sizes, longest, k + 1), cells, tiles)
            if not more:
                break
            k, spots = k + 1, more
        return k, cells, tiles, spots
    raise RuntimeError("too many meshes to lay out")


def grid_layout(meshes):
    """Steps 13-14 of Auto Unwrap: one scale for all meshes, each into its block (plan_blocks).
    Writes the UVs (one undo step) and returns 'scale k cells' for the MEL side."""
    boxes, data = [], {}
    for mesh in meshes:
        fn = om.MFnMesh(_dag(mesh))
        us, vs = fn.getUVs(fn.currentUVSetName())
        used = sorted(set(fn.getAssignedUVs(fn.currentUVSetName())[1]))
        if not used:
            continue
        u = [us[i] for i in used]
        v = [vs[i] for i in used]
        data[mesh] = (used, us, vs)
        boxes.append((mesh, min(u), max(u), min(v), max(v)))
    if not boxes:
        return "1 1 10"
    sizes = [max(b[2] - b[1], b[4] - b[3]) for b in boxes]
    longest = max(sizes)
    k, cells, tiles, spots = plan_blocks(sizes)
    cell = 1.0 / cells
    scale = k * cell * (1.0 - 2.0 * PADDING) / longest if longest > 0 else 1.0
    new, old = {}, {}
    for (mesh, u0, u1, v0, v1), (t, r, c), need in zip(boxes, spots, _needs(sizes, longest, k)):
        tu, tv = TILES[t]
        bu = tu + (c + need / 2.0) * cell
        bv = tv + 1.0 - (r + need / 2.0) * cell
        cu, cv = (u0 + u1) / 2.0, (v0 + v1) / 2.0
        used, us, vs = data[mesh]
        table = new.setdefault(mesh, {})
        for i in used:
            table[i] = ((us[i] - cu) * scale + bu, (vs[i] - cv) * scale + bv)
            old[(mesh, i)] = (us[i], vs[i])
    from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
    apply_uvs(new, old)
    return "%.6f %d %d" % (scale, k, cells)
