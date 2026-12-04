# -*- coding: utf-8 -*-
# MAX Shortcut Master - load: read Data/shortcuts.json into STATE['data']. No file yet: one tab
# "Model" with the 5 keys 1-5 and no commands. A broken file is kept as shortcuts.bad.json and the
# tool starts from the default.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import io
import json
import os
import shutil

from max_sm_base import DATA_FILE, STATE, default_data, default_tab, new_row


def _text(v):
    try:
        return v if isinstance(v, unicode) else ('' if v is None else unicode(v))     # Python 2
    except NameError:
        return v if isinstance(v, str) else ('' if v is None else str(v))


def _clean(raw):
    """Only the fields the tool knows, with the right types; anything missing gets its default."""
    tabs = []
    for t in raw.get('tabs') or []:
        if not isinstance(t, dict):
            continue
        rows = [new_row(_text(r.get('key')), r.get('ctl'), r.get('alt'), r.get('sht'),
                        _text(r.get('name')), _text(r.get('cmd')), _text(r.get('lang')))
                for r in (t.get('rows') or []) if isinstance(r, dict)]
        tabs.append({'name': _text(t.get('name')) or 'Tab %d' % (len(tabs) + 1), 'rows': rows})
    if not tabs:
        tabs = [default_tab()]
    try:
        cur = int(raw.get('current', 0))
    except (TypeError, ValueError):
        cur = 0
    return {'version': 1, 'current': max(0, min(cur, len(tabs) - 1)), 'tabs': tabs}


def load():
    """Read the file (every time: a change saved by another Maya is picked up too)."""
    data = None
    if os.path.isfile(DATA_FILE):
        try:
            with io.open(DATA_FILE, encoding='utf-8') as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                raise ValueError('not a JSON object')
            data = _clean(raw)
        except Exception as e:
            bad = DATA_FILE[:-5] + '.bad.json'
            try:
                shutil.copyfile(DATA_FILE, bad)
            except Exception:
                pass
            print('Shortcut Master: %s could not be read (%s), kept as %s; starting from the default.'
                  % (DATA_FILE, e, bad))
    STATE['data'] = data or default_data()
    return STATE['data']


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
