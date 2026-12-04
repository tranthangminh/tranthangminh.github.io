# -*- coding: utf-8 -*-
# MAX Shortcut Master - guard: Maya crashed (or was killed) with the window open, so the tool's
# hotkey set MAX_ShortcutMaster is still current after a restart. MAX Collections calls guard()
# when it builds its Model tab: no window open but the set is there -> give Maya its keys back.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import CMD_PREFIX, SET_NAME, WINDOW
from max_sm_deactivate import deactivate


def guard():
    if cmds.about(batch=True) or cmds.window(WINDOW, exists=True):
        return False
    try:
        stuck = cmds.hotkeySet(q=True, current=True) == SET_NAME or cmds.hotkeySet(SET_NAME, exists=True)
        n = cmds.assignCommand(q=True, numElements=True) or 0
        stuck = stuck or any((cmds.assignCommand(i, q=True, name=True) or '').startswith(CMD_PREFIX)
                             for i in range(1, n + 1))
    except Exception:
        return False
    if stuck:
        deactivate()
        print('Shortcut Master: the window was not open, Maya hotkeys given back.')
    return bool(stuck)


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
