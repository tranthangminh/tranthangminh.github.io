# -*- coding: utf-8 -*-
# MAX Shortcut Master: keep Maya actions on keys of your own. Python 2 and 3 (Maya 2018-2027).
# MAX Collections button (Model > Tools, "Hotkey Memory"): MAX_RunPythonModuleCMD imports this
# module and calls open_shortcut_master(). Pasted alone in the Script Editor's Python tab and run
# (this file or any other part): the window opens too.
#
# - Tabs, each a list of rows: key, name, command (5 rows on keys 1-5 to start). "+" adds a tab,
#   right-click the tab bar to rename / delete the open tab.
# - Only while the window is open, and only the open tab's keys: they override Maya's keys (a copy
#   of your hotkey set is made current; closing the window gives your own set back). Rows without
#   a command leave Maya's key alone. The ON / OFF button (top right, ON each time the window
#   opens) gives Maya its keys back for a while without closing the window.
# - Record: pick a row, do something in Maya: the row shows Maya's last action live
#   (Edit > Repeat's list); Set keeps it, Cancel drops it.
# - Change Key: press the key you want (Ctrl / Alt / Shift too). Or type it in the Key column
#   ("Ctrl+Shift+Q", "F5"). Double-click Name / Command to edit them; a command written "py: ..."
#   is Python.
# - Width: the Key and Name columns keep their width, Command takes the rest (cut with "..."), no
#   horizontal scroll bar; texts wrap, so nothing makes the window wider on its own.
# - Saved in Data/shortcuts.json next to these files (Install leaves the Data folder alone).
#
# Files (all in MAX_Collections/ShortcutMaster, flat: MAX_RunPythonModuleCMD puts this folder on
# sys.path; every name starts with max_sm_ so no other tool's module can clash), one command each:
#   max_shortcut_master.py   this file: the window, its buttons
#   max_sm_base.py           shared names, default data, key names / labels, STATE
#   max_sm_load.py / _save.py                    read / write Data/shortcuts.json
#   max_sm_activate.py / _deactivate.py          the open tab's keys on / Maya's keys back
#   max_sm_guard.py          after a crash: Maya's keys back (called by MAX Collections)
#   max_sm_run.py            what a key runs (row i of the open tab)
#   max_sm_record_last.py / _start.py / _set.py / _cancel.py      Record
#   max_sm_key_capture.py / _parse.py / _conflict.py   a pressed / typed key, same key twice
#   max_sm_row_add.py / _remove.py / _edit.py / _key.py           rows
#   max_sm_tab_add.py / _remove.py / _rename.py / _select.py      tabs
#   max_sm_ui_form.py / _tabs.py / _table.py / _close.py           window parts
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

import max_sm_base
import max_sm_load
import max_sm_save
import max_sm_deactivate
import max_sm_activate
import max_sm_guard
import max_sm_run
import max_sm_record_last
import max_sm_record_start
import max_sm_record_set
import max_sm_record_cancel
import max_sm_key_parse
import max_sm_key_capture
import max_sm_key_conflict
import max_sm_row_key
import max_sm_row_add
import max_sm_row_remove
import max_sm_row_edit
import max_sm_tab_add
import max_sm_tab_remove
import max_sm_tab_rename
import max_sm_tab_select
import max_sm_ui_form
import max_sm_ui_tabs
import max_sm_ui_table
import max_sm_ui_close

# The button reloads only this file: reload the parts too (each after the ones it imports), so an
# edited part works without restarting Maya. STATE survives (see max_sm_base).
try:
    from importlib import reload as _reload     # Python 3
except ImportError:
    _reload = reload                            # Python 2 (Maya 2018-2020): built in
for _part in (max_sm_base, max_sm_load, max_sm_save, max_sm_deactivate, max_sm_activate, max_sm_guard,
              max_sm_run, max_sm_record_last, max_sm_record_start, max_sm_record_set,
              max_sm_record_cancel, max_sm_key_parse, max_sm_key_capture, max_sm_key_conflict,
              max_sm_row_key, max_sm_row_add, max_sm_row_remove, max_sm_row_edit, max_sm_tab_add,
              max_sm_tab_remove, max_sm_tab_rename, max_sm_tab_select, max_sm_ui_form, max_sm_ui_tabs,
              max_sm_ui_table, max_sm_ui_close):
    _reload(_part)

