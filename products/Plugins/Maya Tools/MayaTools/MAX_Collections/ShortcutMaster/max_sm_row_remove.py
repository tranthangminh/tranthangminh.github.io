# -*- coding: utf-8 -*-
# MAX Shortcut Master - row_remove: delete row i of the open tab. The row below it gets selected
# (or the new last row). Saved.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import STATE, current_tab
from max_sm_save import save


def row_remove(i):
    rows = current_tab()['rows']
    if not 0 <= i < len(rows):
        return False
    del rows[i]
    STATE['row'] = min(i, len(rows) - 1)
    save()
    return True


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
