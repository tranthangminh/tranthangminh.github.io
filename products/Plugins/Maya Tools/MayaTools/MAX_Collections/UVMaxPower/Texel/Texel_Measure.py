# UV Max Power - Texel tab: texel density of the selection as it lies (the live rows), the shells in
# a range of the Base texel (Select in Range) and the heatmap colours. Texel density =
# pixels of the map per cm (Maya's internal unit): sqrt(UV area / 3D area) x map size, over whole
# UV shells. Also Get / Scale (texel_now: the selected faces) and Set (texel_set: each shell on its own)
# of the Texel Density frame: Maya's texGetTexelDensity / texSetTexelDensity stop on their progress
# bar in 2018 / 2019 ("Maximum value must be greater than minimum value"), and 2027 counts per scene
# unit.
# Whole objects -> all their shells; UVs / faces / edges / shells -> the whole shells they touch.
# Python 2 and 3; numpy (Maya 2022+) only makes the reading faster.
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
import maya.mel as mel
import maya.api.OpenMaya as om

from UVMaxPower.UVMaxPower_Shells import _comps, _dag, _faces_of, _plural

try:
    import numpy as np
except ImportError:
    np = None

# updates on selection: bigger selections wait for Measure (about 0.7 s at this size)
LIVE_MAX_FACES = 100000 if np is None else 300000
BANDS = 13          # colour bands of texel / Base: 0 below 5%, 1 = 5-15% (10%) ... 11 = 105-115% (110%), 12 = 115%+
PCT_EPS = 1e-3      # percent: band edges and Range ends forgive the float32 rounding of the UVs


def _bucket(ratio):
    """Colour band of a texel / Base ratio (same bands for the live rows, the legend, the heatmap):
    each 10% step in the middle of its band, 85-95% = the 90% colour; 85% itself counts up."""
    # Maya keeps UVs as 32-bit floats: a shell scaled to exactly 85% measures 84.9999...%
    return max(0, min(BANDS - 1, int(math.floor((ratio * 100.0 + PCT_EPS + 5.0) / 10.0))))


def _colors():
    """'#rrggbb' of each band, from the one table in UVChecker.mel (MAXUVC_HeatHex)."""
    try:
        return [mel.eval("MAXUVC_HeatHex(%d)" % b) for b in range(BANDS)]
    except RuntimeError:
        return ["#cccccc"] * BANDS


