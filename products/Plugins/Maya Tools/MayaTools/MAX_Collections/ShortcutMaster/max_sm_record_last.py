# -*- coding: utf-8 -*-
# MAX Shortcut Master - record_last: Maya's last action, as Edit > Repeat sees it (repeatLast: menus,
# shelf buttons, hotkeys, marking menus, tools; not selecting, not dragging a gizmo or the camera).
# The tool's own commands and Python callbacks that cannot be run again are skipped. A button
# without a name of its own gets a short one (short_name).
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import re

import maya.cmds as cmds

_OURS = re.compile(r'max_sm_|MAXSM|max_shortcut_master|ShortcutMaster')
_PY_OBJECT = re.compile(r'<(function|bound method|built-in|lambda|functools\.partial)|\bat 0x[0-9A-Fa-f]+>')


_MODULE_CALL = re.compile(r'MAX_RunPython\w*\s*\(.*?"\s*,\s*\\?"(\w+)\(')     # MAX_RunPythonModuleCMD(..., "open_x()")
_SCRIPT_FILE = re.compile(r'([A-Za-z0-9_\-.]+)\.(?:mel|py)\b')
_FIRST_WORD = re.compile(r'\s*([A-Za-z_]\w*)')


def short_name(cmd, name=''):
    """A readable name when Maya gives none (shelf / MAX Collections buttons: the name is the whole
    command): the function a MAX_RunPython...CMD button opens ("open_loop_rebuild()" -> "Loop
    Rebuild"), else the script a button sources ("... Combine.mel" -> "Combine"), else the first
    word of the command."""
    name = (name or '').strip()
    if name and name != cmd.strip() and len(name) <= 60:
        return name
    m = _MODULE_CALL.search(cmd)
    if m:
        words = [w for w in m.group(1).split('_') if w and w not in ('open', 'run', 'tool', 'ui')]
        if words:
            return ' '.join(w[:1].upper() + w[1:] for w in words)
    files = _SCRIPT_FILE.findall(cmd)
    if files:
        return files[-1]
    m = _FIRST_WORD.match(cmd)
    if m:
        return m.group(1)
    return name[:60] or cmd.strip()[:60]


def usable(cmd):
    cmd = (cmd or '').strip()
    return bool(cmd) and not _OURS.search(cmd) and not _PY_OBJECT.search(cmd)


def last_action():
    """(command, name) of the newest action that is not the tool's own, or None."""
    try:
        cmds_list = cmds.repeatLast(q=True, commandList=True) or []
        names = cmds.repeatLast(q=True, commandNameList=True) or []
    except Exception:
        return None
    for i, c in enumerate(cmds_list):         # newest first (item 1 = Edit > Repeat)
        if usable(c):
            name = names[i] if i < len(names) else ''
            return c.strip(), short_name(c, name)
    return None


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
