# -*- coding: utf-8 -*-
# MAX Shortcut Master - run: what a shortcut does. The nameCommand MAXSM_key<i> calls run(i): row i
# of the open tab runs its command (MEL, or Python for a row written "py: ..."), one undo step. A
# command that fails gives a warning with the key and the row's name.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds
import maya.mel as mel

from max_sm_base import CHUNK, STATE, current_tab, key_label
from max_sm_load import load


def run(i):
    data = STATE['data'] or load()
    rows = current_tab(data)['rows']
    if not 0 <= i < len(rows):
        cmds.warning('Shortcut Master: row %d is gone' % (i + 1))
        return False
    row = rows[i]
    cmd = (row.get('cmd') or '').strip()
    label = '%s %s' % (key_label(row), row.get('name') or '')
    if not cmd:
        cmds.warning('Shortcut Master: %s has no command' % label.strip())
        return False
    cmds.undoInfo(openChunk=True, chunkName=CHUNK)
    try:
        if row.get('lang') == 'python':
            import __main__
            exec(compile(cmd, '<Shortcut Master>', 'exec'), __main__.__dict__)
        else:
            mel.eval(cmd)
        return True
    except Exception as e:
        cmds.warning('Shortcut Master: %s failed (%s)' % (label.strip(), e))
        return False
    finally:
        cmds.undoInfo(closeChunk=True)


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
