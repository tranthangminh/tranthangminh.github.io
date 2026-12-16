# MAX Normal Check - mesh: what the checks need from each low poly mesh, read once with
# maya.api.OpenMaya, and the normal map found in its material.
# Python 2 and 3 (Maya 2018-2027).
#
# read_mesh(transform) -> dict:
#   name      the transform (long name, for the selection)
#   tris      [(face, (u, v), (u, v), (u, v))]  Maya's triangles of every face with UVs, in tile 0-1
#   lines     [(kind, a, b, (u, v), (u, v))]   lines a bake can print a step on:
#               'edge' = a soft edge inside a UV shell (not a seam), a / b its 2 vertices;
#               'diag' = a diagonal of a quad (both: the baker may split it either way) or the
#               inside edge of Maya's triangles of a bigger face
#   hard      [(edge, a, b, (u, v), (u, v))]   hard edges inside a UV shell (not split in UV)
#   face_uv   {face: [(vertex, (u, v))]} of the faces checked (which vertex is where on the map)
#   outside   faces with UVs outside tile 0-1 (not checked: they belong to another map)
#   no_uv     faces without UVs
from __future__ import division, print_function

import sys as _sys

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the tool.
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/NormalCheck"
    if _dir not in _sys.path:
        _sys.path.insert(0, _dir)
    import max_normal_check as _tool
    _tool.open_normal_check()

import math
import os
import re

import maya.cmds as cmds


def _in_tile(*uvs):
    """The middle of these UVs is in tile 0-1."""
    u = sum(p[0] for p in uvs) / len(uvs)
    v = sum(p[1] for p in uvs) / len(uvs)
    return 0.0 <= u < 1.0 and 0.0 <= v < 1.0


def read_mesh(transform, uvset=None):
    import maya.api.OpenMaya as om
    shapes = cmds.listRelatives(transform, shapes=True, noIntermediate=True, type="mesh", fullPath=True) or []
    if not shapes:
        return None
    sel = om.MSelectionList()
    sel.add(shapes[0])
    fn = om.MFnMesh(sel.getDagPath(0))
    if not uvset:
        uvset = fn.currentUVSetName()
    us, vs = fn.getUVs(uvset)
    uv_counts, uv_ids = fn.getAssignedUVs(uvset)
    v_counts, v_ids = fn.getVertices()
    t_counts, t_verts = fn.getTriangles()

    out = {'name': cmds.ls(transform, long=True)[0], 'tris': [], 'lines': [], 'hard': [], 'face_uv': {},
           'outside': 0, 'no_uv': 0, 'uvset': uvset}
    sides = {}      # (low vertex, high vertex) -> [(uv id at low, uv id at high)] one per face
    diags = []
    off = uoff = toff = 0
    for f in range(len(v_counts)):
        k = v_counts[f]
        fv = v_ids[off:off + k]
        nuv = uv_counts[f]
        fu = uv_ids[uoff:uoff + nuv]
        nt = t_counts[f]
        tv = t_verts[toff:toff + 3 * nt]
        off += k
        uoff += nuv
        toff += 3 * nt
        if nuv != k:
            out['no_uv'] += 1
            continue
        uv = [(us[i], vs[i]) for i in fu]
        if not _in_tile(*uv):
            out['outside'] += 1
            continue
        out['face_uv'][f] = list(zip(fv, uv))
        where = {}
        for i, vtx in enumerate(fv):
            where.setdefault(vtx, i)
        for t in range(nt):
            a, b, c = tv[3 * t:3 * t + 3]
            out['tris'].append((f, uv[where[a]], uv[where[b]], uv[where[c]]))
        for i in range(k):
            a, b = fv[i], fv[(i + 1) % k]
            ua, ub = fu[i], fu[(i + 1) % k]
            key, ids = ((a, b), (ua, ub)) if a < b else ((b, a), (ub, ua))
            sides.setdefault(key, []).append(ids)
        if k == 4:
            diags += [(fv[0], fv[2], uv[0], uv[2]), (fv[1], fv[3], uv[1], uv[3])]
        elif k > 4:
            ring = set((fv[i], fv[(i + 1) % k]) for i in range(k))
            ring |= set((b, a) for a, b in ring)
            seen = set()
            for t in range(nt):
                tri = tv[3 * t:3 * t + 3]
                for j in range(3):
                    a, b = tri[j], tri[(j + 1) % 3]
                    if (a, b) in ring or (min(a, b), max(a, b)) in seen:
                        continue
                    seen.add((min(a, b), max(a, b)))
                    diags.append((a, b, uv[where[a]], uv[where[b]]))

    for a, b, pa, pb in diags:
        out['lines'].append(('diag', a, b, pa, pb))
    # real edges: inside a shell = 2 faces with the same UVs at both ends
    for e in range(fn.numEdges):
        a, b = fn.getEdgeVertices(e)
        key = (a, b) if a < b else (b, a)
        ids = sides.get(key)
        if not ids or len(ids) != 2 or ids[0] != ids[1]:
            continue        # border, seam, or a face without UVs / outside the tile
        pa, pb = (us[ids[0][0]], vs[ids[0][0]]), (us[ids[0][1]], vs[ids[0][1]])
        if fn.isEdgeSmooth(e):
            out['lines'].append(('edge', key[0], key[1], pa, pb))
        else:
            out['hard'].append((e, key[0], key[1], pa, pb))
    return out