from max_sm_base import STATE, TITLE, WINDOW, current_tab, end_recording, key_label, token
from max_sm_load import load
from max_sm_deactivate import deactivate
from max_sm_activate import activate
from max_sm_record_start import record_start
from max_sm_record_set import record_set
from max_sm_record_cancel import record_cancel
from max_sm_key_parse import parse_key
from max_sm_key_capture import capture_key
from max_sm_row_key import row_key
from max_sm_row_add import row_add
from max_sm_row_remove import row_remove
from max_sm_row_edit import row_edit
from max_sm_tab_add import tab_add
from max_sm_tab_remove import tab_remove
from max_sm_tab_rename import tab_rename
from max_sm_tab_select import tab_select
from max_sm_ui_form import equal_row
from max_sm_ui_tabs import draw_tabs
from max_sm_ui_table import fill_table, make_table, show_row
from max_sm_ui_close import on_close

# Controls all start with MAXSM_
T_STATUS = 'MAXSM_status'
L_TABS = 'MAXSM_tabs'
TABLE = 'MAXSM_table'
L_REC = 'MAXSM_recBar'
T_REC = 'MAXSM_recText'
B_REC = 'MAXSM_record'
B_SET = 'MAXSM_set'
B_ON = 'MAXSM_onOff'
ON_W = 52
GREEN = (0.373, 0.678, 0.533)   # cGreen: ON
RED = (0.914, 0.349, 0.361)     # cRed: OFF
ORANGE = (0.859, 0.580, 0.337)
PLAIN = (0.365, 0.365, 0.365)
BTN_H = 26
STATUS_H = 34       # 2 lines: a narrow window wraps the status instead of growing
HINT_H = 28         # the first hint line wraps to 2 lines in a narrow window


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(int(max(0.0, min(1.0, c)) * 255 + 0.5) for c in rgb)


def _html(text):
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _row_name(i):
    rows = current_tab()['rows']
    if not 0 <= i < len(rows):
        return ''
    r = rows[i]
    return 'row %d (%s%s)' % (i + 1, key_label(r) or 'no key', (', ' + r['name']) if r.get('name') else '')


def _apply():
    """The open tab's keys in Maya again (ON), or Maya's own keys (OFF), and the line on top (key
    count and tab name bold orange) and the ON / OFF button."""
    hot = '<span style="color:%s; font-weight:bold">%%s</span>' % _hex(token('cOrange', ORANGE))
    tab = hot % _html(current_tab()['name'])
    on = STATE.get('enabled', True)
    if on:
        n = activate()
        errors = STATE.get('key_errors') or []
        if n < 0:
            text = 'Could not change Maya hotkeys (see the Script Editor).'
        else:
            text = 'Using %s key%s of tab %s. Close the window to give Maya its keys back.' % (
                hot % n, '' if n == 1 else 's', tab)
        if errors:      # say which keys failed and why, in red, instead of a silent count
            red = '<span style="color:%s; font-weight:bold">%%s</span>' % _hex(token('cRed', RED))
            text = red % _html('%d key%s not set: %s' % (
                len(errors), '' if len(errors) == 1 else 's',
                '; '.join('%s: %s' % e for e in errors[:2]))) + ' ' + text
    else:
        deactivate()
        text = 'OFF: Maya has its own keys. Click the button to turn the keys of tab %s back on.' % tab
    if cmds.text(T_STATUS, exists=True):
        cmds.text(T_STATUS, e=True, l=text)
    if cmds.button(B_ON, exists=True):
        cmds.button(B_ON, e=True, l='ON' if on else 'OFF',
                    bgc=token('cGreen', GREEN) if on else token('cRed', RED))


