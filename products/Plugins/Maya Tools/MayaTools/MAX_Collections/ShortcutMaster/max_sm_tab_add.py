# -*- coding: utf-8 -*-
# MAX Shortcut Master - tab_add: a new tab (5 rows, keys 1-5, no commands) at the end; it becomes the
# open tab. Saved.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import STATE, default_tab
from max_sm_save import save


def tab_add(name=''):
    """Index of the new tab."""
    tabs = STATE['data']['tabs']
    names = set(t['name'] for t in tabs)
    if not name:
        n = len(tabs) + 1
        while 'Tab %d' % n in names:
            n += 1
        name = 'Tab %d' % n
    tabs.append(default_tab(name))
    STATE['data']['current'] = len(tabs) - 1
    STATE['row'] = -1
    save()
    return len(tabs) - 1


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
