# HS Average Line: the "Average Line Tool" of the HardSurface Tool (Model_Tools/ModelTool.py), taken
# out so it runs on its own from MAX Collections > Model > Tools. Python 2 and 3 (Maya 2018-2027).
# MAX Collections button: MAX_RunPythonModuleCMD imports this module and calls open_average_line_tool().
# Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# Select 2+ connected edges (a line or a closed loop), optionally vertices to break the line, press
# Average Line: the vertices are smoothed along a curve (Smooth), spaced evenly (Even), or averaged
# Step times; Keep Shape snaps them back onto the original surface.
#
# Changes from the HS Tool copy:
# - Fixes "More than one object matches name: magazineShape": HS took the mesh with listRelatives
#   without a path, so two objects with the same short name (a duplicated group) broke it. Every
#   name is now a full path.
# - HS deleted the history of EVERY object in the scene after each step (its delete_history was
#   overridden by DeleteAllHistory). Now only the edited mesh's history is deleted.
# - Same options (optionVar averageLine_*), so the HS Tool window and this one share them.
from __future__ import division, print_function

import re
import maya.cmds as cmds
import maya.mel as mel

try:
    long
except NameError:       # Python 3
    long = int

WINDOW = 'MAXHS_average_line_window'
NUM = (int, long, float)


