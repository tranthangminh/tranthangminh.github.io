# HS Edge Length: the "Edge Length Tool" of the HardSurface Tool (Model_Tools/ModelTool.py), taken out
# so it runs on its own from MAX Collections > Model > Tools. Python 2 and 3 (Maya 2018-2027).
# MAX Collections button: MAX_RunPythonModuleCMD imports this module and calls open_edge_length_tool().
# Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# - Get Length: average length of the selected edges. Set Length: each selected edge scaled to it
#   (a vertex in the Lock list stays put). Set Edge Length Flow: 2 edges = lengths step evenly between
#   them along the ring; 2 edge loops = loop diameters step evenly (HS_AriCircleVertex.mel, a renamed
#   copy of HS's AriCircleVertex, so Ari's own tool in MayaTools is not replaced).
# - Changes from the HS Tool copy: full-path names (works with duplicated objects), the loop flow no
#   longer needs the HS Tool window open, a missing selection gives a warning, not a Python error.
from __future__ import division, print_function

import os
import maya.cmds as cmds
import maya.mel as mel

WINDOW = 'MAXHS_edge_length_window'
LENGTH = 'MAXHS_length_ff'
LOCK_LIST = 'MAXHS_lock_vertex_list'
PRESERVE_UV = 'MAXHS_preserve_uv_cb'


def _here():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:   # run from the Script Editor / exec: no __file__
        return cmds.internalVar(userAppDir=True) + 'scripts/MayaTools/ToolsAroundTheWorld/HS_ModelTools'


def _long(components):
    """Full-path component names, one per item (two objects may share a short name). Nothing in,
    nothing out: cmds.ls() with no argument would list the whole scene."""
    if not components:
        return []
    return cmds.ls(components, long=True, flatten=True) or []


def _edges():
    return _long(cmds.filterExpand(sm=32))


# ---------------------------------------------------------------- Get / Set Length
def get_edge_length(*args):
    edges = _edges()
    if not edges:
        cmds.warning('Edge Length: select edges.')
        return
    lengths = [cmds.arclen(e) for e in edges]
    cmds.floatField(LENGTH, e=True, v=sum(lengths) / len(lengths))


def get_all_items_in_list(*args):
    return cmds.textScrollList(LOCK_LIST, q=True, allItems=True)


def lock_vertex(inc_vertices, all_lock_vertices, *args):
    return [v for v in inc_vertices if v in all_lock_vertices]


def _scale_edge(edge, scale_val, all_lock_vertices, puv, error_edges):
    """Scale one edge along itself; a locked vertex is the pivot, 2 locked vertices = error."""
    cmds.select(edge, r=True)
    if all_lock_vertices:
        locked = lock_vertex(_long(cmds.polyListComponentConversion(edge, tv=True)), all_lock_vertices)
        if len(locked) == 1:
            cmds.scale(1, scale_val, 1, cs=True, a=True, p=cmds.pointPosition(locked[0]), puv=puv)
        elif len(locked) >= 2:
            error_edges.append(edge)
        else:
            cmds.scale(1, scale_val, 1, cs=True, a=True, puv=puv)
    else:
        cmds.scale(1, scale_val, 1, cs=True, a=True, puv=puv)


def set_edge_length(*args):
    edges = _edges()
    if not edges:
        cmds.warning('Edge Length: select edges.')
        return
    all_lock_vertices = get_all_items_in_list()
    puv = cmds.checkBox(PRESERVE_UV, q=True, v=True)
    source_length = cmds.floatField(LENGTH, q=True, v=True)
    symmetry = cmds.symmetricModelling(q=True, s=True)
    cmds.symmetricModelling(e=True, s=False)
    error_edges = []
    try:
        for edge in edges:
            target_length = cmds.arclen(edge)
            if target_length > 0:
                _scale_edge(edge, source_length / target_length, all_lock_vertices, puv, error_edges)
    finally:
        cmds.symmetricModelling(e=True, s=symmetry)
    cmds.select(error_edges or edges, r=True)
    if error_edges:
        cmds.warning("Edge Length: both vertices are locked on the selected edges.")


