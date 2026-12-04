# -*- coding: utf-8 -*-
# MAX Shortcut Master - base: shared names, the default data, key names and labels, the state
# shared by the other parts while the window is open. No Maya UI here.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import os

try:
    DIR = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')
except NameError:   # pasted in the Script Editor (no __file__): where Install put it
    import maya.mel as _mel
    DIR = _mel.eval('internalVar -uad') + 'scripts/MayaTools/MAX_Collections/ShortcutMaster'

DATA_FILE = DIR + '/Data/shortcuts.json'   # Install.bat leaves the Data folder alone
SET_NAME = 'MAX_ShortcutMaster'             # the hotkey set used while the window is open
OV_PREV = 'MAXSM_prevHotkeySet'             # optionVar: the user's own set, given back on close
WINDOW = 'MAXShortcutMasterWindow'
TITLE = 'Shortcut Master'
CMD_PREFIX = 'MAXSM_key'                    # nameCommand of row i: MAXSM_key<i>
CHUNK = 'MAX Shortcut Master'               # undo chunk of one shortcut
DEFAULT_KEYS = ('1', '2', '3', '4', '5')
SPARE_KEYS = ('6', '7', '8', '9', '0')      # + Dòng takes the first one not used yet

# Maya key names that are not one typed character (Shift on them: the -sht flag)
NAMED_KEYS = ['F%d' % i for i in range(1, 13)] + ['Up', 'Down', 'Left', 'Right', 'Home', 'End',
                                                  'Page_Up', 'Page_Down', 'Insert', 'Return', 'Space']
# Shift + a character key: Maya names the hotkey by the character it types (Shift+. = ">")
SHIFTED = dict(zip('1234567890;=,-./`[]\\\'', '!@#$%^&*():+<_>?~{}|"'))

# Kept across reloads (the button reloads every part): reload runs the file again in the same
# module, so STATE already exists and stays.
try:
    STATE
except NameError:
    STATE = {
        'data': None,        # what max_sm_load read, edited by the other parts
        'row': -1,           # selected row (0-based) in the open tab
        'recording': False,
        'last': None,        # (command, name) of the last Maya action while recording
        'rec_job': None,     # scriptJob watching Maya's recent commands
        'filling': False,    # the window is filling its controls: ignore their callbacks
        'on_record': None,   # the window's refresh, called when the last action changes
        'enabled': True,     # the window's ON / OFF (OFF: Maya's own keys, window still open)
    }


def new_row(key='', ctl=False, alt=False, sht=False, name='', cmd='', lang='mel'):
    return {'key': key, 'ctl': bool(ctl), 'alt': bool(alt), 'sht': bool(sht),
            'name': name, 'cmd': cmd, 'lang': 'python' if lang == 'python' else 'mel'}


def default_tab(name='Model'):
    return {'name': name, 'rows': [new_row(k) for k in DEFAULT_KEYS]}


def default_data():
    return {'version': 1, 'current': 0, 'tabs': [default_tab()]}


def current_tab(data=None):
    data = data or STATE['data']
    i = max(0, min(int(data.get('current', 0)), len(data['tabs']) - 1))
    return data['tabs'][i]


def make_key(base, ctl=False, alt=False, shift=False):
    """Row key fields from a key without Shift ('q', '1', ',', 'Home') and the modifiers held.
    Shift on a character gives what it types (q -> Q, 1 -> !); on a named key it is the -sht flag."""
    sht = False
    if shift:
        if len(base) == 1 and base.isalpha():
            base = base.upper()
        elif base in SHIFTED:
            base = SHIFTED[base]
        elif base in NAMED_KEYS:
            sht = True
    return {'key': base, 'ctl': bool(ctl), 'alt': bool(alt), 'sht': sht}


def key_id(row):
    """What makes two keys the same."""
    return (row.get('key', ''), bool(row.get('ctl')), bool(row.get('alt')), bool(row.get('sht')))


def key_label(row):
    """'Ctrl+Shift+Q', '1', 'Alt+F5'... An upper-case letter is Shift + that letter."""
    k = row.get('key', '')
    if not k:
        return ''
    parts = []
    if row.get('ctl'):
        parts.append('Ctrl')
    if row.get('alt'):
        parts.append('Alt')
    if row.get('sht') or (len(k) == 1 and k.isalpha() and k.isupper()):
        parts.append('Shift')
    parts.append(k.upper() if len(k) == 1 else k)
    return '+'.join(parts)


def end_recording():
    """Stop watching Maya's recent commands (Set and Huỷ, closing the window)."""
    job = STATE.get('rec_job')
    STATE['recording'] = False
    STATE['last'] = None
    STATE['rec_job'] = None
    if job:
        try:
            import maya.cmds as cmds
            if cmds.scriptJob(exists=job):
                cmds.scriptJob(kill=job, force=True)
        except Exception:
            pass


def token(name, fallback):
    """A MAX Collections theme colour (MAX_Collections_Theme.mel), or the fallback."""
    try:
        import maya.cmds as cmds
        import maya.mel as mel
        mel.eval('if (!`exists MAX_ThemeInitCMD`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Theme.mel";'
                 % cmds.internalVar(userAppDir=True))
        mel.eval('MAX_ThemeInitCMD();')
        v = mel.eval('global float $gMAX_%s[]; $tmp_maxsm = $gMAX_%s;' % (name, name))
        if v and len(v) == 3:
            return tuple(v)
    except Exception:
        pass
    return fallback


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
