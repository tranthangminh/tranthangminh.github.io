# -*- coding: utf-8 -*-
# MAX Shortcut Master - row_edit: the name or the command of row i, as typed in the table. A
# command written "py: ..." is Python, anything else MEL. Saved.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import re

from max_sm_base import current_tab
from max_sm_save import save

_PY = re.compile(r'^\s*(py|python)\s*:\s*', re.I)


def cmd_text(row):
    """The command as the table shows it ("py: " in front of Python)."""
    cmd = row.get('cmd') or ''
    return ('py: ' + cmd) if cmd and row.get('lang') == 'python' else cmd


def row_edit(i, name=None, cmd=None):
    rows = current_tab()['rows']
    if not 0 <= i < len(rows):
        return False
    row = rows[i]
    if name is not None:
        row['name'] = name.strip()
    if cmd is not None:
        m = _PY.match(cmd)
        row['lang'] = 'python' if m else 'mel'
        row['cmd'] = cmd[m.end():].strip() if m else cmd.strip()
    save()
    return True


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