class _Mesh(object):
    """One mesh, current UV set: per face its 3D area (world), UV area and UV shell (-1: no UVs):
    face_a3, face_a2, face_shell; per shell the sums (3D area, UV area)."""

    def __init__(self, mesh):
        dag = _dag(mesh)
        fn = om.MFnMesh(dag)
        self.mesh = mesh
        self.shape = dag.fullPathName()
        uv_set = fn.currentUVSetName()
        us, vs = fn.getUVs(uv_set)
        self.us, self.vs = list(us), list(vs)
        _n, uv_shell = fn.getUvShellsIds(uv_set)
        self.uv_shell = list(uv_shell)
        counts, verts = fn.getVertices()
        uv_counts, uv_ids = fn.getAssignedUVs(uv_set)
        counts, verts, uv_counts, uv_ids = list(counts), list(verts), list(uv_counts), list(uv_ids)
        pts = fn.getPoints(om.MSpace.kWorld)
        if np is not None:
            self._areas_np(counts, verts, uv_counts, uv_ids, pts)
        else:
            self._areas_py(counts, verts, uv_counts, uv_ids, pts)

    def _areas_py(self, counts, verts, uv_counts, uv_ids, pts):
        P = [(p.x, p.y, p.z) for p in pts]
        us, vs, uv_shell = self.us, self.vs, self.uv_shell
        face_shell, face_a3, face_a2 = [], [], []
        sums = {}
        k = ku = 0
        sqrt = math.sqrt
        for f, n in enumerate(counts):
            m = uv_counts[f]
            x0, y0, z0 = P[verts[k]]
            s3 = 0.0
            for i in range(1, n - 1):
                x1, y1, z1 = P[verts[k + i]]
                x2, y2, z2 = P[verts[k + i + 1]]
                ax, ay, az = x1 - x0, y1 - y0, z1 - z0
                bx, by, bz = x2 - x0, y2 - y0, z2 - z0
                cx, cy, cz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
                s3 += sqrt(cx * cx + cy * cy + cz * cz)
            sid = -1
            s2 = 0.0
            if m and m == n:
                w0 = uv_ids[ku]
                u0, v0 = us[w0], vs[w0]
                for i in range(1, m - 1):
                    w1, w2 = uv_ids[ku + i], uv_ids[ku + i + 1]
                    s2 += abs((us[w1] - u0) * (vs[w2] - v0) - (us[w2] - u0) * (vs[w1] - v0))
                sid = uv_shell[w0]
                acc = sums.get(sid)
                if acc is None:
                    sums[sid] = [0.5 * s3, 0.5 * s2]
                else:
                    acc[0] += 0.5 * s3
                    acc[1] += 0.5 * s2
            face_shell.append(sid)
            face_a3.append(0.5 * s3)
            face_a2.append(0.5 * s2)
            k += n
            ku += m
        self.face_shell, self.face_a3, self.face_a2 = face_shell, face_a3, face_a2
        self.sums = sums

    def _areas_np(self, counts, verts, uv_counts, uv_ids, pts):
        counts = np.asarray(counts, dtype=np.int64)
        verts = np.asarray(verts, dtype=np.int64)
        uvc = np.asarray(uv_counts, dtype=np.int64)
        ids = np.asarray(uv_ids, dtype=np.int64)
        P = np.array([(p.x, p.y, p.z) for p in pts], dtype=float).reshape(-1, 3)
        U = np.asarray(self.us, dtype=float)
        V = np.asarray(self.vs, dtype=float)
        shell_of_uv = np.asarray(self.uv_shell, dtype=np.int64)
        F = len(counts)
        starts = np.cumsum(counts) - counts
        ntri = np.maximum(counts - 2, 0)
        tf = np.repeat(np.arange(F), ntri)
        j = np.arange(int(ntri.sum())) - np.repeat(np.cumsum(ntri) - ntri, ntri) + 1
        a = verts[starts[tf]]
        b = verts[starts[tf] + j]
        c = verts[starts[tf] + j + 1]
        cr = np.cross(P[b] - P[a], P[c] - P[a])
        a3 = 0.5 * np.bincount(tf, weights=np.sqrt((cr * cr).sum(axis=1)), minlength=F)
        has = (uvc == counts) & (counts > 0)
        ustarts = np.cumsum(uvc) - uvc
        keep = has[tf]
        tu, ju = tf[keep], j[keep]
        w0 = ids[ustarts[tu]]
        w1 = ids[ustarts[tu] + ju]
        w2 = ids[ustarts[tu] + ju + 1]
        a2 = 0.5 * np.abs((U[w1] - U[w0]) * (V[w2] - V[w0]) - (U[w2] - U[w0]) * (V[w1] - V[w0]))
        auv = np.bincount(tu, weights=a2, minlength=F)
        face_shell = np.full(F, -1, dtype=np.int64)
        face_shell[has] = shell_of_uv[ids[ustarts[has]]]
        ok = face_shell >= 0
        sums = {}
        if ok.any():
            n = int(face_shell[ok].max()) + 1
            s3 = np.bincount(face_shell[ok], weights=a3[ok], minlength=n)
            s2 = np.bincount(face_shell[ok], weights=auv[ok], minlength=n)
            for sid in np.unique(face_shell[ok]):
                sums[int(sid)] = [float(s3[sid]), float(s2[sid])]
        self.face_shell, self.face_a3, self.face_a2 = face_shell.tolist(), a3.tolist(), auv.tolist()
        self.sums = sums

    def shells_of(self, faces):
        """Shell ids the faces touch (faces None = every shell)."""
        if faces is None:
            return sorted(self.sums)
        fs = self.face_shell
        n = len(fs)
        return sorted(set(fs[f] for f in faces if f < n and fs[f] >= 0))

    def texel(self, sid, map_size):
        s3, s2 = self.sums.get(sid, (0.0, 0.0))
        return math.sqrt(s2 / s3) * map_size if s3 > 0 and s2 > 0 else 0.0

    def uvs_of(self, sids):
        """{shell id: [uv ids]} of these shells."""
        want = set(sids)
        out = dict((s, []) for s in want)
        for uv, s in enumerate(self.uv_shell):
            if s in want:
                out[s].append(uv)
        return out

    def faces_of(self, sids):
        want = set(sids)
        return [f for f, s in enumerate(self.face_shell) if s in want]


def _meshes_under(nodes):
    """Mesh transforms (full paths) of objects / groups (their meshes)."""
    out = []
    for node in nodes:
        if not cmds.objExists(node):
            continue
        shapes = cmds.listRelatives(node, allDescendents=True, type="mesh", fullPath=True,
                                    noIntermediate=True) or []
        if cmds.nodeType(node) == "mesh":
            shapes.append(node)
        for shape in shapes:
            if cmds.getAttr(shape + ".intermediateObject"):
                continue
            parent = (cmds.listRelatives(shape, parent=True, fullPath=True) or [None])[0]
            if parent and parent not in out:
                out.append(parent)
    return out


def _scene_meshes():
    shapes = cmds.ls(type="mesh", noIntermediate=True, long=True) or []
    return _meshes_under(shapes)


