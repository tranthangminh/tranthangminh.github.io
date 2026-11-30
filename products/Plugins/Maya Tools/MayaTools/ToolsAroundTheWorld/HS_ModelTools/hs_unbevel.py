# HS Unbevel: the "Unbevel Tool" of the HardSurface Tool (Model_Tools/ModelTool.py, by Canh), taken
# out so it runs on its own from MAX Collections > Model > Tools. Python 2 and 3 (Maya 2018-2027).
# MAX Collections button: MAX_RunPythonModuleCMD imports this module and calls open_unbevel_tool().
# Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# Changes from the HS Tool copy:
# - "Unbevel (All Edge)" and "Bevel + / -" deleted the history of EVERY object in the scene
#   (DeleteAllHistory). Now only the history of the meshes being edited is deleted.
# - Works when two objects share a short name (duplicated groups): every name is a full path.
# - No debug print, no parent window needed.
# - Vector maths in plain Python (_Vec) instead of maya.OpenMaya (API 1): only maya.cmds / maya.mel.
from __future__ import division, print_function

import math

import maya.cmds as cmds
import maya.mel as mel


class _Vec(object):
    """3D vector with the operators HS used from maya.OpenMaya.MVector (old API 1), in plain Python
    so the tool depends only on maya.cmds / maya.mel: a + b, a - b, -a, a * b (dot), a * k, k * a,
    a / k, a ^ b (cross), a.length(), a.normal(), a[i], a.x / a.y / a.z."""
    __slots__ = ('x', 'y', 'z')

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __getitem__(self, i):
        return (self.x, self.y, self.z)[i]

    def __add__(self, o):
        return _Vec(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o):
        return _Vec(self.x - o.x, self.y - o.y, self.z - o.z)

    def __neg__(self):
        return _Vec(-self.x, -self.y, -self.z)

    def __mul__(self, o):
        if isinstance(o, _Vec):
            return self.x * o.x + self.y * o.y + self.z * o.z
        return _Vec(self.x * o, self.y * o, self.z * o)

    def __rmul__(self, k):
        return _Vec(self.x * k, self.y * k, self.z * k)

    def __truediv__(self, k):
        return _Vec(self.x / k, self.y / k, self.z / k)

    __div__ = __truediv__

    def __xor__(self, o):
        return _Vec(self.y * o.z - self.z * o.y, self.z * o.x - self.x * o.z, self.x * o.y - self.y * o.x)

    def length(self):
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normal(self):
        n = self.length()
        return self / n if n else _Vec()

    def __repr__(self):
        return '_Vec(%g, %g, %g)' % (self.x, self.y, self.z)

WINDOW = 'MAXHS_unbevel_window'
VALUE_FIELD = 'MAXHS_unbevel_value_ff'


def _long(components):
    """Full-path component names, one per item (two objects may share a short name). Nothing in,
    nothing out: cmds.ls() with no argument would list the whole scene."""
    if not components:
        return []
    return cmds.ls(components, long=True, flatten=True) or []


def _delete_mesh_history(components):
    """Delete the history of the meshes these components belong to (not the whole scene)."""
    meshes = sorted(set(c.split('.')[0] for c in _long(components)))
    if meshes:
        cmds.delete(meshes, ch=True)


def _value():
    if cmds.floatField(VALUE_FIELD, exists=True):
        return cmds.floatField(VALUE_FIELD, q=True, v=True)
    return 0.1


# ---------------------------------------------------------------- Unbevel (All Edge) / Bevel + -
def line_line_intersect(a, b, c, d):
    a = _Vec(a[0], a[1], a[2])
    b = _Vec(b[0], b[1], b[2])
    c = _Vec(c[0], c[1], c[2])
    d = _Vec(d[0], d[1], d[2])
    ab = b - a
    cd = d - c
    ac = c - a
    ab_cd_cross = ab ^ cd
    ac_cd_cross = ac ^ cd
    return a + (ab * ((ac_cd_cross * ab_cd_cross) / (ab_cd_cross.length() ** 2)))