def picked_meshes():
    """Mesh transforms of the selection (objects of selected components too), in order."""
    out = []
    for item in cmds.ls(sl=True, long=True, objectsOnly=True) or []:
        node = item
        if cmds.nodeType(node) == "mesh":
            node = (cmds.listRelatives(node, parent=True, fullPath=True) or [node])[0]
        if cmds.listRelatives(node, shapes=True, noIntermediate=True, type="mesh", fullPath=True) and node not in out:
            out.append(node)
    return out


_NORMAL_NAME = re.compile(r"(normal|_nrm|_nor|_nml|_n)(\.|_|$)", re.I)


def find_normal_maps(transform):
    """Normal map files used by the material(s) of a mesh, best guess first:
    a file behind a bump2d set to Tangent Space Normals, aiNormalMap, StingrayPBS (TEX_normal_map),
    any input called *normal*, then a file whose name looks like a normal map."""
    shapes = cmds.listRelatives(transform, shapes=True, noIntermediate=True, type="mesh", fullPath=True) or []
    sure, maybe = [], []
    for sg in sorted(set(cmds.listConnections(shapes, type="shadingEngine") or [])):
        for node in cmds.listHistory(sg) or []:
            if cmds.nodeType(node) != "file":
                continue
            path = cmds.getAttr(node + ".fileTextureName") or ""
            if not path:
                continue
            hit = False
            for plug in cmds.listConnections(node, s=False, d=True, plugs=True) or []:
                dest, attr = plug.split(".", 1)
                kind = cmds.nodeType(dest)
                if kind == "bump2d" and attr.startswith("bumpValue"):
                    hit = hit or cmds.getAttr(dest + ".bumpInterp") == 1
                elif kind in ("aiNormalMap", "RedshiftNormalMap", "RedshiftBumpMap") or "normal" in attr.lower():
                    hit = True
            if hit:
                sure.append(path)
            elif _NORMAL_NAME.search(os.path.basename(path)):
                maybe.append(path)
    out = []
    for p in sure + maybe:
        if p not in out:
            out.append(p)
    return out


def vertex_names(name, verts):
    return ["%s.vtx[%d]" % (name, v) for v in sorted(verts)]


def edge_names(name, edges):
    return ["%s.e[%d]" % (name, e) for e in sorted(edges)]


def face_vertices(name, faces):
    """Vertices of these faces (what a spot on the map selects)."""
    import maya.api.OpenMaya as om
    sel = om.MSelectionList()
    sel.add((cmds.listRelatives(name, shapes=True, noIntermediate=True, type="mesh", fullPath=True) or [name])[0])
    fn = om.MFnMesh(sel.getDagPath(0))
    verts = set()
    for f in faces:
        verts.update(fn.getPolygonVertices(f))
    return verts
