# -*- coding: utf-8 -*-
# MAX Shortcut Master - tab_rename: new name for tab i (empty: unchanged). Saved.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import STATE
from max_sm_save import save


def tab_rename(i, name):
    tabs = STATE['data']['tabs']
    name = (name or '').strip()
    if not name or not 0 <= i < len(tabs):
        return False
    tabs[i]['name'] = name
    save()
    return True


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