class new_vector(object):
    """Small 3D vector of the HS Tool."""

    def __init__(self, *nums):
        if len(nums) == 1 and isinstance(nums[0], (list, tuple)) and len(nums[0]) == 3:
            self.x, self.y, self.z = nums[0][0], nums[0][1], nums[0][2]
        elif len(nums) == 3:
            self.x, self.y, self.z = nums
        else:
            self.x = self.y = self.z = 0

    def __repr__(self):
        return '<<%s,%s,%s>>' % (self.x, self.y, self.z)

    def _xyz(self, other):
        if isinstance(other, new_vector):
            return other.x, other.y, other.z
        return other[0], other[1], other[2]

    def __add__(self, other):
        x, y, z = self._xyz(other)
        return new_vector(self.x + x, self.y + y, self.z + z)

    __radd__ = __add__

    def __sub__(self, other):
        x, y, z = self._xyz(other)
        return new_vector(self.x - x, self.y - y, self.z - z)

    def __rsub__(self, other):
        x, y, z = self._xyz(other)
        return new_vector(x - self.x, y - self.y, z - self.z)

    def __mul__(self, num):
        return new_vector(self.x * num, self.y * num, self.z * num)

    __rmul__ = __mul__

    def __truediv__(self, num):
        return new_vector(self.x / float(num), self.y / float(num), self.z / float(num))

    __div__ = __truediv__

    def __bool__(self):
        return bool(self.x or self.y or self.z)

    __nonzero__ = __bool__

    def module(self):
        return (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5

    def distance(self, other):
        x, y, z = self._xyz(other)
        return ((self.x - x) ** 2 + (self.y - y) ** 2 + (self.z - z) ** 2) ** 0.5

    def toTuple(self):
        return (self.x, self.y, self.z)

    @staticmethod
    def center(*vectors):
        total = new_vector()
        for v in vectors:
            total = total + v
        return total / len(vectors)


# ---------------------------------------------------------------- mesh / components (full paths)
def _long(components):
    """Full-path component names, one per item. Nothing in, nothing out (cmds.ls() would list all)."""
    if not components:
        return []
    return cmds.ls(components, long=True, flatten=True) or []


def get_mesh():
    """Full path of the mesh transform of the selection (the last selected / hilited item)."""
    sel = (cmds.ls(sl=True, long=True) or []) + (cmds.ls(hl=True, long=True) or [])
    if not sel:
        return None
    node = sel[-1].split('.')[0]
    if cmds.nodeType(node) == 'transform':
        shapes = cmds.listRelatives(node, shapes=True, type='mesh', fullPath=True)
        return node if shapes else None
    if cmds.nodeType(node) == 'mesh':
        parents = cmds.listRelatives(node, parent=True, type='transform', fullPath=True)
        return parents[0] if parents else None
    return None


def delete_history(mesh):
    """History of this mesh only (HS deleted the history of the whole scene here)."""
    if mesh and cmds.objExists(mesh):
        cmds.delete(mesh, ch=True)


def get_component_name(comp_name):
    return int(comp_name.split('[')[1].split(']')[0])


def mode_to_character(mesh, mode, num):
    return '%s.%s[%s]' % (mesh, {'face': 'f', 'edge': 'e', 'vtx': 'vtx'}[mode], num)


def get_vertex_edge_group(selEdges, mesh=None, breakVtxs=None):
    """(open vertex lines, closed vertex loops) of the selected edges; False when they branch."""
    if breakVtxs:
        breakVtxs = [get_component_name(vtx) for vtx in breakVtxs]
    if not (selEdges and len(selEdges) > 1):
        return None
    mesh = mesh or get_mesh()
    e2vDict = {}
    for info in cmds.polyInfo(selEdges, ev=True):
        evList = [int(i) for i in re.findall('\\d+', info)]
        e2vDict[evList[0]] = evList[1:]
    openVtxsGrps, closeVtxsGrps = [], []
    while e2vDict:
        startEdge, startVtxs = e2vDict.popitem()
        vtxsGrp = []
        for num, vtx in enumerate(startVtxs[:2]):
            curVtx = vtx
            while True:
                if num == 0:
                    vtxsGrp.append(curVtx)
                else:
                    vtxsGrp.insert(0, curVtx)
                if breakVtxs and curVtx in breakVtxs:
                    break
                nextEdges = [k for k in e2vDict if curVtx in e2vDict[k]]
                if not nextEdges:
                    break
                if len(nextEdges) > 1:
                    return False
                nextVtxs = e2vDict.pop(nextEdges[0])
                curVtx = [v for v in nextVtxs if v != curVtx][0]
        if len(vtxsGrp) >= 3:
            vtxs = [mode_to_character(mesh, 'vtx', n) for n in vtxsGrp]
            if vtxs[0] == vtxs[-1]:
                closeVtxsGrps.append(vtxs[:-1])
            else:
                openVtxsGrps.append(vtxs)
    return (openVtxsGrps, closeVtxsGrps)


def shrinkwrap_vertex(target, mesh, allVtxIds):
    """Snap these vertices of mesh onto target (geometryConstraint on a temporary null)."""
    for vtxId in allVtxIds:
        vtx = mode_to_character(mesh, 'vtx', vtxId)
        pos = cmds.xform(vtx, q=True, ws=True, t=True)
        null = cmds.ls(cmds.group(w=True, em=True, n='MAXHS_wrapNull#'), long=True)[0]
        cmds.xform(null, ws=True, t=pos)
        cmds.geometryConstraint(target, null)
        cmds.xform(vtx, ws=True, t=cmds.xform(null, q=True, ws=True, t=True))
        cmds.delete(null)


def build_curve_for_average_line(vtxGrp, close, mesh, even, smooth, step, axis):
    vtxNum = len(vtxGrp)
    vtxPos = [new_vector(cmds.xform(vtx, q=True, ws=True, t=True)) for vtx in vtxGrp]
    vtxPosTuple = [v.toTuple() for v in vtxPos]
    center_pos = new_vector.center(*vtxPos)
    firstId = 0
    if close:
        if axis == 'Auto':
            dist = [v.distance(center_pos) for v in vtxPos]
            firstId = dist.index(min(dist))
        else:
            key = {'YZ': 'x', 'XZ': 'y', 'XY': 'z'}[axis]
            along = [abs(getattr(v, key) - getattr(center_pos, key)) for v in vtxPos]
            firstId = along.index(min(along))
    if not close:
        span = vtxNum - 1
        averageVtxs = vtxGrp[1:-1]
        curve = (cmds.curve(p=vtxPosTuple, d=2 if vtxNum <= 3 else 3) if smooth
                 else cmds.curve(ep=vtxPosTuple, d=1))
    else:
        span = vtxNum
        averageVtxs = vtxGrp
        curve = cmds.circle(s=vtxNum, c=(0, 0, 0), d=3 if smooth else 1, ch=False)[0]
        for i in range(vtxNum):
            cmds.xform(curve + '.%s[%d]' % ('cv' if smooth else 'ep', (i + 1) % vtxNum if smooth else i),
                       ws=True, t=vtxPosTuple[(i + firstId) % vtxNum])
        if not smooth:
            cmds.xform(curve + '.ep[%d]' % vtxNum, ws=True, t=vtxPosTuple[firstId])
    curve = cmds.ls(curve, long=True)[0]
    if even:
        curve = cmds.ls(cmds.rebuildCurve(curve, s=span, d=3 if smooth or vtxNum <= 3 and not close else 1,
                                          ch=False)[0], long=True)[0]
        vtxRange = range(1, vtxNum - 1) if not close else range(vtxNum)
        for i in vtxRange:
            cmds.xform(vtxGrp[(i + firstId) % vtxNum], ws=True,
                       t=cmds.xform('%s.ep[%s]' % (curve, i), q=True, ws=True, t=True))
    else:
        for _i in range(step):
            cmds.polyAverageVertex(averageVtxs)
            shrinkwrap_vertex(curve, mesh, [get_component_name(vtx) for vtx in averageVtxs])
            delete_history(mesh)
    cmds.delete(curve)


def average_line(*args):
    selected_edges = _long(cmds.filterExpand(sm=32))
    selected_vertices = _long(cmds.filterExpand(sm=31))
    if not (selected_edges and len(selected_edges) > 1):
        cmds.warning('Average Line: select 2 or more connected edges (vertices to break the line).')
        return
    mesh = get_mesh()
    if not mesh:
        cmds.warning('Average Line: the edges must be on a polygon mesh.')
        return
    vtxGrps = get_vertex_edge_group(selected_edges, mesh=mesh, breakVtxs=selected_vertices)
    if not vtxGrps:
        cmds.warning('Average Line: the edges branch (3 at a vertex). Select single lines or loops.')
        return
    even = cmds.checkBox('MAXHS_averageLine_even_cb', q=True, v=True)
    keepShape = cmds.checkBox('MAXHS_averageLine_keepshape_cb', q=True, v=True)
    smooth = cmds.checkBox('MAXHS_averageLine_smooth_cb', q=True, v=True)
    align = {1: 'YZ', 2: 'XZ', 3: 'XY', 4: 'Auto'}.get(cmds.radioButtonGrp('MAXHS_averageLine_align_rbg', q=True, sl=True), 'Auto')
    step = cmds.intSliderGrp('MAXHS_averageLine_step_sl', q=True, v=True)
    openVtxGrps, closeVtxGrps = vtxGrps
    allVtxGrps = openVtxGrps + closeVtxGrps
    targetMesh = None
    if keepShape:
        targetMesh = cmds.ls(cmds.duplicate(mesh, rr=True)[0], long=True)[0]
        cmds.setAttr(targetMesh + '.v', False)
    bar = mel.eval('$tmp=$gMainProgressBar')
    try:
        # inside try: a failing progress bar must not leave the hidden keep-shape copy behind.
        # Another tool can leave the main bar's minValue above 0: set it first (2019: "Maximum value
        # must be greater than minimum value").
        try:
            cmds.progressBar(bar, edit=True, minValue=0, progress=0)
            cmds.progressBar(bar, edit=True, beginProgress=True, isInterruptable=True,
                             status='Averaging...', maxValue=max(len(allVtxGrps), 1))
        except RuntimeError:
            pass    # no progress bar: still average
        for vtxGrp in allVtxGrps:
            if cmds.progressBar(bar, query=True, isCancelled=True):
                break
            build_curve_for_average_line(vtxGrp, vtxGrp in closeVtxGrps, mesh, even, smooth, step, align)
            if keepShape:
                shrinkwrap_vertex(targetMesh, mesh, [get_component_name(vtx) for vtx in vtxGrp])
            try:
                cmds.progressBar(bar, edit=True, step=1)
            except RuntimeError:
                pass
    finally:
        if targetMesh and cmds.objExists(targetMesh):
            cmds.delete(targetMesh)
        try:
            cmds.progressBar(bar, edit=True, endProgress=True)
        except RuntimeError:
            pass
    mel.eval('doMenuComponentSelection("%s", "edge")' % mesh)
    cmds.select(selected_edges)
    if selected_vertices:
        cmds.select(selected_vertices, add=True)
    delete_history(mesh)


# ---------------------------------------------------------------- window
def _opt(name, default=0):
    return cmds.optionVar(q=name) if cmds.optionVar(exists=name) else default


def open_average_line_tool(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    cmds.window(WINDOW, title='Average Line Tool (HS)', rtf=True, mnb=False, mxb=False)
    cmds.columnLayout(adj=True, rs=4, cat=('both', 5))
    cmds.rowLayout(nc=3, cw3=(80, 100, 80))
    cmds.checkBox('MAXHS_averageLine_even_cb', l=' Even', al='left', v=_opt('averageLine_even'),
                  cc=lambda v: (cmds.optionVar(iv=['averageLine_even', int(v)]),
                                cmds.intSliderGrp('MAXHS_averageLine_step_sl', e=True, en=not v)))
    cmds.checkBox('MAXHS_averageLine_keepshape_cb', l=' Keep Shape', al='left', v=_opt('averageLine_keepshape'),
                  cc=lambda v: cmds.optionVar(iv=['averageLine_keepshape', int(v)]))
    cmds.checkBox('MAXHS_averageLine_smooth_cb', l=' Smooth', al='left', v=_opt('averageLine_smooth'),
                  cc=lambda v: cmds.optionVar(iv=['averageLine_smooth', int(v)]))
    cmds.setParent('..')
    cmds.radioButtonGrp('MAXHS_averageLine_align_rbg', l=' Align:', nrb=4, la4=['YZ', 'XZ', 'XY', 'Auto'],
                        cw5=[55, 55, 55, 55, 55], cl5=['left'] * 5, sl=_opt('averageLine_align', 4) or 4,
                        cc=lambda *a: cmds.optionVar(iv=['averageLine_align', cmds.radioButtonGrp('MAXHS_averageLine_align_rbg', q=True, sl=True)]))
    cmds.intSliderGrp('MAXHS_averageLine_step_sl', l=' Step:', f=True, min=1, max=10, cw3=(55, 40, 180),
                      cal=[(1, 'left')], en=not _opt('averageLine_even'), v=_opt('averageLine_step', 1) or 1,
                      cc=lambda v: cmds.optionVar(iv=['averageLine_step', int(v)]))
    cmds.button(l='Average Line', h=30, bgc=(0.2, 0.8, 0.5), c=average_line)
    cmds.showWindow(WINDOW)



# Pasted in the Script Editor (Python tab) and run: open the window. Imported (the MAX Collections
# button, MAX_RunPythonModuleCMD): nothing runs until the button calls open_average_line_tool().
if __name__ == "__main__":
    open_average_line_tool()