def _on_toggle(*args):
    """ON / OFF: turn the tab's keys off for a while without closing the window."""
    STATE['enabled'] = not STATE.get('enabled', True)
    _apply()


def _show_record():
    """Record bar and the Record button for the current state."""
    if not cmds.window(WINDOW, exists=True):
        return
    rec = STATE['recording']
    cmds.formLayout(L_REC, e=True, manage=rec)
    cmds.button(B_REC, e=True, l='Recording... (click: cancel)' if rec else 'Record',
                bgc=token('cOrange', ORANGE) if rec else token('bgControl', PLAIN))
    if rec:
        last = STATE['last']
        what = last[1] if last else 'do something in Maya'
        cmds.text(T_REC, e=True, l='Into %s: %s' % (_row_name(STATE['row']), what))
        cmds.button(B_SET, e=True, en=bool(last), l='Set (row %d)' % (STATE['row'] + 1))


def _refresh():
    if cmds.window(WINDOW, exists=True):
        fill_table(TABLE)
        _show_record()


def _live():
    """Maya's last action changed while recording: show it in the selected row."""
    if cmds.window(WINDOW, exists=True):
        show_row(TABLE, STATE['row'])
        _show_record()


def _selected():
    try:
        rows = cmds.scriptTable(TABLE, q=True, selectedRows=True) or []
    except Exception:
        rows = []
    return rows[0] - 1 if rows else STATE['row']


# --- table -----------------------------------------------------------------------------------

def _after_edit():
    fill_table(TABLE)       # the key as a label again ("ctrl+q" -> "Ctrl+Q"), "py: " on Python
    _apply()


def _on_cell(row, column, value):
    """Return False to refuse the edit (the cell goes back)."""
    if STATE['filling']:
        return True
    i = row - 1
    if column == 1:
        keys = parse_key(value)
        if not keys:
            cmds.warning('Shortcut Master: "%s" is not a key Maya knows (e.g. 1, Q, Ctrl+Shift+Q, F5, Alt+Home)'
                         % value)
            return False
        j = row_key(i, keys)
        if j >= 0:
            cmds.warning('Shortcut Master: %s is on %s already: use Change Key to swap them'
                         % (key_label(keys), _row_name(j)))
            return False
        cmds.evalDeferred(_after_edit)
    elif column == 2:
        row_edit(i, name=value)
    else:
        row_edit(i, cmd=value)
        cmds.evalDeferred(_after_edit)
    return True


def _on_select(*args):
    if STATE['filling']:
        return
    i = _selected()
    if i == STATE['row']:
        return
    old = STATE['row']
    STATE['row'] = i
    if STATE['recording']:      # the live action moves to the new row
        show_row(TABLE, old)
        show_row(TABLE, i)
        _show_record()


def _on_delete_key(*args):
    """Delete pressed in the table: same as - Row (the table itself removes nothing)."""
    if STATE['filling']:
        return True
    cmds.evalDeferred(_on_remove_row)
    return False


# --- buttons ---------------------------------------------------------------------------------

def _on_record(*args):
    if STATE['recording']:
        _on_cancel()
        return
    rows = current_tab()['rows']
    if not rows:
        row_add()
    i = _selected()
    if not 0 <= i < len(rows):
        empty = [k for k, r in enumerate(rows) if not r.get('cmd')]
        i = empty[0] if empty else 0
    STATE['row'] = i
    record_start()
    STATE['on_record'] = _live
    _refresh()


def _on_set(*args):
    if record_set(STATE['row']):
        _refresh()
        _apply()


def _on_cancel(*args):
    record_cancel()
    _refresh()


def _on_add_row(*args):
    row_add()
    _refresh()


def _on_remove_row(*args):
    i = _selected()
    rows = current_tab()['rows']
    if not 0 <= i < len(rows):
        cmds.warning('Shortcut Master: select a row first')
        return
    if rows[i].get('cmd') and cmds.confirmDialog(
            title=TITLE, message='Delete %s?' % _row_name(i), button=['Delete', 'Cancel'],
            defaultButton='Cancel', cancelButton='Cancel', dismissString='Cancel') != 'Delete':
        return
    if STATE['recording']:
        end_recording()
    row_remove(i)
    _refresh()
    _apply()