def unbevel_two_edges(edge_list, modify):
    inside_edge_list = edge_list[1:-1]
    inside_vertex_list = _long(cmds.polyListComponentConversion(inside_edge_list, fe=True, tv=True))
    start_vertex_list = _long(cmds.polyListComponentConversion(edge_list[0], fe=True, tv=True))
    end_vertex_list = _long(cmds.polyListComponentConversion(edge_list[-1], fe=True, tv=True))
    a = cmds.pointPosition(start_vertex_list[0])
    b = cmds.pointPosition(start_vertex_list[1])
    c = cmds.pointPosition(end_vertex_list[0])
    d = cmds.pointPosition(end_vertex_list[1])
    first_mid_point = line_line_intersect(a, b, c, d)
    second_mid_point = line_line_intersect(c, d, a, b)
    mid_point = (first_mid_point + second_mid_point) / 2.0
    # move all inside vertices to the middle point (modify 0), or part of the way (1: Bevel -, 2: Bevel +)
    factor = {0: 1.0, 1: _value(), 2: -_value()}[modify]
    for v in inside_vertex_list:
        p = cmds.pointPosition(v)
        cmds.polyMoveVertex(v, ws=True, t=((mid_point.x - p[0]) * factor,
                                            (mid_point.y - p[1]) * factor,
                                            (mid_point.z - p[2]) * factor))
    return inside_vertex_list


def unchamfer(all_edges_selection, modify):
    all_edges_selection = _long(all_edges_selection)
    selected_edges = list(all_edges_selection)
    all_edges_selection_set = set(all_edges_selection)
    edge_list_length = len(all_edges_selection)
    outside_edge_list = []
    vertex_list = _long(cmds.polyListComponentConversion(all_edges_selection, fe=True, tv=True))
    # outmost edges: the only selected edge at a vertex
    for i in vertex_list:
        current_edges = _long(cmds.polyListComponentConversion(i, fv=True, te=True))
        outside_edge = list(set(current_edges) & all_edges_selection_set)
        if len(outside_edge) == 1:
            outside_edge_list.append(outside_edge[0])
    selected_outside_edges = list(outside_edge_list)
    loop_edge_list = []
    n = len(outside_edge_list) // 2
    current_edge = None
    # every run of connected edges: unchamfer it
    for _i in range(0, int(n)):
        if len(loop_edge_list) == 0:
            current_edge = outside_edge_list[0]
            loop_edge_list.append(current_edge)
            outside_edge_list = [e for e in outside_edge_list if e != current_edge]
        j = 0
        m = edge_list_length / n - 1
        while j < m:
            two_vertices = _long(cmds.polyListComponentConversion(current_edge, fe=True, tv=True))
            a_set = set(_long(cmds.polyListComponentConversion(two_vertices[0], fv=True, te=True)))
            b_set = set(_long(cmds.polyListComponentConversion(two_vertices[1], fv=True, te=True)))
            check_edge = list((a_set & all_edges_selection_set) - set(loop_edge_list))
            if check_edge:
                current_edge = check_edge[0]
            else:
                current_edge = list((b_set & all_edges_selection_set) - set(loop_edge_list))[0]
            loop_edge_list.append(current_edge)
            j += 1
        outside_edge_list = [e for e in outside_edge_list if e != current_edge]
        unbevel_two_edges(loop_edge_list, modify)
        loop_edge_list = []
    cmds.polyMergeVertex(vertex_list, d=0.001)
    _delete_mesh_history(vertex_list)
    if modify == 0 or _value() == 1.0:
        return selected_outside_edges
    return selected_edges


