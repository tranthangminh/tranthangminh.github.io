# -*- coding: utf-8 -*-
# MAX Shortcut Master - row_add: a new row at the end of the open tab, on the first number key not
# used yet (1-9, 0; none left: no key, set it with Đổi phím). No command yet. Saved.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import DEFAULT_KEYS, SPARE_KEYS, STATE, current_tab, key_id, new_row
from max_sm_save import save


def row_add():
    """Index of the new row."""
    rows = current_tab()['rows']
    used = set(key_id(r) for r in rows)
    key = ''
    for k in DEFAULT_KEYS + SPARE_KEYS:
        if (k, False, False, False) not in used:
            key = k
            break
    rows.append(new_row(key))
    STATE['row'] = len(rows) - 1
    save()
    return len(rows) - 1


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
