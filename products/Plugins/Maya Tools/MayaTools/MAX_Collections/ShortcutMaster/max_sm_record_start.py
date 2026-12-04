# -*- coding: utf-8 -*-
# MAX Shortcut Master - record_start: "Cài phím tắt". From now on Maya's last action is kept in
# STATE['last'] (the window shows it live in the selected row) until Set or Huỷ. The job is
# parented to the window, so closing the window stops it too.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import STATE, WINDOW, end_recording
from max_sm_record_last import last_action


def _changed(*args):
    last = last_action()
    if not STATE['recording'] or not last or last == STATE['last']:
        return
    STATE['last'] = last
    if STATE.get('on_record'):
        try:
            STATE['on_record']()
        except Exception:
            pass


def record_start():
    end_recording()
    STATE['recording'] = True
    STATE['last'] = last_action()       # the action done just before the click counts too
    try:
        STATE['rec_job'] = cmds.scriptJob(e=['RecentCommandChanged', _changed], parent=WINDOW)
    except Exception:
        # no live view (no window / no such event): Set still takes the last action when clicked
        STATE['rec_job'] = None
    return STATE['last']


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
