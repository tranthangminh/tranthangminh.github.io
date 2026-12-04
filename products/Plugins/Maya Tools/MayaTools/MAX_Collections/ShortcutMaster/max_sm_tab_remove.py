# -*- coding: utf-8 -*-
# MAX Shortcut Master - tab_remove: delete tab i with its rows (the last tab stays). The tab on its
# left becomes the open one when the open tab is deleted. Saved.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import STATE
from max_sm_save import save


def tab_remove(i):
    data = STATE['data']
    tabs = data['tabs']
    if len(tabs) < 2 or not 0 <= i < len(tabs):
        return False
    del tabs[i]
    cur = data.get('current', 0)
    if cur > i or (cur == i and cur > 0):
        cur -= 1
    data['current'] = max(0, min(cur, len(tabs) - 1))
    STATE['row'] = -1
    save()
    return True


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