def _scope(scene_if_empty=False):
    """{mesh transform: set of picked faces, or None = the whole mesh} of the selection.
    Nothing selected and scene_if_empty: every mesh of the scene."""
    sel = cmds.ls(selection=True, long=True) or []
    out = dict((m, None) for m in _meshes_under([x for x in sel if "." not in x]))
    comps = [x for x in sel if "." in x]
    for m, f in _faces_of(comps):
        if m in out and out[m] is None:
            continue
        out.setdefault(m, set()).add(f)
    if not out and not sel and scene_if_empty:
        out = dict((m, None) for m in _scene_meshes())
    return out


def _read(scope):
    """[(_Mesh, shell ids)] of the scope; meshes that cannot be read are left out."""
    out = []
    for mesh in sorted(scope):
        try:
            M = _Mesh(mesh)
        except (RuntimeError, ValueError):
            continue
        sids = M.shells_of(scope[mesh])
        if sids:
            out.append((M, sids))
    return out


def _face_count(scope):
    n = 0
    for mesh, faces in scope.items():
        if faces is not None:
            n += len(faces)
            continue
        try:
            n += om.MFnMesh(_dag(mesh)).numPolygons
        except RuntimeError:
            pass
    return n


def _font(text, color, bold=False):
    s = '<font color="%s">%s</font>' % (color, text)
    return "<b>%s</b>" % s if bold else s


# ---------------------------------------------------------------- called by the MEL UI
def texel_live(map_size=2048, base=10.24, quick=False):
    """Rows 'Label<TAB>value' for the live rows of the Texel tab: Texel, vs Base, Size, then Range
    (2 or more shells) last; nothing selected: no values; a short 'Note' (shown in the Texel row) for
    a hint. Values short: each fixed row is one line (UVMP_ShowRows). quick (updates on selection):
    over LIVE_MAX_FACES faces wait for Measure."""
    map_size = float(map_size)
    base = float(base)
    scope = _scope()
    if not scope:
        return "Texel\t"            # nothing selected: the rows' names only, no values
    if quick:
        n = _face_count(scope)
        if n > LIVE_MAX_FACES:
            return "Note\tBig selection: click Measure"
    read = _read(scope)
    a3 = a2 = 0.0
    texels = []
    box = [None, None, None, None]
    for M, sids in read:
        for sid in sids:
            s3, s2 = M.sums[sid]
            a3 += s3
            a2 += s2
            texels.append(M.texel(sid, map_size))
        if np is not None:
            sh = np.asarray(M.uv_shell)
            mask = np.isin(sh, sids)
            if mask.any():
                u = np.asarray(M.us)[mask]
                v = np.asarray(M.vs)[mask]
                lo_u, lo_v, hi_u, hi_v = float(u.min()), float(v.min()), float(u.max()), float(v.max())
            else:
                continue
        else:
            want = set(sids)
            pick = [i for i, s in enumerate(M.uv_shell) if s in want]
            if not pick:
                continue
            u = [M.us[i] for i in pick]
            v = [M.vs[i] for i in pick]
            lo_u, lo_v, hi_u, hi_v = min(u), min(v), max(u), max(v)
        box = [lo_u if box[0] is None else min(box[0], lo_u), lo_v if box[1] is None else min(box[1], lo_v),
               hi_u if box[2] is None else max(box[2], hi_u), hi_v if box[3] is None else max(box[3], hi_v)]
    if a3 <= 0 or a2 <= 0:
        return "Note\tNo UVs"
    t = math.sqrt(a2 / a3) * map_size
    rows = []
    if base > 0:
        color = _colors()[_bucket(t / base)]
        rows.append(("Texel", "%s px/cm  (%.0f px/m)" % (_font("%.2f" % t, color, True), t * 100.0)))
        rows.append(("vs Base", "%s of %.2f" % (_font("%.0f%%" % (t / base * 100.0), color, True), base)))
    else:
        rows.append(("Texel", "<b>%.2f</b> px/cm  (%.0f px/m)" % (t, t * 100.0)))
    if box[0] is not None:
        rows.append(("Size", "%d x %d px" % (int(round((box[2] - box[0]) * map_size)),
                                             int(round((box[3] - box[1]) * map_size)))))
    if len(texels) > 1:
        rows.append(("Range", "%.2f - %.2f  (%s)" % (min(texels), max(texels), _plural(len(texels), "shell"))))
    return "\n".join("%s\t%s" % r for r in rows)