def _on_key(*args):
    i = _selected()
    if not 0 <= i < len(current_tab()['rows']):
        cmds.warning('Shortcut Master: select a row first')
        return
    STATE['row'] = i
    keys = capture_key(_row_name(i))
    if not keys:
        return
    j = row_key(i, keys)
    if j >= 0:
        if cmds.confirmDialog(
                title=TITLE, message='%s is on %s already.\nSwap the keys of the 2 rows?' % (key_label(keys), _row_name(j)),
                button=['Swap', 'Cancel'], defaultButton='Swap', cancelButton='Cancel',
                dismissString='Cancel') != 'Swap':
            return
        row_key(i, keys, swap=True)
    _refresh()
    _apply()


# --- tabs ------------------------------------------------------------------------------------

def _tabs_again():
    draw_tabs(L_TABS)
    _refresh()
    _apply()


def _on_tab(*args):
    if STATE['filling']:
        return
    i = cmds.tabLayout(L_TABS, q=True, selectTabIndex=True) - 1
    if tab_select(i):
        end_recording()
        _refresh()
        _apply()


def _on_new_tab(*args):
    end_recording()
    tab_add()
    cmds.evalDeferred(_tabs_again)      # not inside the tabLayout's own callback


def _on_rename(*args):
    data = STATE['data']
    i = data['current']
    if cmds.promptDialog(title=TITLE, message='Tab name:', text=data['tabs'][i]['name'],
                         button=['OK', 'Cancel'], defaultButton='OK', cancelButton='Cancel',
                         dismissString='Cancel') != 'OK':
        return
    if tab_rename(i, cmds.promptDialog(q=True, text=True)):
        draw_tabs(L_TABS)
        _apply()


def _on_remove_tab(*args):
    data = STATE['data']
    if len(data['tabs']) < 2:
        cmds.warning('Shortcut Master: the last tab stays')
        return
    i = data['current']
    if cmds.confirmDialog(title=TITLE, message='Delete tab "%s" and its %d rows?'
                          % (data['tabs'][i]['name'], len(data['tabs'][i]['rows'])),
                          button=['Delete', 'Cancel'], defaultButton='Cancel', cancelButton='Cancel',
                          dismissString='Cancel') != 'Delete':
        return
    end_recording()
    tab_remove(i)
    _tabs_again()


def _tab_menu(menu, *args):
    """Right-click on the tab bar: acts on the open tab."""
    cmds.popupMenu(menu, e=True, deleteAllItems=True)
    name = current_tab()['name']
    cmds.menuItem(l='Rename tab "%s"...' % name, c=_on_rename, p=menu)
    cmds.menuItem(l='Delete tab "%s"...' % name, c=_on_remove_tab, p=menu,
                  en=len(STATE['data']['tabs']) > 1)
    cmds.menuItem(divider=True, p=menu)
    cmds.menuItem(l='New tab', c=_on_new_tab, p=menu)


# --- window ----------------------------------------------------------------------------------