def _run_unchamfer(modify):
    edges = _long(cmds.filterExpand(sm=32))
    if not edges:
        cmds.warning('Unbevel: select the edges across the bevel.')
        return
    failed = False
    cmds.undoInfo(openChunk=True, chunkName='HS Unbevel')
    try:
        cmds.select(unchamfer(edges, modify))
    except (ZeroDivisionError, IndexError):
        failed = True
    finally:
        cmds.undoInfo(closeChunk=True)
    if failed:
        # edges along the bevel (parallel lines) instead of across it: no corner to find
        cmds.select(edges)
        cmds.warning('Unbevel (All Edge): select the edges ACROSS the bevel (every segment), not along it.'
                     ' If part of it moved, Ctrl+Z once.')


def unbevel_v2(*args):
    _run_unchamfer(0)


def bevel_modifier(modify):
    _run_unchamfer(modify)


# ---------------------------------------------------------------- Unbevel (Bevel Edge)
def line_intersect(A, B, C, D):
    A = _Vec(A[0], A[1], A[2])
    B = _Vec(B[0], B[1], B[2])
    C = _Vec(C[0], C[1], C[2])
    D = _Vec(D[0], D[1], D[2])
    AB = B - A
    CD = D - C
    AC = C - A
    cross1 = AB ^ CD
    cross2 = AC ^ CD
    # the 2 lines must not be parallel and must lie in one plane (HS tested cross1 . C, a position,
    # which only passed by chance; the plane test is cross1 . AC)
    if cross1.length() > 0.001 and abs(cross1.normal() * AC) < 0.001 * max(AC.length(), 1e-6):
        return A + AB * ((cross2 * cross1) / (cross1.length() ** 2))
    return 0


def line_plane_intersection(C, NormalFace, A, B):
    C = _Vec(C[0], C[1], C[2])
    A = _Vec(A[0], A[1], A[2])
    B = _Vec(B[0], B[1], B[2])
    NormalFace = _Vec(NormalFace[0], NormalFace[1], NormalFace[2])
    u = A - B
    w = B - C
    D = NormalFace * u
    N = -NormalFace * w
    if D != 0:
        sI = N / D
        return B + _Vec(sI * u[0], sI * u[1], sI * u[2])
    return None


def line_intersect_for_bevel_edges(A, B, C, D):
    A = _Vec(A[0], A[1], A[2])
    B = _Vec(B[0], B[1], B[2])
    C = _Vec(C[0], C[1], C[2])
    D = _Vec(D[0], D[1], D[2])
    AB = B - A
    CD = D - C
    AC = C - A
    cross1 = AB ^ CD
    cross2 = AC ^ CD
    if cross1.length() < 1e-12:                 # parallel edges: no corner
        return 0
    return A + AB * ((cross2 * cross1) / (cross1.length() ** 2))


def two_edges_intersect(selected_edge):
    vert_set = _long(cmds.polyListComponentConversion(selected_edge[0], tv=True))
    vert_set2 = _long(cmds.polyListComponentConversion(selected_edge[1], tv=True))
    return line_intersect(cmds.pointPosition(vert_set[0]), cmds.pointPosition(vert_set[1]),
                          cmds.pointPosition(vert_set2[0]), cmds.pointPosition(vert_set2[1]))


def get_face_normal(selected_face):
    normal_info = cmds.polyInfo(selected_face, fn=True)
    normal_info = normal_info[0].replace("\n", "").split(" ")
    return [float(normal_info[-3]), float(normal_info[-2]), float(normal_info[-1])]


def get_connected_edges(selected_edges):
    selected_edges = list(selected_edges)
    groups = []
    while selected_edges:
        group = [selected_edges.pop(0)]
        i = 0
        while i < len(group):
            i += 1
            verts = cmds.polyListComponentConversion(group, tv=True)
            for e in _long(cmds.polyListComponentConversion(verts, te=True)):
                if e in selected_edges:
                    selected_edges.remove(e)
                    group.append(e)
        groups.append(group)
    return groups