def texel_now(map_size=2048):
    """Texel density of the selected faces (objects: all their faces; UVs / edges / vertices: the
    faces around them) in px/cm, 0 when nothing with UVs is selected."""
    a3 = a2 = 0.0
    scope = _scope()
    for mesh in scope:
        try:
            M = _Mesh(mesh)
        except (RuntimeError, ValueError):
            continue
        faces = range(len(M.face_shell)) if scope[mesh] is None else scope[mesh]
        for f in faces:
            if M.face_shell[f] >= 0:
                a3 += M.face_a3[f]
                a2 += M.face_a2[f]
    return math.sqrt(a2 / a3) * float(map_size) if a3 > 0 and a2 > 0 else 0.0


def texel_set(texel=10.24, map_size=2048):
    """Every shell the selection touches scaled about the middle of its own box to `texel` px/cm (one
    undo step per mesh, the caller makes it one). Returns a message."""
    from UVMaxPower.UVMaxPower_MeshData import _write
    texel = float(texel)
    if texel <= 0:
        return "Error: the texel density must be above 0."
    done = flat = 0
    for M, sids in _read(_scope()):
        table = {}
        for sid, uvs in M.uvs_of(sids).items():
            now = M.texel(sid, float(map_size))
            if now <= 0:
                flat += 1
                continue
            k = texel / now
            us, vs = [M.us[i] for i in uvs], [M.vs[i] for i in uvs]
            cu, cv = (min(us) + max(us)) / 2.0, (min(vs) + max(vs)) / 2.0
            for i in uvs:
                table[i] = (cu + (M.us[i] - cu) * k, cv + (M.vs[i] - cv) * k)
            done += 1
        if table:
            _write(M.mesh, table)
    if not done and not flat:
        return "Select objects, UV shells, faces or UVs first."
    msg = "Set Texel: %s at %.2f px/cm" % (_plural(done, "shell"), texel)
    if flat:
        msg += ", %s without UV area left alone" % _plural(flat, "shell")
    return msg + "."


def texel_select_range(map_size=2048, base=10.24, low=0, high=80):
    """The shells of the selection (nothing selected: of the scene) whose texel is from low % to
    high % of base. Returns 'message' or 'message\\n<face components>' (MEL selects them as shells)."""
    map_size, base = float(map_size), float(base)
    low, high = float(min(low, high)), float(max(low, high))
    if base <= 0:
        return "Error: set a Base Texel above 0 first."
    read = _read(_scope(scene_if_empty=True))
    total = 0
    faces = set()
    hit = 0
    for M, sids in read:
        inside = []
        for sid in sids:
            t = M.texel(sid, map_size)
            if t <= 0:
                continue
            total += 1
            pct = t / base * 100.0
            if low - PCT_EPS <= pct <= high + PCT_EPS:
                inside.append(sid)
        hit += len(inside)
        for f in M.faces_of(inside):
            faces.add((M.mesh, f))
    if not total:
        return "No UV shells to check."
    span = "between %g%% and %g%% of %.2f px/cm" % (low, high, base)
    if not faces:
        return "No shells %s (%s checked)." % (span, _plural(total, "shell"))
    return "%d of %s %s." % (hit, _plural(total, "shell"), span) + "\n" + " ".join(_comps(faces))


def _ranges(faces):
    """'f[0:9] f[12]' of sorted face ids."""
    out = []
    start = prev = None
    for f in faces + [None]:
        if f is not None and prev is not None and f == prev + 1:
            prev = f
            continue
        if start is not None:
            out.append("f[%d]" % start if start == prev else "f[%d:%d]" % (start, prev))
        start = prev = f
    return " ".join(out)


def texel_heat(map_size=2048, base=10.24, meshes=None):
    """Heatmap colours: first line the message, then 'colour<TAB>shape<TAB>faces' per colour and
    mesh (MEL swaps the materials, UVChecker.mel). meshes: these meshes (shapes or transforms);
    None = the whole meshes of the selection, nothing selected = every mesh of the scene."""
    map_size, base = float(map_size), float(base)
    if base <= 0:
        return "Error: set a Base Texel above 0 first."
    if meshes:
        scope = dict((m, None) for m in _meshes_under(meshes))
    else:
        scope = dict((m, None) for m in _scope(scene_if_empty=True))
    lines = []
    count = [0] * BANDS
    for M, sids in _read(scope):
        by = {}
        for sid in sids:
            t = M.texel(sid, map_size)
            if t <= 0:
                continue
            b = _bucket(t / base)
            by.setdefault(b, []).append(sid)
            count[b] += 1
        for b in sorted(by):
            faces = M.faces_of(by[b])
            if faces:
                lines.append("%d\t%s\t%s" % (b, M.shape, _ranges(faces)))
    if not lines:
        return "No UV shells to colour."
    msg = "Heatmap: %s (%d below 5%% of Base, %d around 100%% (95-105%%), %d from 115%% up)." % (
        _plural(sum(count), "shell"), count[0], count[10], count[12])
    return msg + "\n" + "\n".join(lines)
