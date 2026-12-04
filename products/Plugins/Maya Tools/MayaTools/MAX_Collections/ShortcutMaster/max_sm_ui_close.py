# -*- coding: utf-8 -*-
# MAX Shortcut Master - ui_close: the window was closed -> recording stops and Maya gets its keys
# back. Called by a uiDeleted job on the window. When the button opened the window again (the old
# one deleted, a new one already there), the new window keeps its keys.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import STATE, WINDOW, end_recording
from max_sm_deactivate import deactivate


def on_close(*args):
    if cmds.window(WINDOW, exists=True):
        return
    end_recording()
    STATE['on_record'] = None
    STATE['row'] = -1
    deactivate()


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