def get_connected_edges_V2(selected_edges):
    out_list = []
    for connected_edge_set in get_connected_edges(selected_edges):
        cmds.select(connected_edge_set)
        mel.eval('PolySelectTraverse 5;')        # as in HS: grow the set, its new end edges are the sides
        out_list.append(_long(cmds.ls(sl=True)))
    return out_list


def _closest_to_ends(points, endVerts):
    """The intersection point nearest to the 2 end vertices, or 0 when they are all too far."""
    if not points:
        return 0
    p0 = cmds.pointPosition(endVerts[0])
    p1 = cmds.pointPosition(endVerts[1])
    e0 = _Vec(p0[0], p0[1], p0[2])
    e1 = _Vec(p1[0], p1[1], p1[2])
    lengths = [(i - e0).length() + (i - e1).length() for i in points]
    best = min(lengths)
    if best < 7 * (e1 - e0).length():
        return points[lengths.index(best)]
    return 0


def unbevel(*arg):
    currentEdgeSel = _long(cmds.filterExpand(sm=32))
    if not currentEdgeSel:
        cmds.confirmDialog(title='Unbevel', m="Please select the edges to unbevel.")
        return
    merge_vertex = []
    for connected_edge_set in get_connected_edges_V2(currentEdgeSel):
        verts = []
        for e in connected_edge_set:
            verts.extend(_long(cmds.polyListComponentConversion(e, tv=True)))
        midleVerts = [v for v in verts if verts.count(v) > 1]
        endVerts = [v for v in verts if verts.count(v) == 1]
        # end edges
        execEdges = [e for e in _long(cmds.polyListComponentConversion(endVerts, te=True)) if e in connected_edge_set]
        cmds.select(execEdges)
        edgesExpand = [e for e in execEdges if e not in currentEdgeSel]
        edgeOld = [e for e in execEdges if e in currentEdgeSel]
        intersect_point = 0
        if len(edgesExpand) == 2:
            # only two edges at the end: corner = where they meet
            vs = _long(cmds.polyListComponentConversion(execEdges[0], tv=True))
            vs2 = _long(cmds.polyListComponentConversion(execEdges[1], tv=True))
            intersect_point = line_intersect_for_bevel_edges(cmds.pointPosition(vs[0]), cmds.pointPosition(vs[1]),
                                                             cmds.pointPosition(vs2[0]), cmds.pointPosition(vs2[1]))
            if not intersect_point:
                vertexOfEdgesExpand0 = cmds.polyListComponentConversion(edgesExpand[0], tv=True)
                around = _long(cmds.polyListComponentConversion(vertexOfEdgesExpand0, te=True))
                edgeOld = [i for i in currentEdgeSel if i in around]
                execEdges = [edgeOld[0], edgesExpand[1]]
                edgesExpand.remove(edgesExpand[0])
            else:
                for v in midleVerts:
                    cmds.move(intersect_point[0], intersect_point[1], intersect_point[2], v)
                    if v not in merge_vertex:
                        merge_vertex.append(v)

        if len(edgesExpand) == 1:
            # one end edge is a selected one: the corner is on the face next to it
            vertexOld = _long(cmds.polyListComponentConversion(edgeOld, tv=True))
            vertexOfFace = [v for v in vertexOld if v not in midleVerts]
            listFace_1 = _long(cmds.polyListComponentConversion(vertexOfFace, fv=True, tf=True))
            listFace_2 = _long(cmds.polyListComponentConversion(edgeOld, fe=True, tf=True))
            faceToIntersect = [f for f in listFace_1 if f not in listFace_2]
            normals = []
            allIntersectPoint = []
            if faceToIntersect:
                trianCmd = cmds.polyTriangulate(faceToIntersect)
                for face in _long(cmds.ls(sl=True)):
                    if vertexOfFace[0] in _long(cmds.polyListComponentConversion(face, ff=True, tv=True)):
                        normals.append(get_face_normal(face))
                cmds.delete(trianCmd)
                edgeToIntersect = [e for e in execEdges if e not in edgeOld]
                vs = _long(cmds.polyListComponentConversion(edgeToIntersect[0], tv=True))
                pointA = cmds.pointPosition(vs[0])
                pointB = cmds.pointPosition(vs[1])
                pointC = cmds.pointPosition(vertexOfFace[0])
                for nrm in normals:
                    p = line_plane_intersection(pointC, nrm, pointA, pointB)
                    if p is not None:
                        allIntersectPoint.append(p)
                intersect_point = _closest_to_ends(allIntersectPoint, endVerts)
                if intersect_point:
                    midleVerts.append(vertexOfFace[0])
                    for v in midleVerts:
                        cmds.move(intersect_point[0], intersect_point[1], intersect_point[2], v)
                        if v not in merge_vertex:
                            merge_vertex.append(v)

        if len(edgesExpand) == 0:
            # both ends inside the selection: the corner is where the side edges meet
            around = _long(cmds.polyListComponentConversion(cmds.polyListComponentConversion(connected_edge_set, tv=True), te=True))
            side = [e for e in around if e not in connected_edge_set]
            def _verts(e):
                return _long(cmds.polyListComponentConversion(e, tv=True))
            side1 = [e for e in side if endVerts[0] in _verts(e) and endVerts[1] not in _verts(e)]
            side2 = [e for e in side if endVerts[1] in _verts(e) and endVerts[0] not in _verts(e)]
            points = []
            for pair in [(a, b) for a in side1 for b in side2]:
                p = two_edges_intersect(pair)
                if p != 0:
                    points.append(p)
            intersect_point = _closest_to_ends(points, endVerts)
            if intersect_point:
                for v in midleVerts + endVerts:
                    cmds.move(intersect_point[0], intersect_point[1], intersect_point[2], v)
                    if v not in merge_vertex:
                        merge_vertex.append(v)

    if merge_vertex:
        cmds.select(merge_vertex)
        cmds.polyMergeVertex(merge_vertex, d=0.001)
    else:
        cmds.select(currentEdgeSel)
        cmds.warning('Unbevel (Bevel Edge): no corner found. Select the edges ACROSS the bevel (every segment).')