# ---------------------------------------------------------------- Lock list
def add_lock_vertex(*args):
    sel = cmds.ls(os=True, fl=True)
    verts = _long(cmds.polyListComponentConversion(sel, tv=True)) if sel else []
    if not verts:
        cmds.warning('Edge Length: select vertices.')
        return
    cmds.select(verts)
    items = get_all_items_in_list() or []
    for v in verts:
        if v not in items:
            cmds.textScrollList(LOCK_LIST, e=True, a=v)


def select_item_in_list(*args):
    items = cmds.textScrollList(LOCK_LIST, q=True, selectItem=True)
    cmds.select(cl=True)
    if items:
        cmds.select([i for i in items if cmds.objExists(i)])


def clear_list(*args):
    cmds.textScrollList(LOCK_LIST, edit=True, removeAll=True)


def remove_item_in_list(*args):
    items = cmds.textScrollList(LOCK_LIST, q=True, selectItem=True)
    if items:
        cmds.textScrollList(LOCK_LIST, edit=True, removeItem=items)


# ---------------------------------------------------------------- Edge Length Flow
def _source_ari():
    path = (_here() + '/HS_AriCircleVertex.mel').replace('\\', '/')
    mel.eval('source "%s"' % path)


def _loop_diameter(loop):
    """Average diameter of an edge loop (HS_AriCircleVertex measure mode)."""
    cmds.select(loop, r=True)
    mel.eval('global float $gMAXHS_AriDiameter; $gMAXHS_AriDiameter = 0;')
    mel.eval('MAXHS_AriCircleVertex_GO(1, 1, 1, 0.0, 0.0);')
    return mel.eval('global float $gMAXHS_AriDiameter; $gMAXHS_AriDiameter = $gMAXHS_AriDiameter;')


def _edge_loop_of(edge, count):
    cmds.select(edge, r=True)
    mel.eval('SelectEdgeLoopSp;')
    if len(cmds.ls(sl=True, fl=True)) != count:
        cmds.polySelectConstraint(pp=4, m2a=180.0, m3a=89.0)
    return _long(cmds.ls(sl=True))


