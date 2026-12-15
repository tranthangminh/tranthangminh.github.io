# UV Max Power - entry points called by the MEL UI (UVMaxPowerLib.mel: UVMP_Python).
# Runs on Python 2 (Maya 2018) and Python 3. UVMaxPower is a package in MAX_Collections (put on
# sys.path): the shared modules next to this file (UVMaxPower_*.py), one folder per tab (Unwrap,
# GroupPin, Layout, Texel) with one file per feature, named Header_Feature.py.
# Every call checks the files' modified times; when one changed, all parts are reloaded in the
# order below (a part only imports parts above it), so edits work without restarting Maya.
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

import importlib
import os
import sys

_PARTS = ("UVMaxPower.UVMaxPower_Shells",
          "UVMaxPower.UVMaxPower_Similar",
          "UVMaxPower.UVMaxPower_WriteUV",
          "UVMaxPower.UVMaxPower_MeshData",
          "UVMaxPower.UVMaxPower_Blocks",
          "UVMaxPower.Layout.Layout_MaxRaster",
          "UVMaxPower.Layout.Layout_MaxTighten",
          "UVMaxPower.Layout.Layout_MaxSearch",
          "UVMaxPower.Layout.SelectionInfo_Measure",
          "UVMaxPower.Layout.LayoutResult_Choices",
          "UVMaxPower.Layout.Layout_Run",
          "UVMaxPower.Layout.Layout_FitFree",
          "UVMaxPower.Layout.Layout_CheckPadding",
          "UVMaxPower.Layout.Layout_SnapPadding",
          "UVMaxPower.Layout.Layout_Align",
          "UVMaxPower.Layout.Layout_MoveSnap",
          "UVMaxPower.GroupPin.GroupPin_Sets",
          "UVMaxPower.GroupPin.GroupPin_SelectFollow",
          "UVMaxPower.GroupPin.AutoGroup_Overlapping",
          "UVMaxPower.Unwrap.AutoUnwrap_Unfold",
          "UVMaxPower.Unwrap.AutoUnwrap_SewSoft",
          "UVMaxPower.Unwrap.AutoUnwrap_CloseSlits",
          "UVMaxPower.Unwrap.AutoUnwrap_Mirror",
          "UVMaxPower.Unwrap.StackPack_StackSimilar",
          "UVMaxPower.Unwrap.AutoUnwrap_Orient",
          "UVMaxPower.Unwrap.StackPack_Unstack",
          "UVMaxPower.Unwrap.StackPack_PackMeshes",
          "UVMaxPower.Unwrap.Straighten_GridShells",
          "UVMaxPower.Unwrap.Straighten_Border",
          "UVMaxPower.Unwrap.Unwrap_PlanarFromCamera",
          "UVMaxPower.Unwrap.Unwrap_UnfoldInside",
          "UVMaxPower.Unwrap.Unwrap_SoftenInnerEdges",
          "UVMaxPower.Unwrap.KeepStraight_Solver", "UVMaxPower.Unwrap.KeepStraight_Straighten",
          "UVMaxPower.Texel.Texel_Measure",
          "UVMaxPower.Check.Check_Run")
# the MAX packer needs numpy (Maya 2022+); without it only those parts are missing
_NUMPY_PARTS = ("UVMaxPower.Layout.Layout_MaxRaster", "UVMaxPower.Layout.Layout_MaxTighten",
                "UVMaxPower.Layout.Layout_MaxSearch")
_STAMPS = {}
_MODS = {}