def open_shortcut_master(*args):
    if cmds.about(batch=True):      # mayapy / batch: no window, no hotkeys
        return
    if cmds.window(WINDOW, exists=True):
        end_recording()
        deactivate()
        cmds.deleteUI(WINDOW, window=True)
    load()
    STATE['row'] = -1
    STATE['enabled'] = True         # every new window starts ON
    plain = token('bgControl', PLAIN)
    cmds.window(WINDOW, title=TITLE, w=520, h=360, mnb=False, mxb=False, s=True)
    form = cmds.formLayout()
    # texts wrap (ww) instead of asking the window for more width
    status = cmds.text(T_STATUS, l='', al='left', h=STATUS_H, ww=True)
    onoff = cmds.button(B_ON, l='ON', w=ON_W, h=24, bgc=token('cGreen', GREEN), c=_on_toggle,
                        ann="ON: the tab's keys work. OFF: Maya's own keys for a while, the window stays open")
    tabs = cmds.tabLayout(L_TABS, showNewTab=True, newTabCommand=_on_new_tab, changeCommand=_on_tab,
                          innerMarginWidth=0, innerMarginHeight=0)
    cmds.setParent(form)
    try:
        cmds.tabLayout(tabs, e=True, doubleClickCommand=_on_rename)
    except Exception:
        pass
    menu = cmds.popupMenu(parent=tabs)
    cmds.popupMenu(menu, e=True, postMenuCommand=lambda *a: _tab_menu(menu))
    table = make_table(TABLE, _on_cell, _on_select, _on_delete_key)
    bottom = cmds.columnLayout(adj=True, rs=4)
    rec = cmds.formLayout(L_REC, manage=False)
    rt = cmds.text(T_REC, l='', al='left', h=BTN_H, ww=True, fn='smallPlainLabelFont')
    bs = cmds.button(B_SET, l='Set', h=BTN_H, bgc=plain, c=_on_set,
                     ann='Save the action shown into the selected row')
    bc = cmds.button(l='Cancel', h=BTN_H, bgc=plain, c=_on_cancel, ann='Stop recording, save nothing')
    cmds.setParent('..')
    cmds.formLayout(rec, e=True, attachForm=[(rt, 'top', 0), (rt, 'left', 0), (bs, 'top', 0), (bc, 'top', 0),
                                             (bc, 'right', 0)],
                    attachPosition=[(rt, 'right', 4, 50), (bs, 'left', 0, 50), (bs, 'right', 1, 80),
                                    (bc, 'left', 1, 80)], h=BTN_H)
    btns = cmds.formLayout()
    b = [cmds.button(B_REC, l='Record', h=BTN_H, bgc=plain, c=_on_record,
                     ann='Select a row, click here, then do something in Maya: the row shows the last action, '
                         'Set saves it'),
         cmds.button(l='Change Key', h=BTN_H, bgc=plain, c=_on_key,
                     ann='Press the key for the selected row (hold Ctrl / Shift / Alt if needed)'),
         cmds.button(l='+ Row', h=BTN_H, bgc=plain, c=_on_add_row, ann='Add a row on the next free number key'),
         cmds.button(l='− Row', h=BTN_H, bgc=plain, c=_on_remove_row, ann='Delete the selected row')]
    cmds.setParent('..')
    equal_row(btns, b, BTN_H)
    cmds.text(l='Double-click a cell to edit: Key (e.g. Ctrl+Shift+Q, F5), Name, Command (MEL; Python: "py: ...").',
              al='left', fn='smallPlainLabelFont', ww=True, h=HINT_H)
    cmds.text(l='Right-click the tab bar: rename / delete the tab.', al='left', fn='smallPlainLabelFont', ww=True)
    cmds.setParent(form)
    cmds.formLayout(form, e=True,
                    attachForm=[(status, 'top', 4), (status, 'left', 8),
                                (onoff, 'top', 4 + (STATUS_H - 24) // 2), (onoff, 'right', 6),
                                (tabs, 'left', 6), (tabs, 'right', 6),
                                (table, 'left', 6), (table, 'right', 6),
                                (bottom, 'left', 6), (bottom, 'right', 6), (bottom, 'bottom', 6)],
                    attachControl=[(status, 'right', 6, onoff), (tabs, 'top', 0, status), (table, 'top', 0, tabs),
                                   (table, 'bottom', 6, bottom)])
    draw_tabs(L_TABS)
    fill_table(TABLE)
    cmds.showWindow(WINDOW)
    cmds.scriptJob(uiDeleted=[WINDOW, on_close])
    STATE['on_record'] = _live
    _show_record()
    _apply()


# Pasted in the Script Editor (Python tab) and run: open the window. Imported (the MAX Collections
# button, MAX_RunPythonModuleCMD): nothing runs until the button calls open_shortcut_master().
if __name__ == "__main__":
    open_shortcut_master()
