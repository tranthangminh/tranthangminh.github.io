# UV Max Power - Layout tab, Snap to Padding: each selected shell's bounding box is scaled (across
# and up separately) and moved so its 4 edges lie on the Shell padding grid of the map (padding 8:
# lines every 8 px from UV 0, like an 8 px checker): size a whole multiple of the padding, the box
# put on the grid line nearest its old place (moves at most half a padding). Shells that overlap move as one block when
# "Overlapping shells move as one block" is on, so a stack is scaled as one box.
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

from UVMaxPower.UVMaxPower_Shells import _plural, _read_all, _selected_meshes, build_clusters
from UVMaxPower.Layout.Layout_CheckPadding import _ranges, _scope

EPS = 1e-3     # px: a side already this close to a multiple is left alone (UVs are float32)


def _snap(size_px, step):
    """Nearest whole multiple of step (at least one step)."""
    return max(1, int(round(size_px / step))) * step


def snap_padding(padding_px=8, map_size=2048, auto=True):
    """Scale the selected shells (whole shells of the selected components; objects: all their
    shells) so their bounding boxes measure whole multiples of padding_px pixels of map_size.
    Returns a message for the command line."""
    step = float(padding_px)
    if step <= 0:
        return "Snap to Padding: Shell padding is 0, nothing to snap to."
    if not _selected_meshes():
        return "Select UV shells (or meshes) to snap."
    meshes, keep = _scope()
    data, shells = _read_all(meshes)
    if keep is not None:
        shells = [s for s in shells if keep(s)]
    if not shells:
        return "Select UV shells (or meshes) to snap."
    size = float(map_size)
    changed = same = 0
    for cl in build_clusters(shells, data, groups=None, auto=bool(auto)):
        us, vs = [], []
        by_mesh = {}
        for s in cl:
            _fn, mu, mv = data[s.mesh]
            us.extend(mu[i] for i in s.uvs)
            vs.extend(mv[i] for i in s.uvs)
            by_mesh.setdefault(s.mesh, set()).update(s.uvs)
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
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
    msg = "Snap to Padding: %s snapped to the %g px grid" % (_plural(changed, "block"), step)
    if same:
        msg += ", %d already fit" % same
    return msg + "."