def _root():
    """MAX_Collections (the folder holding the UVMaxPower package), put on sys.path."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.append(root)
    return root


def _file(name):
    return os.path.join(_root(), *name.split(".")) + ".py"


def _parts():
    """{short name: module} of the parts, reloaded (all, in order) when a file changed."""
    stamps = {}
    for name in _PARTS:
        try:
            stamps[name] = os.path.getmtime(_file(name))
        except OSError:
            stamps[name] = None
    if stamps != _STAMPS or not _MODS:
        reload_fn = getattr(importlib, "reload", None) or reload  # noqa: F821 (Python 2 builtin)
        mods = {}
        for name in _PARTS:
            old = sys.modules.get(name)
            try:
                mod = importlib.import_module(name)
                if old is not None:
                    mod = reload_fn(mod)
            except ImportError:
                if name in _NUMPY_PARTS:
                    continue
                raise
            mods[name.rsplit(".", 1)[-1]] = mod
        _MODS.clear()
        _MODS.update(mods)
        _STAMPS.clear()
        _STAMPS.update(stamps)
    # the plugin command (UVMaxPower_SetUVsPlugin.py) reads core._PENDING when it cannot find the writer
    globals()["_PENDING"] = _MODS["UVMaxPower_WriteUV"]._PENDING
    return _MODS


def __getattr__(name):
    """core.<anything of a part> works too (Python 3.7+), e.g. core.read_mesh in scripts / tests."""
    if name.startswith("__"):
        raise AttributeError(name)
    for mod in _parts().values():
        if hasattr(mod, name):
            return getattr(mod, name)
    raise AttributeError(name)


# ---------------------------------------------------------------- called by the MEL UI
def run_layout(*args, **kwargs):
    return _parts()["Layout_Run"].run_layout(*args, **kwargs)


def layout(*args, **kwargs):
    return _parts()["Layout_Run"].layout(*args, **kwargs)


def fit_free(*args, **kwargs):
    return _parts()["Layout_FitFree"].fit_free(*args, **kwargs)


def auto_grid(*args, **kwargs):
    return _parts()["Layout_Run"].auto_grid(*args, **kwargs)


def select_overlaps(*args, **kwargs):
    return _parts()["AutoGroup_Overlapping"].select_overlaps(*args, **kwargs)


def set_stats(*args, **kwargs):
    return _parts()["GroupPin_Sets"].set_stats(*args, **kwargs)


def assign_shells(*args, **kwargs):
    return _parts()["GroupPin_Sets"].assign_shells(*args, **kwargs)


def refresh(*args, **kwargs):
    return _parts()["GroupPin_SelectFollow"].refresh(*args, **kwargs)


def on_selection(*args, **kwargs):
    return _parts()["GroupPin_SelectFollow"].on_selection(*args, **kwargs)


def choices_info(*args, **kwargs):
    return _parts()["LayoutResult_Choices"].choices_info(*args, **kwargs)


def apply_choice(*args, **kwargs):
    return _parts()["LayoutResult_Choices"].apply_choice(*args, **kwargs)


def info(*args, **kwargs):
    return _parts()["SelectionInfo_Measure"].info(*args, **kwargs)


def sew_soft(*args, **kwargs):
    return _parts()["AutoUnwrap_SewSoft"].sew_soft(*args, **kwargs)


def unfold_meshes(*args, **kwargs):
    return _parts()["AutoUnwrap_Unfold"].unfold_meshes(*args, **kwargs)


def close_slits(*args, **kwargs):
    return _parts()["AutoUnwrap_CloseSlits"].close_slits(*args, **kwargs)


def mirror_uvs(*args, **kwargs):
    return _parts()["AutoUnwrap_Mirror"].mirror_uvs(*args, **kwargs)


def orient_shells(*args, **kwargs):
    return _parts()["AutoUnwrap_Orient"].orient_shells(*args, **kwargs)


def stack_similar(*args, **kwargs):
    return _parts()["StackPack_StackSimilar"].stack_similar(*args, **kwargs)


def pack_shells(*args, **kwargs):
    return _parts()["StackPack_Unstack"].pack_shells(*args, **kwargs)


# Stack Similar button: only the shells the selection touches (a mesh selected as an object: all).
# Step 10 only (15/12): step 11 (orient the stacks) turned shells of a layout made by hand.
def stack_selected(meshes, scale=False, mirror=False):
    """Stack Similar button: step 10 on the picked shells (moved onto their twin, never turned). Returns
    'stacked' ('' on error), then
    on a 2nd line the UVs of the shells that were stacked (each one and its twin), to select."""
    parts = _parts()
    picked = parts["StackPack_StackSimilar"].picked_uvs(meshes)
    n = parts["StackPack_StackSimilar"].stack_similar(meshes, picked=picked, scale=scale, mirror=mirror)
    from UVMaxPower.UVMaxPower_MeshData import _uv_ranges
    comps = [c for mesh, ids in parts["StackPack_StackSimilar"].LAST.items() if ids for c in _uv_ranges(mesh, ids)]
    return n + "\n" + " ".join(comps)


def unstack_selected(*args, **kwargs):
    return _parts()["StackPack_Unstack"].unstack_selected(*args, **kwargs)


def grid_layout(*args, **kwargs):
    return _parts()["StackPack_PackMeshes"].grid_layout(*args, **kwargs)


def straighten_selected(*args, **kwargs):
    return _parts()["Straighten_GridShells"].straighten_selected(*args, **kwargs)


def straighten_grids(*args, **kwargs):
    return _parts()["Straighten_GridShells"].straighten_grids(*args, **kwargs)


def straighten_border_rect(*args, **kwargs):
    return _parts()["Straighten_Border"].straighten_border_rect(*args, **kwargs)


def soften_inner_edges(*args, **kwargs):
    return _parts()["Unwrap_SoftenInnerEdges"].soften_inner_edges(*args, **kwargs)


def unfold_inside(*args, **kwargs):
    return _parts()["Unwrap_UnfoldInside"].unfold_inside(*args, **kwargs)


def planar_from_camera(*args, **kwargs):
    return _parts()["Unwrap_PlanarFromCamera"].planar_from_camera(*args, **kwargs)


def straighten_locked(*args, **kwargs):
    return _parts()["KeepStraight_Straighten"].straighten_locked(*args, **kwargs)


def keep_add(*args, **kwargs):
    return _parts()["KeepStraight_Straighten"].keep_add(*args, **kwargs)


def keep_remove(*args, **kwargs):
    return _parts()["KeepStraight_Straighten"].keep_remove(*args, **kwargs)


def keep_rows(*args, **kwargs):
    return _parts()["KeepStraight_Straighten"].keep_rows(*args, **kwargs)


def keep_lit(*args, **kwargs):
    return _parts()["KeepStraight_Straighten"].keep_lit(*args, **kwargs)


def texel_live(*args, **kwargs):
    return _parts()["Texel_Measure"].texel_live(*args, **kwargs)


def texel_select_range(*args, **kwargs):
    return _parts()["Texel_Measure"].texel_select_range(*args, **kwargs)


def texel_now(*args, **kwargs):
    return _parts()["Texel_Measure"].texel_now(*args, **kwargs)


def texel_set(*args, **kwargs):
    return _parts()["Texel_Measure"].texel_set(*args, **kwargs)


def check_padding(*args, **kwargs):
    return _parts()["Layout_CheckPadding"].check_padding(*args, **kwargs)


def check_rows(*args, **kwargs):
    return _parts()["Check_Run"].check_rows(*args, **kwargs)


def check_select(*args, **kwargs):
    return _parts()["Check_Run"].check_select(*args, **kwargs)


def check_fix(*args, **kwargs):
    return _parts()["Check_Run"].check_fix(*args, **kwargs)


def clean_sets(*args, **kwargs):
    return _parts()["Check_Run"].clean_sets(*args, **kwargs)


def snap_padding(*args, **kwargs):
    return _parts()["Layout_SnapPadding"].snap_padding(*args, **kwargs)


def align_blocks(*args, **kwargs):
    return _parts()["Layout_Align"].align_blocks(*args, **kwargs)


def move_snap(*args, **kwargs):
    return _parts()["Layout_MoveSnap"].move_snap(*args, **kwargs)


def move_snap_watch(*args, **kwargs):
    return _parts()["Layout_MoveSnap"].move_snap_watch(*args, **kwargs)


def texel_heat(*args, **kwargs):
    return _parts()["Texel_Measure"].texel_heat(*args, **kwargs)


# ---------------------------------------------------------------- panel looks (Qt)
def _qt():
    """(QtWidgets, wrap(ptr, cls)) for this Maya (PySide6 / PySide2), None without Qt."""
    try:
        from PySide6 import QtWidgets
        from shiboken6 import wrapInstance
    except ImportError:
        try:
            from PySide2 import QtWidgets
            from shiboken2 import wrapInstance
        except ImportError:
            return None
    try:
        to_int = long  # noqa: F821 (Python 2)
    except NameError:
        to_int = int
    return QtWidgets, (lambda ptr, cls: wrapInstance(to_int(ptr), cls))


def icon_pair(first, second, path, size=32):
    """One button icon from two of Maya's icons (resource names, e.g. 'polyCutUV.png'), drawn on the
    diagonal: `first` top left, `second` bottom right, each 2/3 of the square. Drawn from this Maya's
    own icons each time the panel is made, saved as PNG at `path`. Returns path, "" when a Maya icon
    is missing or there is no Qt (the button then keeps its text only)."""
    try:
        from PySide6 import QtCore, QtGui
    except ImportError:
        try:
            from PySide2 import QtCore, QtGui
        except ImportError:
            return ""
    a, b = QtGui.QPixmap(":/" + first), QtGui.QPixmap(":/" + second)
    if a.isNull() or b.isNull():
        return ""
    part = int(round(size * 2 / 3.0))
    image = QtGui.QImage(size, size, QtGui.QImage.Format_ARGB32)
    image.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(image)
    painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
    painter.drawPixmap(QtCore.QRect(0, 0, part, part), a)
    painter.drawPixmap(QtCore.QRect(size - part, size - part, part, part), b)
    painter.end()
    return path if image.save(path, "PNG") else ""


def one_line_labels(names):
    """Text controls (names) that stay ONE line and never ask the panel for width. Word wrap off: a
    wrapping label reports the height it would need at its smallest width (30-45 px for 18 px rows,
    measured in Maya 2027) and Maya's layouts made the frame that tall, so empty space showed under
    the rows. Width policy Ignored: a long text is cut at the edge (the tooltip has all of it)
    instead of widening the panel. Set once when the labels are made; nothing is measured, nothing
    runs on resize. Returns how many labels were set."""
    qt = _qt()
    if qt is None:
        return 0
    QtWidgets, wrap = qt
    import maya.OpenMayaUI as omui
    policy = getattr(QtWidgets.QSizePolicy, "Policy", QtWidgets.QSizePolicy)
    done = 0
    for name in names:
        ptr = omui.MQtUtil.findControl(name)
        if not ptr or not wrap(ptr, QtWidgets.QWidget).inherits("QLabel"):
            continue
        label = wrap(ptr, QtWidgets.QLabel)
        label.setWordWrap(False)
        sp = label.sizePolicy()
        sp.setHorizontalPolicy(policy.Ignored)
        label.setSizePolicy(sp)
        label.setMinimumWidth(0)
        label.updateGeometry()
        done += 1
    return done


def tab_height(layout, height=24):
    """Taller tabs on the panel's tabLayout (like MAX Collections): a style sheet on its tab bar
    only. Found by its labels without '&' and spaces ('Group && Pin' is shown as 'Group & Pin', so
    an exact match missed it before); the bar of a
    scrollable tabLayout may sit next to the layout's widget, so its parents are searched too.
    Returns 1 when done, 0 when the bar is not there (yet)."""
    qt = _qt()
    if qt is None:
        return 0
    QtWidgets, wrap = qt
    import maya.cmds as cmds
    import maya.OpenMayaUI as omui
    ptr = omui.MQtUtil.findLayout(layout)
    if not ptr:
        return 0
    node = wrap(ptr, QtWidgets.QWidget)
    def plain(text):
        return text.replace("&", "").replace(" ", "")

    labels = [plain(x) for x in cmds.tabLayout(layout, query=True, tabLabel=True) or []]
    for _ in range(4):
        if node is None:
            break
        bars = node.findChildren(QtWidgets.QTabBar)
        if isinstance(node, QtWidgets.QTabBar):
            bars.insert(0, node)
        for bar in bars:
            if [plain(bar.tabText(i)) for i in range(bar.count())] == labels:
                bar.setStyleSheet("QTabBar::tab { min-height: %dpx; }" % int(height))
                return 1
        node = node.parentWidget()
    return 0
