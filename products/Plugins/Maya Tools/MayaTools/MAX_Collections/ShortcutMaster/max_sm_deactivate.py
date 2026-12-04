# -*- coding: utf-8 -*-
# MAX Shortcut Master - deactivate: give Maya its keys back. The user's own hotkey set (kept in the
# optionVar MAXSM_prevHotkeySet when the window opened) becomes current again, the tool's set
# MAX_ShortcutMaster and its nameCommands MAXSM_key<i> are deleted, the quit job is killed.
# Safe to call any time (nothing of the tool there: nothing happens).
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import CMD_PREFIX, OV_PREV, SET_NAME

QUIT_TAG = 'max_sm_on_quit'     # name of the quit job's function: found again in scriptJob -listJobs


def max_sm_on_quit():
    """Maya quits with the window open: give the keys back before Maya saves its prefs."""
    deactivate()


def kill_quit_jobs():
    for job in cmds.scriptJob(listJobs=True) or []:
        if QUIT_TAG in job:
            try:
                cmds.scriptJob(kill=int(job.split(':')[0]), force=True)
            except Exception:
                pass


def delete_name_commands():
    """Delete every nameCommand MAXSM_key<i> (from the last index down: indices move up)."""
    try:
        n = cmds.assignCommand(q=True, numElements=True) or 0
    except Exception:
        return
    for i in range(n, 0, -1):
        try:
            name = cmds.assignCommand(i, q=True, name=True) or ''
            if name.startswith(CMD_PREFIX):
                cmds.assignCommand(e=True, delete=i)
        except Exception:
            pass


def deactivate():
    """True when the tool's set was there and is gone."""
    found = False
    try:
        cur = cmds.hotkeySet(q=True, current=True)
        found = cur == SET_NAME or bool(cmds.hotkeySet(SET_NAME, exists=True))
        if cur == SET_NAME:
            prev = cmds.optionVar(q=OV_PREV) if cmds.optionVar(exists=OV_PREV) else ''
            if not prev or prev == SET_NAME or not cmds.hotkeySet(prev, exists=True):
                prev = 'Maya_Default'
            cmds.hotkeySet(prev, e=True, current=True)
        if cmds.hotkeySet(SET_NAME, exists=True):
            cmds.hotkeySet(SET_NAME, e=True, delete=True)
        if cmds.optionVar(exists=OV_PREV):
            cmds.optionVar(remove=OV_PREV)
    except Exception as e:
        cmds.warning('Shortcut Master: could not give the hotkeys back (%s)' % e)
    delete_name_commands()
    kill_quit_jobs()
    return found


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
