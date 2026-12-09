# UV Max Power - shared helpers. Mesh / UV topology reading, the selection as meshes / faces / UVs, writing UVs of one mesh (used by the Unwrap tab's modules).
# Python 2 (Maya 2018) and 3. Part of the UVMaxPower package (MAX_Collections/UVMaxPower).
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put MAX_Collections on sys.path
    # (UVMaxPower is a package there), then load the whole tool and open it (UVMaxPowerLib.mel).
    # Imported as a module: skipped.
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections"
    if _root not in _sys.path:
        _sys.path.append(_root)
    _mel.eval('source "' + _root + '/UVMaxPower/UVMaxPowerLib.mel"')

import maya.cmds as cmds
import maya.api.OpenMaya as om


def _dag(node):
    sel = om.MSelectionList()
    sel.add(node)
    return sel.getDagPath(0)


def _step(it):
    """it.next() of an OpenMaya 2.0 mesh iterator. Maya 2019 and older want one (unused) argument
    there: next() alone raises TypeError."""
    try:
        it.next()
    except TypeError:
        it.next(None)


def _faces(fn, uv_set):
    """[(vertex ids, uv ids)] per face, uv ids None for a face without UVs. Read as two whole
    arrays (getVertices, getAssignedUVs): a face iterator asking getUVIndex per corner took
    seconds per step on a dense mesh."""
    v_count, v_list = fn.getVertices()
    u_count, u_list = fn.getAssignedUVs(uv_set)
    v_list, u_list = list(v_list), list(u_list)
    out = []
    a = b = 0
    for n, m in zip(v_count, u_count):
        out.append((v_list[a:a + n], u_list[b:b + m] if m and m == n else None))
        a += n
        b += m
    return out


class _Union(object):
    def __init__(self):
        self.parent = {}

    def find(self, a):
        self.parent.setdefault(a, a)
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        self.parent[b] = a
        return True


def _uv_topology(path, uv_set):
    """{(face, vertex): uv id}, [vertex ids per face]."""
    face_uv, faces = {}, []
    for f, (verts, uvs) in enumerate(_faces(om.MFnMesh(path), uv_set)):
        faces.append(verts)
        for k, v in enumerate(verts):
            face_uv[(f, v)] = uvs[k] if uvs else -1
    return face_uv, faces


def _edges(path):
    """{(v1, v2) sorted: edge id}, {edge: (v1, v2, [faces])}."""
    by_pair, info = {}, {}
    it = om.MItMeshEdge(path)
    while not it.isDone():
        e = it.index()
        a, b = it.vertexId(0), it.vertexId(1)
        by_pair[(min(a, b), max(a, b))] = e
        info[e] = (a, b, list(it.getConnectedFaces()))
        _step(it)
    return by_pair, info


def _is_seam(face_uv, a, b, faces):
    if len(faces) != 2:
        return True
    f1, f2 = faces
    return face_uv.get((f1, a)) != face_uv.get((f2, a)) or face_uv.get((f1, b)) != face_uv.get((f2, b))


