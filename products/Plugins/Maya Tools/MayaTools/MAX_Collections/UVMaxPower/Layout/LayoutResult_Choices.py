# UV Max Power - the results the MAX packer keeps (up to 5): pulled tight when picked,
# thumbnails (Qt), applied as one undo step. Python 2 and 3 (thumbnails need PySide).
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

import maya.cmds as cmds
import maya.api.OpenMaya as om

from UVMaxPower.UVMaxPower_Shells import _dag, _poly_area, _unique_shells, texel_density, texel_text
from UVMaxPower.UVMaxPower_WriteUV import _write


# ---------------------------------------------------------------- the 5 results of the MAX packer
# Layout keeps up to 5 different results (the best first). They stay until the next Layout or
# until Maya closes; the panel shows a thumbnail of each and apply_choice() writes one (one undo
# step). Only the first is pulled tight right away, the others when they are picked.
_CHOICES = {}
CHANGED = 1e-5      # a UV further than this from where the Layout / last pick put it: edited since


def _finish_choice(k, raster, deadline, bar=None):
    """Pull result k tight (real outlines, exact padding) once, measure it, return its dict."""
    st = _CHOICES
    item = st["items"][k]
    if item["final"] is None:
        final, rounds = raster.tighten(st["clusters"], item["raw"], st["movable"], st["pins"], st["pad_uv"],
                                       st["mar_uv"], deadline, allow_scale=not st["pins"], bar=bar)
        reach = max(4.0 * st["pad_uv"], 4.0 / st["map_size"])
        gmin, gmed = raster.gap_stats(st["clusters"], final, st["movable"], st["pins"], reach)
        item.update(final=final, rounds=rounds,
                    gap_min=None if gmin is None else gmin * st["map_size"],
                    gap_med=None if gmed is None else gmed * st["map_size"],
                    # stacked copies found on the old UVs (rounding on moved UVs could split them)
                    coverage=sum(_poly_area(s, final) for c in st["clusters"] for s in _unique_shells(c, st["pos"])))
    return item


def _qt_gui():
    try:
        from PySide6 import QtCore, QtGui
    except ImportError:
        try:
            from PySide2 import QtCore, QtGui
        except ImportError:
            return None, None
    return QtCore, QtGui


def _thumbnail(path, clusters, pos_ref, newpos, size=112):
    """PNG of a layout: the 0-1 tile, every mesh in its own colour. False without Qt."""
    import colorsys
    QtCore, QtGui = _qt_gui()
    if QtGui is None:
        return False
    meshes = sorted(set(s.mesh for c in clusters for s in c))
    colours = {}
    for k, m in enumerate(meshes):
        r, g, b = colorsys.hsv_to_rgb((k * 0.618) % 1.0, 0.55, 0.95)
        colours[m] = QtGui.QColor(int(r * 255), int(g * 255), int(b * 255))
    img = QtGui.QImage(size, size, QtGui.QImage.Format_RGB32)
    img.fill(QtGui.QColor(43, 43, 43))
    painter = QtGui.QPainter(img)
    painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
    painter.setPen(QtCore.Qt.NoPen)
    for c in clusters:
        for s in _unique_shells(c, pos_ref):
            painter.setBrush(colours[s.mesh])
            for _face, uvs in s.faces:
                pts = []
                for uv in uvs:
                    u, v = newpos.get((s.mesh, uv), pos_ref[(s.mesh, uv)])
                    pts.append(QtCore.QPointF(u * size, (1.0 - v) * size))
                painter.drawPolygon(QtGui.QPolygonF(pts))
    painter.end()
    return bool(img.save(path))


def _choice_thumbnails():
    """Thumbnails of the kept results in Maya's temp folder (new names each Layout: Maya caches
    images by file name). Older ones are deleted."""
    import glob
    import os
    import time
    folder = cmds.internalVar(userTmpDir=True)
    for old in glob.glob(os.path.join(folder, "UVMP_choice_*.png")):
        try:
            os.remove(old)
        except OSError:
            pass
    stamp = int(time.time() * 1000) % 100000000
    st = _CHOICES
    for k, item in enumerate(st.get("items", [])):
        path = os.path.join(folder, "UVMP_choice_%d_%d.png" % (stamp, k + 1)).replace("\\", "/")
        try:
            ok = _thumbnail(path, st["clusters"], st["pos"], item["final"] or item["raw"])
        except Exception as exc:     # a thumbnail must never break the layout
            print("UV Max Power: no thumbnail (%s)" % exc)
            ok = False
        item["thumb"] = path if ok else ""


