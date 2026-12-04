# -*- coding: utf-8 -*-
# MAX Shortcut Master - activate: the open tab's keys work in Maya. Made fresh each time (window
# opens, tab changes, a key or command changes):
#   - the user's current hotkey set is kept in the optionVar MAXSM_prevHotkeySet,
#   - a copy of it, MAX_ShortcutMaster, becomes current (every other Maya key still works),
#   - each row with a key and a command gets a nameCommand MAXSM_key<i> (MEL: python("...")) that
#     calls max_sm_run.run(i), on its key: the Maya key there (e.g. 1-5) is overridden while the window
#     is open. Rows without a command leave Maya's key alone.
#   - a quitApplication job gives the keys back if Maya quits with the window open.
# max_sm_run reads the row when the key is pressed, so a command edited in the table works at once.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import CMD_PREFIX, DIR, OV_PREV, SET_NAME, STATE, current_tab, key_label
from max_sm_deactivate import deactivate, max_sm_on_quit
from max_sm_load import load


def _name_command(i, row):
    name = CMD_PREFIX + str(i)
    code = ("import sys; _d = r'%s'; _d in sys.path or sys.path.insert(0, _d); "
            "import max_sm_run; max_sm_run.run(%d)" % (DIR, i))
    # A hotkey runs its nameCommand as MEL even with -sourceType python: wrap it in python("...")
    code = 'python("%s")' % code.replace('\\', '\\\\').replace('"', '\\"')
    cmds.nameCommand(name, ann='Shortcut Master: %s' % (row.get('name') or key_label(row)),
                     c=code, stp='mel')
    return name


def activate():
    """Number of keys set, or -1 when Maya's hotkeys could not be changed. The keys that failed go
    to STATE['key_errors'] as (key label, error), for the window's status line."""
    data = STATE['data'] or load()
    STATE['key_errors'] = []
    deactivate()                    # start from the user's own set again
    try:
        prev = cmds.hotkeySet(q=True, current=True)
        cmds.optionVar(sv=(OV_PREV, prev))
        cmds.hotkeySet(SET_NAME, source=prev, current=True)
    except Exception as e:
        cmds.warning('Shortcut Master: could not make the hotkey set (%s)' % e)
        STATE['key_errors'] = [('hotkey set', '%s' % e)]
        return -1
    done = 0
    for i, row in enumerate(current_tab(data)['rows']):
        if not row.get('key') or not (row.get('cmd') or '').strip():
            continue
        try:
            # flag names as str: Python 2 (Maya 2018-2020) maya.cmds refuses unicode keyword names
            # ("Invalid flag ''"), and unicode_literals makes every literal unicode
            kw = {str('k'): row['key'], str('name'): _name_command(i, row), str('releaseName'): ''}
            for flag in ('ctl', 'alt', 'sht'):
                if row.get(flag):
                    kw[str(flag)] = True
            cmds.hotkey(**kw)
            done += 1
        except Exception as e:
            STATE['key_errors'].append((key_label(row), '%s' % e))
            cmds.warning('Shortcut Master: key %s could not be set (%s)' % (key_label(row), e))
    cmds.scriptJob(e=['quitApplication', max_sm_on_quit])
    return done


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
