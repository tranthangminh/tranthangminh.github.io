# -*- coding: utf-8 -*-
# MAX Shortcut Master - row_key: give row i a new key (from Đổi phím or typed in the Phím column).
# Another row of the tab already on that key: nothing changes and its index comes back, unless
# swap=True, then that row takes row i's old key. Saved.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import current_tab
from max_sm_key_conflict import key_conflict
from max_sm_save import save

_FIELDS = ('key', 'ctl', 'alt', 'sht')


def row_key(i, keys, swap=False):
    """-1: done. Else the row that already uses the key (nothing changed)."""
    rows = current_tab()['rows']
    if not 0 <= i < len(rows) or not keys:
        return -1
    j = key_conflict(keys, skip=i, rows=rows)
    if j >= 0 and not swap:
        return j
    if j >= 0:
        for f in _FIELDS:
            rows[j][f] = rows[i][f]
    for f in _FIELDS:
        rows[i][f] = keys[f] if f == 'key' else bool(keys.get(f))
    save()
    return -1


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
