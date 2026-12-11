# UV Max Power - Unwrap tab, Auto Unwrap. Steps 7 and 11: orient shells (tightest angle, up to +V), a stack turns as one.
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
from UVMaxPower.UVMaxPower_MeshData import _shell_data, _uv_ranges
from UVMaxPower.Unwrap.StackPack_StackSimilar import _stacks


# ---------------------------------------------------------------- orient (step 7 of Auto Unwrap)
# After Maya's Orient Shells (polyLayoutUV -rotateForBestFit 3: each shell turned straight to U / V),
# every shell is checked:
#  1. tightest angle: when Maya's box is more than 2% bigger than the smallest bounding rectangle
#     of the shell (rotating calipers, UVMaxPower_Shells._min_area_angle), that angle is used;
#  2. up: turned by 0 / 90 / 180 / 270 degrees so the object's +Y (its own axes) points to +V in UV.
#     A lying shell (normal close to Y: tops, bottoms) uses the object's +X -> +U instead.
ORIENT_SLACK = 1.02


LYING = 0.7         # |normal . Y| above this: the shell lies flat, use X -> U


def _uv_dir_and_normal(faces, us, vs, pts, axis):
    """Where the 3D direction `axis` goes in UV on these faces (area-weighted, least squares per
    triangle), and the area-weighted normal."""
    du = dv = 0.0
    n = om.MVector(0, 0, 0)
    for verts, uvs in faces:
        for i in range(1, len(verts) - 1):
            p0, p1, p2 = pts[verts[0]], pts[verts[i]], pts[verts[i + 1]]
            e1, e2 = om.MVector(p1 - p0), om.MVector(p2 - p0)
            cr = e1 ^ e2
            area = cr.length()
            if area < 1e-12:
                continue
            n += cr
            a11, a12, a22 = e1 * e1, e1 * e2, e2 * e2
            det = a11 * a22 - a12 * a12
            if abs(det) < 1e-18:
                continue
            b1, b2 = axis * e1, axis * e2
            al = (b1 * a22 - b2 * a12) / det
            be = (b2 * a11 - b1 * a12) / det
            d1u, d1v = us[uvs[i]] - us[uvs[0]], vs[uvs[i]] - vs[uvs[0]]
            d2u, d2v = us[uvs[i + 1]] - us[uvs[0]], vs[uvs[i + 1]] - vs[uvs[0]]
            du += (al * d1u + be * d2u) * area
            dv += (al * d1v + be * d2v) * area
    return du, dv, n.normal() if n.length() > 1e-12 else n


def _stacks_in(shells, us, vs, only):
    """_stacks, each limited to the shells whose uvs are in `only` (None: all shells)."""
    groups = _stacks(shells, us, vs)
    if only is None:
        return groups
    return [[s for s in g if shells[s][0][0] in only] for g in groups]


def orient_shells(meshes, stacked_only=False, picked=None):
    """Maya's Orient Shells on each mesh, then the two checks above. Returns 'shells turned'.
    stacked_only (step 11): only the shells of stacks (2+ shells lying on each other, made by
    step 10); a stack turns as one (same shells, same centre). picked ({mesh: uv ids}, with
    stacked_only): only the stacks among those shells."""
    turned = 0
    from UVMaxPower.UVMaxPower_Shells import _min_area_angle
    for mesh in meshes:
        faces_of = [mesh + ".f[*]"]
        keep = None
        only = (picked or {}).get(mesh) if stacked_only else None
        if stacked_only:
            shells, us, vs, _pts = _shell_data(mesh)
            keep = set(u for g in _stacks_in(shells, us, vs, only) if len(g) > 1
                       for s in g for u in shells[s][0])
            if not keep:
                continue
            faces_of = cmds.polyListComponentConversion(_uv_ranges(mesh, keep), fromUV=True,
                                                        toFace=True, internal=True) or []
            if not faces_of:
                continue
        cmds.polyLayoutUV(faces_of, constructionHistory=True, flipReversed=False, layout=0,
                          layoutMethod=1, percentageSpace=0.2, rotateForBestFit=3, scale=0,
                          separate=0)
        shells, us, vs, pts = _shell_data(mesh)
        new, old = {}, {}
        # Step 11: a stack turns as ONE, by the turn of its shell furthest on +X+Y+Z in 3D. Each
        # shell's own "up" differs: the - half of a mirror (or a twin turned in 3D) would get an
        # extra 180 / 90 degrees and leave the stack.
        lead = {}
        if keep is not None:
            for g in _stacks_in(shells, us, vs, only):
                if len(g) > 1:
                    first = max(g, key=lambda s: _centre_sum(shells[s][1], pts))
                    for s in g:
                        lead[s] = first
        turns = {}
        for i, (uv_ids, faces) in enumerate(shells):
            if keep is not None and uv_ids[0] not in keep:
                continue
            if lead.get(i, i) != i:
                continue
            turns[i] = _turn(mesh, uv_ids, faces, us, vs, pts, _min_area_angle)
        for i, (uv_ids, faces) in enumerate(shells):
            if lead.get(i, i) not in turns:
                continue
            total, cu, cv = turns[lead.get(i, i)]
            if abs(total) < 1e-6:
                continue
            turned += 1
            c, s = math.cos(total), math.sin(total)
            for u in uv_ids:
                x, y = us[u] - cu, vs[u] - cv
                new.setdefault(mesh, {})[u] = (x * c - y * s + cu, x * s + y * c + cv)
                old[(mesh, u)] = (us[u], vs[u])
        if new:
            from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
            apply_uvs(new, old)
    return "%d" % turned


def _centre_sum(faces, pts):
    """x + y + z of the middle of these faces' points (object space): picks the + side of a mirror."""
    ids = set(v for verts, _uvs in faces for v in verts)
    return sum(pts[v].x + pts[v].y + pts[v].z for v in ids) / max(1, len(ids))


def _turn(mesh, uv_ids, faces, us, vs, pts, _min_area_angle):
    """(angle, centre u, centre v) that orients this shell: tightest angle, then up (see above)."""
    pos = dict(((mesh, u), (us[u], vs[u])) for u in uv_ids)
    keys = list(pos)
    uu = [us[u] for u in uv_ids]
    vv = [vs[u] for u in uv_ids]
    cu, cv = (min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0
    # 1. tightest angle
    base = 0.0
    ang = _min_area_angle(keys, pos)
    c, s = math.cos(ang), math.sin(ang)
    ru = [x * c - y * s for x, y in zip(uu, vv)]
    rv = [x * s + y * c for x, y in zip(uu, vv)]
    best_area = (max(ru) - min(ru)) * (max(rv) - min(rv))
    now_area = (max(uu) - min(uu)) * (max(vv) - min(vv))
    if best_area > 0 and now_area > best_area * ORIENT_SLACK:
        base = ang
    # 2. up: object Y -> +V (lying shells: object X -> +U)
    du, dv, nrm = _uv_dir_and_normal(faces, us, vs, pts, om.MVector(0, 1, 0))
    lying = abs(nrm.y) > LYING
    if lying:
        du, dv, _n = _uv_dir_and_normal(faces, us, vs, pts, om.MVector(1, 0, 0))
    c, s = math.cos(base), math.sin(base)
    du, dv = du * c - dv * s, du * s + dv * c        # after the base turn
    want = 0.0 if lying else math.pi / 2.0           # +U or +V
    have = math.atan2(dv, du) if (du or dv) else want
    k = int(round((want - have) / (math.pi / 2.0)))
    total = base + k * math.pi / 2.0
    return math.atan2(math.sin(total), math.cos(total)), cu, cv
