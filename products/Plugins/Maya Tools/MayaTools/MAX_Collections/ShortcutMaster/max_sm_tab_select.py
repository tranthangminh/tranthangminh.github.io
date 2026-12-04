# -*- coding: utf-8 -*-
# MAX Shortcut Master - tab_select: tab i becomes the open tab (only its keys work). Saved, so the
# window opens on it next time.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import STATE
from max_sm_save import save


def tab_select(i):
    data = STATE['data']
    if not 0 <= i < len(data['tabs']) or i == data.get('current'):
        return False
    data['current'] = i
    STATE['row'] = -1
    save()
    return True


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
