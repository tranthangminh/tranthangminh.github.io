# MAX UV Groups - entry points called by the MEL UI (MAX_UVGroupsLib.mel: MAXUVG_Python).
# Runs on Python 2 (Maya 2018) and Python 3. The work is split over these files (lower ones use
# the upper ones only; each sits in the folder of its tab, shared ones in Common/):
#   max_uvgroups_shells    UV shells, overlap tests, blocks (clusters), areas, selection helpers
#   max_uvgroups_write     writing UVs as one undo step (+ max_uvgroups_cmd.py, the plugin command)
#   max_uvgroups_raster    MAX packer: the grid, placing pieces, one pass        (numpy)
#   max_uvgroups_tighten   MAX packer: exact gaps after the grid                 (numpy)
#   max_uvgroups_search    MAX packer: scale search, mutations, tiers, results   (numpy)
#   max_uvgroups_sets      groups / pins, list counts, selection follower, overlap check
#   max_uvgroups_info      Coverage / + Padding (also for Result), the UV Info tab
#   max_uvgroups_choices   the kept results of the MAX packer, thumbnails
#   max_uvgroups_layout    Layout (MAX packers, or Maya's u3dLayout for Smart / Maya)
#   max_uvgroups_unwrap    Unwrap tab: sew soft edges back as a tree (no closed loops), straighten
#                          grid shells, orient, stack, mirror, blocks
# Every call checks the files' modified times; when one changed, all parts are reloaded in that
# order (later parts copy names of earlier ones), so edits work without restarting Maya.
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put the tool's folders on sys.path,
    # then load the whole tool and open it (MAX_UVGroupsLib.mel). Imported as a module: skipped.
    import os as _os
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/UV_MaxPower"
    for _p in [_root] + [_os.path.join(_root, _f) for _f in ("Common", "Groups", "Layout", "Info", "Unwrap")]:
        if _p not in _sys.path:
            _sys.path.append(_p)
    _mel.eval('source "' + _root + '/MAX_UVGroupsLib.mel"')

import importlib
import os
import sys

_PARTS = ("max_uvgroups_shells", "max_uvgroups_write", "max_uvgroups_raster", "max_uvgroups_tighten",
          "max_uvgroups_search", "max_uvgroups_sets", "max_uvgroups_info", "max_uvgroups_choices",
          "max_uvgroups_layout", "max_uvgroups_unwrap")
_NUMPY_PARTS = ("max_uvgroups_raster", "max_uvgroups_tighten", "max_uvgroups_search")
# the folder of each part (next to this file); a tab's MEL files sit in the same folder
_FOLDERS = ("Common", "Groups", "Layout", "Info", "Unwrap")
_FOLDER_OF = {"max_uvgroups_shells": "Common", "max_uvgroups_write": "Common",
              "max_uvgroups_raster": "Layout", "max_uvgroups_tighten": "Layout",
              "max_uvgroups_search": "Layout", "max_uvgroups_choices": "Layout",
              "max_uvgroups_layout": "Layout", "max_uvgroups_sets": "Groups",
              "max_uvgroups_info": "Info", "max_uvgroups_unwrap": "Unwrap"}
_STAMPS = {}
_MODS = {}


def _here():
    """This file's folder; it and the part folders are put on sys.path (the parts import each
    other by their plain names)."""
    here = os.path.dirname(os.path.abspath(__file__))
    for p in [here] + [os.path.join(here, f) for f in _FOLDERS]:
        if p not in sys.path:
            sys.path.append(p)
    return here