def _shell_data(mesh, with_ids=False):
    """[(uv ids, [(face verts, face uvs)])] per UV shell, with us, vs and object-space points.
    with_ids: each shell also gets its face ids, in the order of its faces (uv ids, faces, ids)."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    _n, shell_of_uv = fn.getUvShellsIds(uv_set)
    us, vs = fn.getUVs(uv_set)
    pts = fn.getPoints(om.MSpace.kObject)
    shells = {}
    for f, (verts, uvs) in enumerate(_faces(fn, uv_set)):
        if not uvs:
            continue
        s = shells.setdefault(shell_of_uv[uvs[0]], ([], [], []))
        s[1].append((verts, uvs))
        s[2].append(f)
    for s in shells.values():
        s[0].extend(sorted(set(u for _v, uvs in s[1] for u in uvs)))
    return [s if with_ids else s[:2] for s in shells.values()], us, vs, pts


def _uv_ranges(mesh, ids):
    ids = sorted(ids)
    out, start, prev = [], ids[0], ids[0]
    for u in ids[1:] + [None]:
        if u is not None and u == prev + 1:
            prev = u
            continue
        out.append("%s.map[%d:%d]" % (mesh, start, prev))
        if u is not None:
            start = prev = u
    return out


def _write(mesh, table):
    """Write {uv: (u, v)} of one mesh (old positions read now)."""
    fn = om.MFnMesh(_dag(mesh))
    us, vs = fn.getUVs(fn.currentUVSetName())
    new, old = {mesh: {}}, {}
    for u, p in table.items():
        if abs(p[0] - us[u]) > 1e-12 or abs(p[1] - vs[u]) > 1e-12:
            new[mesh][u] = p
            old[(mesh, u)] = (us[u], vs[u])
    if new[mesh]:
        from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
        apply_uvs(new, old)
    return len(new[mesh])


def _picked_uvs():
    """(meshes, picked) of the selection: selected objects -> whole meshes (picked None for them);
    selected components (faces, edges, vertices, UVs) -> {mesh: set of uv ids}, their shells only."""
    meshes, picked, whole = [], {}, set()
    for item in cmds.ls(sl=True, long=True) or []:
        node = item.split(".")[0]
        shapes = cmds.ls(node, type="mesh", long=True) or cmds.listRelatives(
            node, allDescendents=True, type="mesh", fullPath=True, noIntermediate=True) or []
        for shape in shapes:
            if cmds.getAttr(shape + ".intermediateObject"):
                continue
            mesh = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
            if mesh not in meshes:
                meshes.append(mesh)
            if "." not in item:
                whole.add(mesh)
            elif mesh not in whole:
                ids = picked.setdefault(mesh, set())
                for r in cmds.polyListComponentConversion(item, toUV=True) or []:
                    part = r.rsplit("[", 1)[-1].rstrip("]")
                    if part == "*":
                        ids.update(range(om.MFnMesh(_dag(mesh)).numUVs()))
                        continue
                    a, _s, b = part.partition(":")
                    ids.update(range(int(a), int(b or a) + 1))
    for mesh in whole:
        picked.pop(mesh, None)
    return meshes, picked


def _uv_pieces(faces):
    """[(face id, uv ids)] -> lists of face ids joined by a shared UV edge (so inside one UV shell,
    never across a seam), biggest first."""
    by_edge = {}
    for f, uvs in faces:
        for k in range(len(uvs)):
            by_edge.setdefault(frozenset((uvs[k], uvs[(k + 1) % len(uvs)])), []).append(f)
    links = _Union()
    for f, _u in faces:
        links.find(f)
    for fs in by_edge.values():
        for f in fs[1:]:
            links.join(fs[0], f)
    groups = {}
    for f, _u in faces:
        groups.setdefault(links.find(f), []).append(f)
    return sorted(groups.values(), key=len, reverse=True)


def _face_items(items):
    """{mesh transform: set of face ids} of face components (any naming, ranges)."""
    out = {}
    sel = om.MSelectionList()
    for item in items or []:
        try:
            sel.add(item)
        except RuntimeError:
            pass
    for i in range(sel.length()):
        try:
            path, comp = sel.getComponent(i)
        except RuntimeError:
            continue
        if comp.isNull() or comp.apiType() != om.MFn.kMeshPolygonComponent:
            continue
        path = om.MDagPath(path)
        if path.apiType() == om.MFn.kMesh:
            path.pop()
        out.setdefault(path.fullPathName(), set()).update(om.MFnSingleIndexedComponent(comp).getElements())
    return out


def _edge_ranges(mesh, ids):
    """['mesh.e[a:b]', ...] for these edge ids."""
    ids = sorted(ids)
    out, start, prev = [], ids[0], ids[0]
    for e in ids[1:] + [None]:
        if e is not None and e == prev + 1:
            prev = e
            continue
        out.append("%s.e[%d:%d]" % (mesh, start, prev))
        if e is not None:
            start = prev = e
    return out


def _uv_list(mesh, ids):
    return _uv_ranges(mesh, ids) if ids else []


def _selected_faces():
    """{mesh: sorted face ids} of the selection: objects -> all faces, components -> their faces."""
    out = {}
    for item in cmds.ls(sl=True, long=True) or []:
        node = item.split(".")[0]
        shapes = cmds.ls(node, type="mesh", long=True) or cmds.listRelatives(
            node, allDescendents=True, type="mesh", fullPath=True, noIntermediate=True) or []
        for shape in shapes:
            if cmds.getAttr(shape + ".intermediateObject"):
                continue
            mesh = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
            ids = out.setdefault(mesh, set())
            n = om.MFnMesh(_dag(mesh)).numPolygons
            if "." not in item:
                ids.update(range(n))
                continue
            for r in cmds.polyListComponentConversion(item, toFace=True) or []:
                part = r.rsplit("[", 1)[-1].rstrip("]")
                if part == "*":
                    ids.update(range(n))
                    continue
                a, _s, b = part.partition(":")
                ids.update(range(int(a), int(b or a) + 1))
    return dict((m, sorted(f)) for m, f in out.items() if f)


def _uv_area(fn, uv_set, faces, us, vs):
    """(area, (min u, max u, min v, max v)) of these faces in UV, faces without UVs left out."""
    area, box = 0.0, None
    for f in faces:
        try:
            ids = [fn.getPolygonUVid(f, k, uv_set) for k in range(fn.polygonVertexCount(f))]
        except RuntimeError:
            continue
        pts = [(us[i], vs[i]) for i in ids]
        for i in range(1, len(pts) - 1):
            area += abs((pts[i][0] - pts[0][0]) * (pts[i + 1][1] - pts[0][1])
                        - (pts[i + 1][0] - pts[0][0]) * (pts[i][1] - pts[0][1])) / 2.0
        uu, vv = [p[0] for p in pts], [p[1] for p in pts]
        b = (min(uu), max(uu), min(vv), max(vv))
        box = b if box is None else (min(box[0], b[0]), max(box[1], b[1]), min(box[2], b[2]), max(box[3], b[3]))
    return area, box


def _face_ranges(mesh, ids):
    out, start, prev = [], ids[0], ids[0]
    for f in ids[1:] + [None]:
        if f is not None and f == prev + 1:
            prev = f
            continue
        out.append("%s.f[%d:%d]" % (mesh, start, prev))
        if f is not None:
            start = prev = f
    return out