def _padded(item):
    """+ Padding coverage of a kept result at its positions (pulled tight when it was, else as
    the grid placed it), kept on the item. Falls back to the plain coverage without numpy."""
    if item.get("padded") is None:
        st = _CHOICES
        pos = item["final"] or item["raw"]
        uvs = {}
        for (m, uv), (u, v) in pos.items():
            us, vs = uvs.setdefault(m, ({}, {}))
            us[uv] = u
            vs[uv] = v
        from UVMaxPower.Layout.SelectionInfo_Measure import coverage
        pad_px, mar_px = st["pad_uv"] * st["map_size"], st["mar_uv"] * st["map_size"]
        item["padded"] = coverage(st["clusters"], pad_px, mar_px, st["map_size"], uvs)[1]
    return item["padded"] if item["padded"] is not None else item["coverage"]


def choices_info():
    """For the panel: one line per kept result 'number<TAB>+ Padding %<TAB>thumbnail<TAB>1 if applied'."""
    st = _CHOICES
    lines = []
    for k, item in enumerate(st.get("items", [])):
        lines.append("%d\t%.1f\t%s\t%d" % (k + 1, _padded(item) * 100.0, item.get("thumb", ""),
                                           1 if st.get("current") == k else 0))
    return "\n".join(lines)


def apply_choice(number):
    """Write kept result `number` (1-5) to the UVs, one undo step. Rows for the Result frame."""
    import time
    st = _CHOICES
    k = int(number) - 1
    if not st.get("items") or not 0 <= k < len(st["items"]):
        return "Error\tNo layout result to pick (run Layout first)."
    for m, n in st["meshes"].items():
        try:
            same = om.MFnMesh(_dag(m)).numUVs() == n
        except RuntimeError:
            same = False
        if not same:
            return "Error\tThe UVs of %s changed since the Layout: run Layout again." % m.split("|")[-1]
    current = {}
    for m in st["meshes"]:
        fn = om.MFnMesh(_dag(m))
        us, vs = fn.getUVs(fn.currentUVSetName())
        current[m] = (us, vs)
    # The kept results hold every UV of the shells as they were at the Layout. UVs edited since
    # (Straighten, Unfold, a hand move...) would jump back: the results are dropped instead.
    for (m, uv), (u, v) in st.get("written", {}).items():
        us, vs = current[m]
        if abs(us[uv] - u) > CHANGED or abs(vs[uv] - v) > CHANGED:
            _CHOICES.clear()
            return "Error\tThe UVs changed since the Layout (moved, unfolded, straightened...): its results " \
                   "are dropped so the old UVs do not come back. Run Layout again."
    raster = _packer()
    item = _finish_choice(k, raster, time.time() + 8.0)
    old = {}
    for (m, uv) in item["final"]:
        us, vs = current[m]
        old[(m, uv)] = (us[uv], vs[uv])
    _write(item["final"], old)
    st["current"] = k
    st["written"] = dict(item["final"])
    rows = [("Result", "#%d of %d" % (k + 1, len(st["items"])))]
    from UVMaxPower.Layout.SelectionInfo_Measure import coverage, coverage_rows
    pad_px, mar_px = st["pad_uv"] * st["map_size"], st["mar_uv"] * st["map_size"]
    measured = coverage(st["clusters"], pad_px, mar_px, st["map_size"])
    cover = coverage_rows(st["clusters"], pad_px, mar_px, st["map_size"], measured=measured)
    if cover:
        rows.extend(cover)
        item["coverage"] = measured[0]
        item["padded"] = measured[1]         # thumbnail label = the + Padding row
    else:
        rows.append(("Coverage", "%.1f%%" % (item["coverage"] * 100.0)))
    if item.get("gap_min") is not None:
        rows.append(("Gap", "min %.1f px, typical %.1f px" % (item["gap_min"], item["gap_med"])))
    rows.append(("Texel", texel_text(texel_density(st["clusters"], st["map_size"]))))
    return "\n".join("%s\t%s" % r for r in rows)

class _Packer(object):
    """The MAX packer's functions from its three files (search, grid, exact slide)."""


def _packer():
    from UVMaxPower.Layout import Layout_MaxRaster
    from UVMaxPower.Layout import Layout_MaxSearch
    from UVMaxPower.Layout import Layout_MaxTighten
    p = _Packer()
    p.pack = Layout_MaxSearch.pack
    p.grid_params = Layout_MaxRaster.grid_params
    p.tighten = Layout_MaxTighten.tighten
    p.gap_stats = Layout_MaxTighten.gap_stats
    return p
