# -*- coding: utf-8 -*-
# MAX Shortcut Master - ui_table: the 3-column table (Key, Name, Command) of the open tab, a Maya
# scriptTable (its rows count the header: data rows are 1..rows-1). Double-click a cell to edit it.
# While recording, the selected row shows the last Maya action (● in front of the name) until Set.
# Width (through Qt, the scriptTable has no flags for it): Key is just wide enough for its header or
# the longest key of the tab, Name keeps its width (drag to change), Command takes the rest and cuts
# long text with "..." (full text in the cell's tooltip). No horizontal scroll bar, and the table
# never asks the window for more width, whatever the cells hold.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import STATE, current_tab, key_label
from max_sm_row_edit import cmd_text

LABELS = [(1, 'Key'), (2, 'Name'), (3, 'Command')]
NAME_W = 140
CELL_PAD = 18       # px around the text of a Key cell
REC_MARK = '● '     # ●


def _qt_view(table):
    """(QTableView, QtCore, QtWidgets, QtGui) of the scriptTable, or None."""
    try:
        import maya.OpenMayaUI as omui
        try:
            from PySide6 import QtCore, QtGui, QtWidgets
            from shiboken6 import wrapInstance
        except ImportError:
            from PySide2 import QtCore, QtGui, QtWidgets
            from shiboken2 import wrapInstance
        ptr = omui.MQtUtil.findControl(table)
        if not ptr:
            return None
        try:
            addr = long(ptr)    # Python 2
        except NameError:
            addr = int(ptr)
        w = wrapInstance(addr, QtWidgets.QWidget)
        if w.inherits('QTableView'):
            view = wrapInstance(addr, QtWidgets.QTableView)
        else:
            views = w.findChildren(QtWidgets.QTableView)
            if not views:
                return None
            view = views[0]
        return view, QtCore, QtWidgets, QtGui
    except Exception:
        return None


def _enum(owner, scope, name):
    """owner.name (PySide2 / old PySide6), else owner.scope.name (new PySide6)."""
    return getattr(owner, name) if hasattr(owner, name) else getattr(getattr(owner, scope), name)


def _text_w(view, QtGui, text):
    fm = QtGui.QFontMetrics(view.font())
    return fm.horizontalAdvance(text) if hasattr(fm, 'horizontalAdvance') else fm.width(text)   # Qt 5.6: width


def _layout(table):
    """Column widths and the no-grow / no-scroll rules (again after every fill: Maya may resize)."""
    rows = current_tab()['rows']
    found = _qt_view(table)
    if not found:
        longest = max([len(key_label(r)) for r in rows] + [3])
        cmds.scriptTable(table, e=True, columnWidth=[(1, longest * 7 + CELL_PAD), (2, NAME_W)])
        return
    view, QtCore, QtWidgets, QtGui = found
    try:
        Qt = QtCore.Qt
        view.setHorizontalScrollBarPolicy(_enum(Qt, 'ScrollBarPolicy', 'ScrollBarAlwaysOff'))
        view.setTextElideMode(_enum(Qt, 'TextElideMode', 'ElideRight'))
        view.setWordWrap(False)
        sp = view.sizePolicy()
        sp.setHorizontalPolicy(_enum(QtWidgets.QSizePolicy, 'Policy', 'Ignored'))
        view.setSizePolicy(sp)
        view.setMinimumWidth(120)
        head = view.horizontalHeader()
        H = QtWidgets.QHeaderView
        key_w = max([_text_w(view, QtGui, key_label(r)) for r in rows] + [_text_w(view, QtGui, 'Key')]) + CELL_PAD
        head.setMinimumSectionSize(24)
        head.setSectionResizeMode(0, _enum(H, 'ResizeMode', 'Fixed'))
        head.setSectionResizeMode(1, _enum(H, 'ResizeMode', 'Interactive'))
        head.setSectionResizeMode(2, _enum(H, 'ResizeMode', 'Stretch'))
        head.setStretchLastSection(True)
        head.resizeSection(0, key_w)
        if head.sectionSize(1) < 40 or not STATE.get('name_w_set'):
            head.resizeSection(1, NAME_W)
            STATE['name_w_set'] = True
    except Exception as e:
        STATE['qt_error'] = repr(e)      # kept for checking; the table still works


def _tooltips(table):
    """Full name / command in each cell's tooltip (the cell may cut it)."""
    found = _qt_view(table)
    if not found:
        return
    view, QtCore, _w, _g = found
    try:
        model = view.model()
        role = _enum(QtCore.Qt, 'ItemDataRole', 'ToolTipRole')
        for r in range(model.rowCount()):
            for c in (1, 2):
                idx = model.index(r, c)
                model.setData(idx, model.data(idx), role)
    except Exception:
        pass


def make_table(name, on_cell, on_select, on_remove):
    STATE['name_w_set'] = False
    t = cmds.scriptTable(name, rows=1, columns=3, label=LABELS, columnWidth=[(1, 50), (2, NAME_W), (3, 200)],
                         editable=True, useDoubleClickEdit=True, selectionBehavior=1, selectionMode=1,
                         multiEditEnabled=False, cellChangedCmd=on_cell, selectionChangedCmd=on_select,
                         rowsToBeRemovedCmd=on_remove)
    _layout(t)
    return t


def _cells(row, i):
    name, cmd = row.get('name') or '', cmd_text(row)
    if STATE['recording'] and i == STATE['row'] and STATE['last']:
        cmd, name = STATE['last']
        name = REC_MARK + name
    return ((1, key_label(row)), (2, name), (3, cmd))


def select_row(table, i):
    if i < 0:
        return
    try:
        cmds.scriptTable(table, e=True, selectedRows=[i + 1])
    except Exception:
        try:
            cmds.scriptTable(table, e=True, selectedRows=i + 1)
        except Exception:
            pass


def fill_table(table):
    """All rows of the open tab again."""
    rows = current_tab()['rows']
    STATE['filling'] = True
    try:
        for r in range(cmds.scriptTable(table, q=True, rows=True) - 1, 0, -1):
            cmds.scriptTable(table, e=True, deleteRow=r)
        for i, row in enumerate(rows):
            cmds.scriptTable(table, e=True, insertRow=i + 1)
            for c, v in _cells(row, i):
                cmds.scriptTable(table, e=True, cellIndex=(i + 1, c), cellValue=v)
        if STATE['row'] >= len(rows):
            STATE['row'] = len(rows) - 1
        select_row(table, STATE['row'])
        _layout(table)
        _tooltips(table)
    finally:
        STATE['filling'] = False


def show_row(table, i):
    """Only row i again (the live action while recording)."""
    rows = current_tab()['rows']
    if not 0 <= i < len(rows):
        return
    STATE['filling'] = True
    try:
        for c, v in _cells(rows[i], i):
            cmds.scriptTable(table, e=True, cellIndex=(i + 1, c), cellValue=v)
        _layout(table)
        _tooltips(table)
    finally:
        STATE['filling'] = False


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
