# -*- coding: utf-8 -*-
# MAX Shortcut Master - ui_tabs: draw the tab bar (a Maya tabLayout with a "+" tab) from the data:
# one tab per data tab, the open one selected. The tabs only switch which rows the table below shows,
# so each holds just an empty 1px layout.
from __future__ import print_function, unicode_literals

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other files where Install put them.
    import sys, maya.mel
    _d = maya.mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/ShortcutMaster"
    _d in sys.path or sys.path.insert(0, _d)

import maya.cmds as cmds

from max_sm_base import STATE


def draw_tabs(tab_layout):
    data = STATE['data']
    STATE['filling'] = True
    try:
        for c in cmds.tabLayout(tab_layout, q=True, childArray=True) or []:
            cmds.deleteUI(tab_layout + '|' + c if '|' not in c else c)
        cmds.setParent(tab_layout)
        labels = []
        for t in data['tabs']:
            c = cmds.columnLayout(h=1)
            cmds.setParent('..')
            labels.append((c, t['name']))
        cmds.tabLayout(tab_layout, e=True, tabLabel=labels, selectTabIndex=data.get('current', 0) + 1)
    finally:
        STATE['filling'] = False


if __name__ == "__main__":
    import max_shortcut_master      # pasted alone: open the whole tool
    max_shortcut_master.open_shortcut_master()