def _same_dir(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _parts():
    """{name: module} of the parts, reloaded (all, in order) when a file changed."""
    here = _here()
    stamps = {}
    for name in _PARTS:
        try:
            stamps[name] = os.path.getmtime(os.path.join(here, _FOLDER_OF[name], name + ".py"))
        except OSError:
            stamps[name] = None
    if stamps != _STAMPS or not _MODS:
        reload_fn = getattr(importlib, "reload", None) or reload  # noqa: F821 (Python 2 builtin)
        mods = {}
        for name in _PARTS:
            old = sys.modules.get(name)
            # loaded from another folder (before the files moved into subfolders): import anew
            if old is not None and not _same_dir(os.path.dirname(getattr(old, "__file__", "") or "."),
                                                 os.path.join(here, _FOLDER_OF[name])):
                del sys.modules[name]
                old = None
            try:
                mod = importlib.import_module(name)
                if old is not None:
                    mod = reload_fn(mod)
            except ImportError:
                if name in _NUMPY_PARTS:     # no numpy (Maya 2018-2021): only the MAX packer is missing
                    continue
                raise
            mods[name] = mod
        _MODS.clear()
        _MODS.update(mods)
        _STAMPS.clear()
        _STAMPS.update(stamps)
    # the plugin command (max_uvgroups_cmd.py, maybe loaded by an older version) reads core._PENDING
    globals()["_PENDING"] = _MODS["max_uvgroups_write"]._PENDING
    return _MODS


def _fresh(name):
    """A part (or another module next to this file), up to date."""
    mods = _parts()
    if name in mods:
        return mods[name]
    _here()
    return importlib.import_module(name)


def __getattr__(name):
    """core.<anything of a part> still works (Python 3.7+), e.g. core.read_mesh in scripts / tests."""
    if name.startswith("__"):
        raise AttributeError(name)
    for mod in _parts().values():
        if hasattr(mod, name):
            return getattr(mod, name)
    raise AttributeError(name)


# ---------------------------------------------------------------- called by the MEL UI
def run_layout(*args, **kwargs):
    return _parts()["max_uvgroups_layout"].run_layout(*args, **kwargs)


def layout(*args, **kwargs):
    return _parts()["max_uvgroups_layout"].layout(*args, **kwargs)


def auto_grid(*args, **kwargs):
    return _parts()["max_uvgroups_layout"].auto_grid(*args, **kwargs)


def select_overlaps(*args, **kwargs):
    return _parts()["max_uvgroups_sets"].select_overlaps(*args, **kwargs)


def set_stats(*args, **kwargs):
    return _parts()["max_uvgroups_sets"].set_stats(*args, **kwargs)


def assign_shells(*args, **kwargs):
    return _parts()["max_uvgroups_sets"].assign_shells(*args, **kwargs)


def refresh(*args, **kwargs):
    return _parts()["max_uvgroups_sets"].refresh(*args, **kwargs)


def on_selection(*args, **kwargs):
    return _parts()["max_uvgroups_sets"].on_selection(*args, **kwargs)


def choices_info(*args, **kwargs):
    return _parts()["max_uvgroups_choices"].choices_info(*args, **kwargs)


def apply_choice(*args, **kwargs):
    return _parts()["max_uvgroups_choices"].apply_choice(*args, **kwargs)


def info(*args, **kwargs):
    return _parts()["max_uvgroups_info"].info(*args, **kwargs)


def sew_soft(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].sew_soft(*args, **kwargs)


def mirror_uvs(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].mirror_uvs(*args, **kwargs)


def grid_layout(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].grid_layout(*args, **kwargs)


def orient_shells(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].orient_shells(*args, **kwargs)


def stack_similar(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].stack_similar(*args, **kwargs)


def pack_shells(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].pack_shells(*args, **kwargs)


def unfold_meshes(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].unfold_meshes(*args, **kwargs)


def close_slits(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].close_slits(*args, **kwargs)


def straighten_selected(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].straighten_selected(*args, **kwargs)


def straighten_grids(*args, **kwargs):
    return _parts()["max_uvgroups_unwrap"].straighten_grids(*args, **kwargs)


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

    if not widget.property("maxuvgFit"):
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
        widget.setProperty("maxuvgFit", True)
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


def align_top(layout):
    """Old name of fit_rows (kept for a panel built by the previous version)."""
    return fit_rows(layout)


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
