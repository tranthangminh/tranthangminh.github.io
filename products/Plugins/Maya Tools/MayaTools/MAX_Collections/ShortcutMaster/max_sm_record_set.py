# -*- coding: utf-8 -*-
# MAX Shortcut Master - record_set: "Set". The last Maya action goes into row i of the open tab
# (command + its name), the file is saved and recording stops. The window then makes the keys
# again (the row may have had no command, so its key was not set yet).
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import STATE, current_tab, end_recording
from max_sm_record_last import last_action
from max_sm_save import save


def record_set(i):
    rows = current_tab()['rows']
    if not 0 <= i < len(rows):
        cmds.warning('Shortcut Master: select a row first')
        return False
    # what the window shows (live); without the live job, ask Maya now
    last = (STATE['last'] if STATE['rec_job'] else None) or last_action() or STATE['last']
    if not last:
        cmds.warning('Shortcut Master: no Maya action yet: do one, then Set')
        return False
    rows[i]['cmd'], rows[i]['name'] = last
    rows[i]['lang'] = 'mel'             # repeatLast keeps MEL (Python ones come as python("..."))
    end_recording()
    save()
    return True


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
