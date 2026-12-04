# -*- coding: utf-8 -*-
# MAX Shortcut Master - key_capture: "Change Key". A small box that waits for a key, with Ctrl / Alt /
# Shift if held, and returns it as row key fields ({'key', 'ctl', 'alt', 'sht'}), or None (Esc /
# closed). Reads the Windows virtual key, so Ctrl+1 is "1" (not a control character) and Shift+1 is
# "!" like Maya names it. PySide6 (Maya 2025+) or PySide2 (2018-2024).
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

from max_sm_base import make_key

# Windows virtual key -> Maya key name (without Shift)
_VK = {0x20: 'Space', 0x0D: 'Return', 0x21: 'Page_Up', 0x22: 'Page_Down', 0x23: 'End', 0x24: 'Home',
       0x25: 'Left', 0x26: 'Up', 0x27: 'Right', 0x28: 'Down', 0x2D: 'Insert',
       0xBA: ';', 0xBB: '=', 0xBC: ',', 0xBD: '-', 0xBE: '.', 0xBF: '/', 0xC0: '`',
       0xDB: '[', 0xDC: '\\', 0xDD: ']', 0xDE: "'"}
_VK.update((0x30 + i, str(i)) for i in range(10))               # 0-9
_VK.update((0x60 + i, str(i)) for i in range(10))               # number pad 0-9
_VK.update((0x41 + i, chr(0x61 + i)) for i in range(26))        # a-z
_VK.update((0x70 + i, 'F%d' % (i + 1)) for i in range(12))      # F1-F12
_VK_MODS = (0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C, 0x14)


def _qt():
    try:
        from PySide6 import QtCore, QtWidgets
        from shiboken6 import wrapInstance
    except ImportError:
        from PySide2 import QtCore, QtWidgets
        from shiboken2 import wrapInstance
    return QtCore, QtWidgets, wrapInstance


def _maya_window(QtWidgets, wrapInstance):
    try:
        import maya.OpenMayaUI as omui
        ptr = omui.MQtUtil.mainWindow()
        try:
            addr = long(ptr)    # Python 2
        except NameError:
            addr = int(ptr)
        return wrapInstance(addr, QtWidgets.QWidget)
    except Exception:
        return None


def _base_key(event, QtCore):
    """Key name without Shift, from the Windows virtual key (else from Qt's key code)."""
    vk = event.nativeVirtualKey()
    if vk in _VK_MODS:
        return None
    if vk in _VK:
        return _VK[vk]
    k = event.key()
    Key = getattr(QtCore.Qt, 'Key', QtCore.Qt)
    k = int(getattr(k, 'value', k))
    if 0x41 <= k <= 0x5A:
        return chr(k + 0x20)
    if 0x30 <= k <= 0x39:
        return chr(k)
    f1 = int(getattr(Key.Key_F1, 'value', Key.Key_F1))
    if f1 <= k < f1 + 12:
        return 'F%d' % (k - f1 + 1)
    return None


def capture_key(label=''):
    QtCore, QtWidgets, wrapInstance = _qt()
    Mod = getattr(QtCore.Qt, 'KeyboardModifier', QtCore.Qt)
    result = {}

    class _Box(QtWidgets.QDialog):
        def keyPressEvent(self, event):
            mods = event.modifiers()
            ctl = bool(mods & Mod.ControlModifier)
            alt = bool(mods & Mod.AltModifier)
            shift = bool(mods & Mod.ShiftModifier)
            if event.nativeVirtualKey() == 0x1B and not (ctl or alt or shift):     # Esc
                self.reject()
                return
            base = _base_key(event, QtCore)
            if not base:
                return              # a modifier alone: keep waiting
            result.update(make_key(base, ctl, alt, shift))
            self.accept()

    box = _Box(_maya_window(QtWidgets, wrapInstance))
    box.setWindowTitle('Shortcut Master')
    lay = QtWidgets.QVBoxLayout(box)
    text = 'Press the key to use%s\n(hold Ctrl / Shift / Alt if needed, Esc: cancel)' % (
        (' for ' + label) if label else '')
    msg = QtWidgets.QLabel(text)
    msg.setAlignment(getattr(QtCore.Qt, 'AlignmentFlag', QtCore.Qt).AlignCenter)
    msg.setMinimumWidth(280)
    lay.addWidget(msg)
    box.setFocusPolicy(getattr(QtCore.Qt, 'FocusPolicy', QtCore.Qt).StrongFocus)
    run = getattr(box, 'exec', None) or getattr(box, 'exec_')
    run()
    return result or None


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
