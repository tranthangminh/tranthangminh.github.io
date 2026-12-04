# -*- coding: utf-8 -*-
# MAX Shortcut Master - key_conflict: which other row of the open tab already uses a key (-1: none).
# Keys only clash inside a tab: only the open tab's keys are set in Maya.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import current_tab, key_id


def key_conflict(keys, skip=-1, rows=None):
    """keys: row key fields. skip: the row being changed."""
    rows = current_tab()['rows'] if rows is None else rows
    if not keys or not keys.get('key'):
        return -1
    want = key_id(keys)
    for j, r in enumerate(rows):
        if j != skip and r.get('key') and key_id(r) == want:
            return j
    return -1


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