# ---------------------------------------------------------------- window
def open_unbevel_tool(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    cmds.window(WINDOW, title='Unbevel Tool (HS)', rtf=True, mnb=False, mxb=False)
    cmds.columnLayout(adj=True, rs=4, cat=('both', 5))
    cmds.rowLayout(nc=2, adj=2, cw2=(155, 155), ct2=('both', 'both'), co2=(0, 5))
    cmds.button(l='Unbevel (Bevel Edge)', h=30, bgc=[0, 0.5, 0.4], c=unbevel,
                ann='Corner rebuilt from the edges beside the bevel')
    cmds.button(l='Unbevel (All Edge)', h=30, bgc=[0, 0.5, 0.4], c=unbevel_v2,
                ann='Corner from the 2 outer edges of each run. Deletes the history of the edited mesh only')
    cmds.setParent('..')
    cmds.rowLayout(nc=3, adj=3, cw3=(90, 100, 100), ct3=('both', 'both', 'both'), co3=(0, 5, 5))
    cmds.floatField(VALUE_FIELD, v=0.1, min=0.01, max=1.0, pre=2)
    cmds.button(l='Bevel +', h=30, c=lambda *a: bevel_modifier(2), ann='Widen the bevel by the value (0-1)')
    cmds.button(l='Bevel -', h=30, c=lambda *a: bevel_modifier(1), ann='Narrow the bevel by the value (0-1)')
    cmds.setParent('..')
    cmds.showWindow(WINDOW)



# Pasted in the Script Editor (Python tab) and run: open the window. Imported (the MAX Collections
# button, MAX_RunPythonModuleCMD): nothing runs until the button calls open_unbevel_tool().
if __name__ == "__main__":
    open_unbevel_tool()
