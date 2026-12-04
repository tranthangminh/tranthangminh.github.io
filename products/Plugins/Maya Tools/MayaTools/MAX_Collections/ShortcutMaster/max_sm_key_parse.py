# -*- coding: utf-8 -*-
# MAX Shortcut Master - key_parse: a key typed in the Phím column ("ctrl+shift+q", "Alt+1", "F5",
# "q") as row key fields ({'key', 'ctl', 'alt', 'sht'}), or None when it is not a key Maya knows.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import NAMED_KEYS, SHIFTED, make_key

_MODS = {'ctrl': 'ctl', 'control': 'ctl', 'ctl': 'ctl', 'alt': 'alt', 'shift': 'sht', 'sht': 'sht'}
_ALIASES = {'pageup': 'Page_Up', 'pgup': 'Page_Up', 'pagedown': 'Page_Down', 'pgdn': 'Page_Down',
            'ins': 'Insert', 'enter': 'Return'}
_NAMED = dict((k.lower().replace('_', ''), k) for k in NAMED_KEYS)
_TYPED = set(SHIFTED.values())      # ! @ # ... < > ? : already the Shift character


def parse_key(text):
    text = (text or '').strip()
    if not text:
        return None
    if text == '+' or text.endswith('++'):          # the + key itself (Shift+=)
        parts = [p for p in text[:-1].split('+') if p.strip()] + ['+']
    else:
        parts = text.split('+')
    mods = {'ctl': False, 'alt': False, 'sht': False}
    for p in parts[:-1]:
        m = _MODS.get(p.strip().lower())
        if not m:
            return None
        mods[m] = True
    k = parts[-1].strip()
    if len(k) == 1:
        if k.isalpha() and k.isupper() and not mods['sht']:
            k = k.lower()                           # "Q" typed = the Q key, as the label shows it
        if k in _TYPED:
            return {'key': k, 'ctl': mods['ctl'], 'alt': mods['alt'], 'sht': False}
        if not (k.isalnum() or k in SHIFTED) or ord(k) > 127:
            return None
        return make_key(k.lower() if k.isalpha() else k, mods['ctl'], mods['alt'], mods['sht'])
    name = k.lower().replace('_', '').replace(' ', '')
    name = _ALIASES.get(name) or _NAMED.get(name)
    if not name:
        return None
    return make_key(name, mods['ctl'], mods['alt'], mods['sht'])


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
