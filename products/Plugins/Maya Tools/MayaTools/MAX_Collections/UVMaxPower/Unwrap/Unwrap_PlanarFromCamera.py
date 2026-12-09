# UV Max Power - Unwrap tab, Unwrap. Planar from Camera: project as the view sees it, same UV area and place (snap to axis).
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

import math
import maya.cmds as cmds
import maya.api.OpenMaya as om
from UVMaxPower.UVMaxPower_MeshData import _dag, _face_ranges, _selected_faces, _uv_area, _write


# ---------------------------------------------------------------- planar from camera (Unwrap frame)
# The selected faces are projected flat as the camera sees them (its direction only, no perspective),
# as one new shell with the same UV area as they had (same texel), centred where they were. Snap:
# the nearest front / side / top direction instead of the camera's own (as in View Flatten).
def _camera():
    """Camera of the view used last, else of a visible view, else persp."""
    for p in [cmds.getPanel(withFocus=True)] + (cmds.getPanel(visiblePanels=True) or []):
        if p and cmds.getPanel(typeOf=p) == "modelPanel":
            cam = cmds.modelPanel(p, q=True, camera=True)
            if cam and cmds.objExists(cam):
                return cam
    return "persp"


def _screen(cam, snap):
    """(right, up) of the screen in world space."""
    if cmds.objectType(cam, isAType="shape"):
        cam = cmds.listRelatives(cam, parent=True, fullPath=True)[0]
    m = _dag(cam).inclusiveMatrix()
    back = om.MVector(m.getElement(2, 0), m.getElement(2, 1), m.getElement(2, 2)).normal()
    up = om.MVector(m.getElement(1, 0), m.getElement(1, 1), m.getElement(1, 2))
    if snap:
        def nearest(v, skip):
            i = max((k for k in range(3) if k != skip), key=lambda k: abs(v[k]))
            w = [0.0, 0.0, 0.0]
            w[i] = 1.0 if v[i] > 0 else -1.0
            return i, om.MVector(*w)
        i, back = nearest(back, None)
        up = nearest(up, i)[1]
    right = (up ^ back).normal()
    return right, back ^ right


def planar_from_camera(snap=True):
    """The 'Planar from Camera' button. Returns a message."""
    picked = _selected_faces()
    if not picked:
        return "Select meshes or faces to project."
    right, up = _screen(_camera(), snap)
    total = 0
    for mesh, faces in picked.items():
        fn = om.MFnMesh(_dag(mesh))
        uv_set = fn.currentUVSetName()
        us, vs = fn.getUVs(uv_set)
        old_area, old_box = _uv_area(fn, uv_set, faces, us, vs)
        # the texel of the rest of the mesh, for faces that had no UVs
        if old_area < 1e-12:
            rest = [f for f in range(fn.numPolygons) if f not in set(faces)]
            r_uv, _b = _uv_area(fn, uv_set, rest, us, vs)
            r_3d = sum(fn.getPolygonArea(f, om.MSpace.kWorld) for f in rest)
            old_area = r_uv / r_3d * sum(fn.getPolygonArea(f, om.MSpace.kWorld) for f in faces) if r_3d > 0 and r_uv > 0 else 0.0
        # a shell of its own (polyProjection cuts the faces from the others), then the positions
        cmds.polyProjection(_face_ranges(mesh, faces), type="Planar", mapDirection="x",
                            constructionHistory=True, uvSetName=uv_set)
        fn = om.MFnMesh(_dag(mesh))
        pts = fn.getPoints(om.MSpace.kWorld)
        flat, signed = {}, 0.0
        for f in faces:
            ids, ps = [], []
            for k in range(fn.polygonVertexCount(f)):
                v = fn.getPolygonVertices(f)[k]
                p = om.MVector(pts[v])
                ids.append(fn.getPolygonUVid(f, k, uv_set))
                ps.append((p * right, p * up))
            for i, q in zip(ids, ps):
                flat[i] = q
            for i in range(1, len(ps) - 1):
                signed += ((ps[i][0] - ps[0][0]) * (ps[i + 1][1] - ps[0][1])
                           - (ps[i + 1][0] - ps[0][0]) * (ps[i][1] - ps[0][1]))
        if signed < 0:                          # seen mostly from behind: mirror so it reads right
            flat = dict((i, (-a, b)) for i, (a, b) in flat.items())
        us, vs = fn.getUVs(uv_set)
        tmp_u = list(us)
        tmp_v = list(vs)
        for i, (a, b) in flat.items():
            tmp_u[i], tmp_v[i] = a, b
        new_area, new_box = _uv_area(fn, uv_set, faces, tmp_u, tmp_v)
        if new_area < 1e-12 or new_box is None:
            continue
        if old_area > 1e-12:
            scale = math.sqrt(old_area / new_area)
        else:                                   # nothing to go by: the shell fills the 0-1 tile
            scale = 1.0 / max(new_box[1] - new_box[0], new_box[3] - new_box[2])
        cu, cv = ((old_box[0] + old_box[1]) / 2.0, (old_box[2] + old_box[3]) / 2.0) if old_box else (0.5, 0.5)
        nu, nv = (new_box[0] + new_box[1]) / 2.0, (new_box[2] + new_box[3]) / 2.0
        _write(mesh, dict((i, ((a - nu) * scale + cu, (b - nv) * scale + cv)) for i, (a, b) in flat.items()))
        total += len(faces)
    return "%d face%s projected from the camera%s, same UV area as before." % (
        total, "" if total == 1 else "s", " (snapped to the nearest axis)" if snap else "")
