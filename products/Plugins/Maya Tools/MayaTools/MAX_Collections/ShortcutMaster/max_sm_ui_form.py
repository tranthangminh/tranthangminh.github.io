# -*- coding: utf-8 -*-
# MAX Shortcut Master - ui_form: lay a row of controls in a formLayout by percent of its width, so
# they stretch with the window (same as Loop Rebuild).
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds


def form_rows(form, rows):
    """rows = [(height, [(control, left %, right %, left gap px, right gap px)], gap above px)].
    Sets the form height."""
    above, total = None, 0
    for h, cells, gap in rows:
        for ctrl, l, r, gl, gr in cells:
            cmds.formLayout(form, e=True, attachPosition=[(ctrl, 'left', gl, l), (ctrl, 'right', gr, r)])
            if above is None:
                cmds.formLayout(form, e=True, attachForm=[(ctrl, 'top', 0)])
            else:
                cmds.formLayout(form, e=True, attachControl=[(ctrl, 'top', gap, above)])
        total += h + (gap if above is not None else 0)
        above = cells[0][0]
    cmds.formLayout(form, e=True, h=total)


def equal_row(form, controls, height, gap=2):
    """One row of equal controls across the whole width, `gap` px between them."""
    n = len(controls)
    cells = []
    for i, c in enumerate(controls):
        cells.append((c, int(100.0 * i / n + 0.5), int(100.0 * (i + 1) / n + 0.5),
                      0 if i == 0 else gap // 2, 0 if i == n - 1 else gap - gap // 2))
    form_rows(form, [(height, cells, 0)])


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
