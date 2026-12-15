# UV Max Power - Layout tab, Snap to Padding: each selected shell's bounding box is scaled (across
# and up separately) and moved so its 4 edges lie on the Shell padding grid of the map (padding 8:
# lines every 8 px from UV 0, like an 8 px checker): size a whole multiple of the padding, the box
# put on the grid line nearest its old place (moves at most half a padding). Shells that move as one
# block (the two check boxes at the top of the panel: group / pin, overlapping) are ONE box: the
# outer box of a group lands on the grid; its check box off = every shell gets its own place there.
# Python 2 and 3, no numpy needed.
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

import maya.cmds as cmds

from UVMaxPower.UVMaxPower_Shells import _plural, _read_all, build_clusters
from UVMaxPower.UVMaxPower_Blocks import block_box, held_text, picked_blocks
from UVMaxPower.Layout.Layout_CheckPadding import _ranges, close_uvs

EPS = 1e-3     # px: a side already this close to a multiple is left alone (UVs are float32)


def _snap(size_px, step):
    """Nearest whole multiple of step (at least one step)."""
    return max(1, int(round(size_px / step))) * step


def _too_close(moved, before, t, slack):
    """How many of the snapped blocks (moved: set of (mesh, shell id)) now lie closer than t to other
    shells of the same meshes. before: the overlapping stacks as they were (a stack is one)."""
    data, shells = _read_all(sorted(set(m for m, _i in moved)))
    stack_of = dict(((s.mesh, s.id), i) for i, cl in enumerate(before) for s in cl)
    now = {}
    for s in shells:
        now.setdefault(stack_of.get((s.mesh, s.id), (s.mesh, s.id)), []).append(s)
    clusters = list(now.values())
    _hits, pairs = close_uvs(clusters, data, t, slack)
    mine = [any((s.mesh, s.id) in moved for s in cl) for cl in clusters]
    return len(set(c for p in pairs if mine[p[0]] or mine[p[1]] for c in p))


def snap_padding(padding_px=8, map_size=2048, groups=(), pins=(), stacks=True, locked=()):
    """Scale and move the selected blocks (picked_blocks: whole shells of the selection, with their
    group / stack) so their bounding boxes lie on the grid of padding_px pixels of map_size.
    Returns a message for the command line."""
    step = float(padding_px)
    if step <= 0:
        return "Snap to Padding: Shell padding is 0, nothing to snap to."
    data, blocks, held = picked_blocks(groups, pins, stacks, locked)
    if not blocks:
        return "Snap to Padding: nothing moved%s." % held_text(held) if held else "Select UV shells (or meshes) to snap."
    size = float(map_size)
    _d, everything = _read_all(sorted(data))
    before = build_clusters(everything, data, groups=None, auto="overlap")
    changed = same = 0
    moved = set()
    for cl in blocks:
        by_mesh = {}
        for s in cl:
            by_mesh.setdefault(s.mesh, set()).update(s.uvs)
        u0, v0, u1, v1 = block_box(cl, data)
        # pixels of the map: new size a multiple of step, new low corner on the step grid (nearest
        # to where the snapped box would sit about the old centre), so every edge lands on the grid
        x0, x1, y0, y1 = u0 * size, u1 * size, v0 * size, v1 * size
        w, h = x1 - x0, y1 - y0
        nw = _snap(w, step) if w > EPS else w
        nh = _snap(h, step) if h > EPS else h
        nx = round(((x0 + x1) - nw) / 2.0 / step) * step if w > EPS else x0
        ny = round(((y0 + y1) - nh) / 2.0 / step) * step if h > EPS else y0
        if abs(nw - w) < EPS and abs(nh - h) < EPS and abs(nx - x0) < EPS and abs(ny - y0) < EPS:
            same += 1
            continue
        comps = ["%s.map[%s]" % (m, r) for m in sorted(by_mesh) for r in _ranges(by_mesh[m])]
        su = nw / w if w > EPS else 1.0
        sv = nh / h if h > EPS else 1.0
        cmds.polyEditUV(comps, pu=u0, pv=v0, su=su, sv=sv)
        cmds.polyEditUV(comps, u=(nx - x0) / size, v=(ny - y0) / size)
        changed += 1
        moved.update((s.mesh, s.id) for s in cl)
    msg = "Snap to Padding: %s snapped to the %g px grid" % (_plural(changed, "block"), step)
    if same:
        msg += ", %d already fit" % same
    msg += held_text(held)
    close = _too_close(moved, before, step / size, 0.01 / size) if moved else 0
    if close:
        msg += "; %s now closer than %g px (Check Padding shows where)" % (_plural(close, "block"), step)
    return msg + "."
