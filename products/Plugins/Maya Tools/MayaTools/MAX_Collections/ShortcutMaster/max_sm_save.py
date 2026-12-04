# -*- coding: utf-8 -*-
# MAX Shortcut Master - save: write STATE['data'] to Data/shortcuts.json (UTF-8, LF, ASCII escapes
# so any Maya and any editor reads it). Written to a temp file first, so a crash never leaves half
# a file.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import io
import json
import os

from max_sm_base import DATA_FILE, STATE


def save(data=None):
    data = data or STATE['data']
    folder = os.path.dirname(DATA_FILE)
    try:
        if not os.path.isdir(folder):
            os.makedirs(folder)
        text = json.dumps(data, ensure_ascii=True, indent=2, sort_keys=True)
        if isinstance(text, bytes):     # Python 2: str
            text = text.decode('ascii')
        tmp = DATA_FILE + '.tmp'
        with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text + '\n')
        if os.path.exists(DATA_FILE):
            os.remove(DATA_FILE)        # Python 2 on Windows cannot rename over a file
        os.rename(tmp, DATA_FILE)
        return True
    except Exception as e:
        print('Shortcut Master: could not save %s (%s)' % (DATA_FILE, e))
        return False


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
