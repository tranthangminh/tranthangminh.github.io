# UV Max Power - entry points called by the MEL UI (UVMaxPowerLib.mel: UVMP_Python).
# Runs on Python 2 (Maya 2018) and Python 3. UVMaxPower is a package in MAX_Collections (put on
# sys.path): the shared modules next to this file (UVMaxPower_*.py), one folder per tab (Unwrap,
# GroupPin, Layout) with one file per feature, named Header_Feature.py.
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
          "UVMaxPower.UVMaxPower_WriteUV",
          "UVMaxPower.UVMaxPower_MeshData",
          "UVMaxPower.Layout.Layout_MaxRaster",
          "UVMaxPower.Layout.Layout_MaxTighten",
          "UVMaxPower.Layout.Layout_MaxSearch",
          "UVMaxPower.Layout.SelectionInfo_Measure",
          "UVMaxPower.Layout.LayoutResult_Choices",
          "UVMaxPower.Layout.Layout_Run",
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
          "UVMaxPower.Unwrap.KeepStraight_Solver", "UVMaxPower.Unwrap.KeepStraight_Straighten")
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


# ---------------------------------------------------------------- panel looks (Qt)
def _qt():
    """(QtCore, QtWidgets, wrapInstance, getCppPointer) or None without PySide."""
    try:
        from PySide6 import QtCore, QtWidgets
        from shiboken6 import wrapInstance, getCppPointer
    except ImportError:
        try:
            from PySide2 import QtCore, QtWidgets
            from shiboken2 import wrapInstance, getCppPointer
        except ImportError:
            return None
    return QtCore, QtWidgets, wrapInstance, getCppPointer


def _layout_widget(layout):
    qt = _qt()
    if qt is None:
        return None
    import maya.OpenMayaUI as omui
    try:
        long_int = long  # noqa: F821 (Python 2)
    except NameError:
        long_int = int
    ptr = omui.MQtUtil.findLayout(layout)
    return qt[2](long_int(ptr), qt[1].QWidget) if ptr else None


def _fit_now(widget):
    """One pass over the labels under `widget`: every text at the top-left (Maya centres it
    vertically), and every wrapping label (text -ww 1) as tall as Qt says its text needs at its
    real width - so text longer than the width goes on to the next line, and back when wider.
    The height is set through Maya (text -h, and its rowLayout), Maya's layouts ignore Qt's."""
    qt = _qt()
    if qt is None or widget is None:
        return 0
    QtCore, QtWidgets, _wrap, get_ptr = qt
    import maya.cmds as cmds
    import maya.OpenMayaUI as omui
    changed = 0
    for label in widget.findChildren(QtWidgets.QLabel):
        label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop)
        if not label.wordWrap() or not label.isVisible() or label.width() < 20:
            continue
        need = max(16, label.heightForWidth(label.width()) + 2)
        if abs(need - label.height()) < 2:
            continue
        path = omui.MQtUtil.fullName(int(get_ptr(label)[0]))
        if not path or not cmds.text(path, exists=True):
            continue
        cmds.text(path, edit=True, height=need)
        parent = path.rsplit("|", 1)[0]
        if cmds.rowLayout(parent, exists=True):
            cmds.rowLayout(parent, edit=True, height=need)
        changed += 1
    return changed


def fit_rows(layout):
    """Wrapping labels under this layout follow its width (see _fit_now): fitted once Maya has
    laid them out, then again whenever the layout's width changes (a Qt event filter, child of
    the layout's widget, so it goes away with the panel; installed once per widget)."""
    widget = _layout_widget(layout)
    if widget is None:
        return 0
    QtCore = _qt()[0]
    import maya.utils

    if not widget.property("uvmpFit"):
        class _WidthWatch(QtCore.QObject):
            def __init__(self, parent):
                super(_WidthWatch, self).__init__(parent)
                self.width = -1
                self.waiting = False

            def run(self):
                self.waiting = False
                try:
                    _fit_now(self.parent())
                except RuntimeError:       # the panel was closed meanwhile
                    pass

            def eventFilter(self, obj, event):
                if event.type() == QtCore.QEvent.Resize and obj.width() != self.width:
                    self.width = obj.width()
                    if not self.waiting:      # once per burst of resizes, when Maya is idle
                        self.waiting = True
                        maya.utils.executeDeferred(self.run)
                return False

        watch = _WidthWatch(widget)
        widget.installEventFilter(watch)
        widget.setProperty("uvmpFit", True)
    def later():
        try:
            _fit_now(widget)
        except RuntimeError:               # the panel was closed meanwhile
            pass
    # new rows get their real width on Maya's next layout pass: fit when idle, and once more a
    # moment later in case that pass came after
    maya.utils.executeDeferred(later)
    QtCore.QTimer.singleShot(150, later)
    return 1



def tab_height(layout, height=24):
    """Taller tabs on the panel's tabLayout (like MAX Collections): a style sheet on its tab bar
    only. Found by its labels without '&' and spaces ('Group && Pin' is shown as 'Group & Pin', so
    an exact match missed it before); the bar of a
    scrollable tabLayout may sit next to the layout's widget, so its parents are searched too.
    Returns 1 when done, 0 when the bar is not there (yet)."""
    try:
        from PySide6 import QtWidgets
        from shiboken6 import wrapInstance
    except ImportError:
        try:
            from PySide2 import QtWidgets
            from shiboken2 import wrapInstance
        except ImportError:
            return 0
    import maya.cmds as cmds
    import maya.OpenMayaUI as omui
    try:
        long_int = long  # noqa: F821 (Python 2)
    except NameError:
        long_int = int
    ptr = omui.MQtUtil.findLayout(layout)
    if not ptr:
        return 0
    node = wrapInstance(long_int(ptr), QtWidgets.QWidget)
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