def set_edge_length_ascending_descending(*args):
    selected_edges = _edges()
    if not selected_edges:
        cmds.warning('Edge Length Flow: select 2 edges, or 2 edge loops.')
        return
    all_lock_vertices = get_all_items_in_list()
    symmetry = cmds.symmetricModelling(q=True, s=True)
    error_edges = []
    try:
        if len(selected_edges) == 2:
            l0, l1 = cmds.arclen(selected_edges[0]), cmds.arclen(selected_edges[-1])
            difference = abs(l0 - l1)
            short_edge, short_len = (selected_edges[-1], l1) if l0 >= l1 else (selected_edges[0], l0)
            # the ring between the 2 edges, in order from the short edge
            checked_faces = []
            ordered = [short_edge]
            next_edge = short_edge
            mel.eval('SelectEdgeRingSp;')
            ring = _long(cmds.ls(sl=True))
            for _i in range(len(ring)):
                for face in _long(cmds.polyListComponentConversion(next_edge, tf=True)):
                    if face in checked_faces:
                        continue
                    checked_faces.append(face)
                    for e in _long(cmds.polyListComponentConversion(face, te=True)):
                        if e in ring and e not in ordered:
                            ordered.append(e)
                            next_edge = e
                            break
            del ordered[0]
            cmds.symmetricModelling(e=True, s=False)
            for i, edge in enumerate(ordered):
                target = cmds.arclen(edge)
                if target > 0:
                    wanted = short_len + difference / len(ordered) * (i + 1)
                    _scale_edge(edge, wanted / target, all_lock_vertices, False, error_edges)
        elif len(selected_edges) > 2 and len(selected_edges) % 2 == 0:
            # 2 edge loops: the loops between them get diameters stepping evenly
            _source_ari()
            count = len(selected_edges) // 2
            first = _edge_loop_of(selected_edges[0], count)
            second = [e for e in selected_edges if e not in first]
            d1, d2 = _loop_diameter(first), _loop_diameter(second)
            (big, small, big_d, small_d) = (first, second, d1, d2) if d1 >= d2 else (second, first, d2, d1)
            cmds.select(selected_edges, r=True)
            mel.eval('SelectEdgeRingSp;')
            all_edges = [e for e in _long(cmds.ls(sl=True)) if e not in small]
            loops = [small]
            near = _long(cmds.polyListComponentConversion(cmds.polyListComponentConversion(small, tf=True), te=True))
            i = 0
            while all_edges and i < len(all_edges):
                loop = _edge_loop_of(all_edges[i], count)
                if set(near) & set(loop):
                    loops.append(loop)
                    all_edges = [e for e in all_edges if e not in loop]
                    near = _long(cmds.polyListComponentConversion(cmds.polyListComponentConversion(loop, tf=True), te=True))
                    i = 0
                else:
                    i += 1
            step = (big_d - small_d) / max(len(loops) - 1, 1)
            for i, loop in enumerate(loops):
                cmds.select(loop, r=True)
                mel.eval('MAXHS_AriCircleVertex_GO(0, 0, 1, %s, 0.0);' % repr(small_d + i * step))
        else:
            cmds.warning('Edge Length Flow: select 2 edges, or 2 edge loops.')
            return
    finally:
        cmds.polySelectConstraint(pp=0, disable=True)
        cmds.symmetricModelling(e=True, s=symmetry)
    cmds.select(error_edges or selected_edges, r=True)
    if error_edges:
        cmds.warning("Edge Length Flow: some vertices are locked.")


# ---------------------------------------------------------------- window
def open_edge_length_tool(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    cmds.window(WINDOW, title='Edge Length Tool (HS)', rtf=True, mnb=False, mxb=False)
    cmds.columnLayout(adj=True, rs=4, cat=('both', 5))
    cmds.text(l='Edge Length (Multiple Selection: Average)', al='center', h=24)
    cmds.rowLayout(nc=2, adj=2, cw2=(100, 190), ct2=('both', 'both'), co2=(0, 5))
    cmds.button(l='Get Length', c=get_edge_length)
    cmds.floatField(LENGTH, v=0.0, pre=4)
    cmds.setParent('..')
    cmds.text(l='Lock vertex list', al='center', h=24)
    cmds.rowLayout(nc=2, adj=2, cw2=(100, 190), ct2=('both', 'both'), co2=(0, 5), rat=[(1, 'top', 0), (2, 'top', 0)])
    cmds.columnLayout(adj=True, rs=2)
    cmds.button(l='Add Vertex', c=add_lock_vertex)
    cmds.button(l='Clear List', c=clear_list)
    cmds.setParent('..')
    cmds.textScrollList(LOCK_LIST, numberOfRows=6, allowMultiSelection=True,
                        deleteKeyCommand=remove_item_in_list, selectCommand=select_item_in_list)
    cmds.setParent('..')
    cmds.checkBox(PRESERVE_UV, l='Preserve UVs')
    cmds.button(l='Set Length', h=50, bgc=(0.2, 0.8, 0.5), c=set_edge_length)
    cmds.separator(st='in', h=12)
    cmds.text(l='Select 2 Outside Edges / 2 Loop Edges', al='center')
    cmds.button(l='Set Edge Length Flow', h=30, bgc=(0.2, 0.8, 0.5), c=set_edge_length_ascending_descending)
    cmds.showWindow(WINDOW)



# Pasted in the Script Editor (Python tab) and run: open the window. Imported (the MAX Collections
# button, MAX_RunPythonModuleCMD): nothing runs until the button calls open_edge_length_tool().
if __name__ == "__main__":
    open_edge_length_tool()
