# UV Max Power - shells: reading UV shells, overlap tests, blocks (clusters), areas, selection
# helpers. Python 2 and 3, no numpy. Everything else builds on this file.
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


# ---------------------------------------------------------------- shells
class Shell(object):
    """One UV shell of one mesh (current UV set)."""

    def __init__(self, mesh, shell_id):
        self.mesh = mesh          # transform or shape path
        self.id = shell_id
        self.uvs = []             # uv ids
        self.faces = []           # [(face index, [uv ids])]
        self.bbox = None          # (umin, vmin, umax, vmax)


def _dag(mesh):
    sel = om.MSelectionList()
    sel.add(mesh)
    dag = sel.getDagPath(0)
    dag.extendToShape()
    return dag


def read_mesh(mesh):
    """Return (fn, us, vs, shells) for the current UV set of `mesh`."""
    fn = om.MFnMesh(_dag(mesh))
    uv_set = fn.currentUVSetName()
    us, vs = fn.getUVs(uv_set)
    count, ids = fn.getUvShellsIds(uv_set)
    shells = [Shell(mesh, i) for i in range(count)]
    for uv, sid in enumerate(ids):
        shells[sid].uvs.append(uv)
    uv_counts, uv_ids = fn.getAssignedUVs(uv_set)
    k = 0
    for face, n in enumerate(uv_counts):
        if n:
            face_uvs = list(uv_ids[k:k + n])
            shells[ids[face_uvs[0]]].faces.append((face, face_uvs))
        k += n
    for s in shells:
        if s.uvs:
            su = [us[i] for i in s.uvs]
            sv = [vs[i] for i in s.uvs]
            s.bbox = (min(su), min(sv), max(su), max(sv))
    return fn, list(us), list(vs), [s for s in shells if s.faces]


# ---------------------------------------------------------------- overlap (auto group)
def _triangles(shell, us, vs):
    """UV triangles of a shell (fan per face), each ((u,v),(u,v),(u,v), bbox). Degenerate ones skipped."""
    tris = []
    for _face, uvs in shell.faces:
        p0 = (us[uvs[0]], vs[uvs[0]])
        for i in range(1, len(uvs) - 1):
            p1 = (us[uvs[i]], vs[uvs[i]])
            p2 = (us[uvs[i + 1]], vs[uvs[i + 1]])
            area2 = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1])
            if abs(area2) < 1e-14:
                continue
            box = (min(p0[0], p1[0], p2[0]), min(p0[1], p1[1], p2[1]),
                   max(p0[0], p1[0], p2[0]), max(p0[1], p1[1], p2[1]))
            tris.append((p0, p1, p2, box))
    return tris


def _boxes_overlap(a, b, eps):
    return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps


def _tris_overlap(t1, t2, eps):
    """True when two triangles share area (separating axis test). Touching edges or corners
    (within eps) do NOT count: only shells that really lie on top of each other."""
    for tri in (t1, t2):
        for i in range(3):
            ax, ay = tri[i]
            bx, by = tri[(i + 1) % 3]
            nx, ny = ay - by, bx - ax          # edge normal
            length = math.hypot(nx, ny)
            if length < 1e-14:
                continue
            nx /= length
            ny /= length
            p1 = [nx * p[0] + ny * p[1] for p in t1[:3]]
            p2 = [nx * p[0] + ny * p[1] for p in t2[:3]]
            if max(p1) <= min(p2) + eps or max(p2) <= min(p1) + eps:
                return False
    return True


def shells_overlap(tris_a, box_a, tris_b, box_b, eps=1e-6):
    if not _boxes_overlap(box_a, box_b, eps):
        return False
    for ta in tris_a:
        if not _boxes_overlap(ta[3], box_b, eps):
            continue
        for tb in tris_b:
            if _boxes_overlap(ta[3], tb[3], eps) and _tris_overlap(ta, tb, eps):
                return True
    return False


class _UnionFind(object):
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, i, j):
        ri, rj = self.find(i), self.find(j)
        if ri != rj:
            self.parent[rj] = ri


INSIDE_TOL = 1e-5      # UV units: a shell touching the outline of the bigger one still lies inside


def _outer_loop(shell, us, vs):
    """[(u, v)] of a shell's outer border: of its border loops (border edges walked in the faces'
    own direction), the one with the biggest area. Holes are the other loops."""
    edges = _boundary_edges(shell)
    nxt = {}
    for a, b in edges:
        nxt.setdefault(a, []).append(b)
    used, loops = set(), []
    for a, b in edges:
        if (a, b) in used:
            continue
        used.add((a, b))
        loop, cur = [a], b
        for _ in range(len(edges)):
            if cur == a:
                break
            step = [c for c in nxt.get(cur, []) if (cur, c) not in used]
            if not step:
                break
            used.add((cur, step[0]))
            loop.append(cur)
            cur = step[0]
        if len(loop) >= 3:
            loops.append([(us[u], vs[u]) for u in loop])
    if not loops:
        return []
    return max(loops, key=_loop_area)


def _in_polygon(p, poly, tol):
    """p inside the polygon, or within tol of its outline."""
    x, y = p
    inside = False
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i - 1]
        bx, by = poly[i]
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy
        t = 0.0 if ll <= 0.0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ll))
        if (ax + t * dx - x) ** 2 + (ay + t * dy - y) ** 2 <= tol * tol:
            return True
        if (ay > y) != (by > y) and x < ax + (y - ay) * dx / dy:
            inside = not inside
    return inside


INSIDE_SMALLER = 0.95  # ... and is clearly smaller: two other shapes of the same outline on each other are a slip


def _loop_area(poly):
    return abs(sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly)))) / 2.0


def _inside_shell(small, big):
    """Every point of the outline of `small` lies inside the outer outline of `big` (on its faces or
    in one of its holes), and `small` is clearly smaller: (outer loop of small, outer loop of big)."""
    return (bool(small) and len(big) >= 3 and _loop_area(small) < INSIDE_SMALLER * _loop_area(big)
            and all(_in_polygon(p, big, INSIDE_TOL) for p in small))


def _box_in(a, b, tol):
    return a[0] >= b[0] - tol and a[1] >= b[1] - tol and a[2] <= b[2] + tol and a[3] <= b[3] + tol


def build_clusters(shells, meshes_data, groups=None, auto=True, eps=1e-6):
    """Clusters (lists of Shell) that must move as one block.

    groups: list of manual groups, each a list of (mesh, face index). A shell joins a group when
            one of its faces is in it (so cutting a grouped shell keeps both halves grouped).
    auto:   True (the check box "Auto Group Overlapping", 15/12): shells laid on each other ON
            PURPOSE are merged (transitively): the same shape stacked (UVMaxPower_Similar.match,
            within STACK_TOL of the box, mirror copies too), or a shell lying wholly inside the outer
            outline of a bigger one (on its faces or in its hole). Shells that only partly overlap
            (a slip) stay apart: Layout / Unstack take them apart, the Check tab reports them.
            "overlap": every pair that really overlaps is merged (the measures: Check Padding /
            the Check tab, Selection Info, Snap to Padding's report).
    """
    uf = _UnionFind(len(shells))
    face_owner = {}
    for i, s in enumerate(shells):
        for face, _uvs in s.faces:
            face_owner[(s.mesh, face)] = i
    for group in groups or []:
        members = sorted(set(face_owner[f] for f in group if f in face_owner))
        for i in members[1:]:
            uf.union(members[0], i)
    if auto:
        raw = (auto == "overlap")
        tris = []
        for s in shells:
            _fn, us, vs = meshes_data[s.mesh]
            tris.append(_triangles(s, us, vs))
        loops, shapes = {}, {}

        def loop(k):
            if k not in loops:
                _fn, us, vs = meshes_data[shells[k].mesh]
                loops[k] = _outer_loop(shells[k], us, vs)
            return loops[k]

        def shape(k):
            if k not in shapes:
                from UVMaxPower.UVMaxPower_Similar import Shape
                _fn, us, vs = meshes_data[shells[k].mesh]
                shapes[k] = Shape([uvs for _f, uvs in shells[k].faces], lambda u: (us[u], vs[u]))
            return shapes[k]

        def stacked(i, j):
            from UVMaxPower.UVMaxPower_Similar import STACK_TOL, in_place, match
            m = match(shape(i), shape(j))
            return m is not None and in_place(m, shape(i), shape(j)) <= STACK_TOL * shape(j).size

        order = sorted(range(len(shells)), key=lambda k: shells[k].bbox[0])
        for x, i in enumerate(order):
            box_i = shells[i].bbox
            for j in order[x + 1:]:
                box_j = shells[j].bbox
                if box_j[0] > box_i[2] + INSIDE_TOL:
                    break                       # sorted by umin: nothing further can touch
                if uf.find(i) == uf.find(j):
                    continue
                if raw:
                    if box_j[0] < box_i[2] - eps and shells_overlap(tris[i], box_i, tris[j], box_j, eps):
                        uf.union(i, j)
                    continue
                if box_j[1] > box_i[3] + INSIDE_TOL or box_i[1] > box_j[3] + INSIDE_TOL:
                    continue
                if _box_in(box_j, box_i, INSIDE_TOL) and _inside_shell(loop(j), loop(i)):
                    uf.union(i, j)
                elif _box_in(box_i, box_j, INSIDE_TOL) and _inside_shell(loop(i), loop(j)):
                    uf.union(i, j)
                elif shells_overlap(tris[i], box_i, tris[j], box_j, eps) and stacked(i, j):
                    uf.union(i, j)
    clusters = {}
    for i, s in enumerate(shells):
        clusters.setdefault(uf.find(i), []).append(s)
    return list(clusters.values())


# ---------------------------------------------------------------- bridges
def _boundary_edges(shell):
    """Directed boundary edges (a, b) as they run in the shell's own faces."""
    count = {}
    directed = []
    for _face, uvs in shell.faces:
        n = len(uvs)
        for i in range(n):
            a, b = uvs[i], uvs[(i + 1) % n]
            key = (a, b) if a < b else (b, a)
            count[key] = count.get(key, 0) + 1
            directed.append((a, b))
    return [(a, b) for (a, b) in directed if count[(a, b) if a < b else (b, a)] == 1]


def _closest_edges(edges_a, edges_b, pos):
    """Pair of boundary edges (one per shell) whose midpoints are closest."""
    best = None
    for ea in edges_a:
        ma = ((pos[ea[0]][0] + pos[ea[1]][0]) * 0.5, (pos[ea[0]][1] + pos[ea[1]][1]) * 0.5)
        for eb in edges_b:
            mb = ((pos[eb[0]][0] + pos[eb[1]][0]) * 0.5, (pos[eb[0]][1] + pos[eb[1]][1]) * 0.5)
            d = (ma[0] - mb[0]) ** 2 + (ma[1] - mb[1]) ** 2
            if best is None or d < best[0]:
                best = (d, ea, eb)
    return best


def _bridges(cluster_shells, key_of, pos):
    """Bridge quads that tie the shells of one cluster into one connected shell (spanning tree,
    nearest shells first). Each bridge uses a boundary edge of each shell, run against the
    shell's own direction, so every edge stays shared by 2 faces (manifold)."""
    if len(cluster_shells) < 2:
        return []
    edges = []
    for s in cluster_shells:
        edges.append([(key_of(s, a), key_of(s, b)) for (a, b) in _boundary_edges(s)])
    used = set()
    connected = [0]
    left = list(range(1, len(cluster_shells)))
    quads = []
    while left:
        best = None
        for i in connected:
            for j in left:
                ea = [e for e in edges[i] if e not in used]
                eb = [e for e in edges[j] if e not in used]
                if not ea or not eb:
                    continue
                found = _closest_edges(ea, eb, pos)
                if found and (best is None or found[0] < best[0]):
                    best = (found[0], i, j, found[1], found[2])
        if best is None:
            return None  # no free boundary edge left: caller falls back
        _d, i, j, (a0, a1), (b0, b1) = best
        used.add((a0, a1))
        used.add((b0, b1))
        quads.append([a1, a0, b1, b0])   # a1->a0 and b1->b0 run against the shells' faces
        connected.append(j)
        left.remove(j)
    return quads


# ---------------------------------------------------------------- similarity fit
def fit_similarity(src, dst):
    """Best uniform scale s, angle (radians) and translation so that dst ~ s*R*src + t.
    Returns (s, angle, src_centroid, dst_centroid)."""
    n = len(src)
    cx = sum(p[0] for p in src) / n
    cy = sum(p[1] for p in src) / n
    dx = sum(p[0] for p in dst) / n
    dy = sum(p[1] for p in dst) / n
    a = b = var = 0.0
    for (px, py), (qx, qy) in zip(src, dst):
        px -= cx
        py -= cy
        qx -= dx
        qy -= dy
        a += px * qx + py * qy
        b += px * qy - py * qx
        var += px * px + py * py
    if var <= 0.0:
        return 1.0, 0.0, (cx, cy), (dx, dy)
    angle = math.atan2(b, a)
    scale = math.hypot(a, b) / var
    return scale, angle, (cx, cy), (dx, dy)


# ---------------------------------------------------------------- layout
def _uv_components(mesh, uv_ids):
    """'mesh.map[a:b]' strings with consecutive ids merged."""
    out = []
    ids = sorted(set(uv_ids))
    start = prev = ids[0]
    for i in ids[1:]:
        if i == prev + 1:
            prev = i
            continue
        out.append("%s.map[%d:%d]" % (mesh, start, prev))
        start = prev = i
    out.append("%s.map[%d:%d]" % (mesh, start, prev))
    return out


def texel_density(clusters, map_size):
    """Average texel density of these shells with their CURRENT UVs, in pixels per cm (Maya's
    internal unit, whatever the UI unit): sqrt(UV area x map size^2 / 3D area) over all faces."""
    faces_by_mesh = {}
    for c in clusters:
        for s in c:
            faces_by_mesh.setdefault(s.mesh, []).extend(s.faces)
    a3 = auv = 0.0
    for mesh, faces in faces_by_mesh.items():
        try:
            fn = om.MFnMesh(_dag(mesh))
            us, vs = fn.getUVs(fn.currentUVSetName())
        except RuntimeError:
            continue
        x, y = _area3d_uv(fn, faces, us, vs)
        a3 += x
        auv += y
    return math.sqrt(auv / a3) * map_size if a3 > 0 and auv > 0 else 0.0


def texel_text(px_per_cm):
    """'10.24 px/cm (1024 px/m)' for the Result rows."""
    return "%.2f px/cm (%.0f px/m)" % (px_per_cm, px_per_cm * 100.0)


def _area3d_uv(fn, shells_faces, us, vs):
    """3D area and UV area of a list of faces (for equal texel density)."""
    a3 = auv = 0.0
    points = fn.getPoints(om.MSpace.kWorld)
    face_verts = {}
    for face, uv_ids in shells_faces:
        verts = fn.getPolygonVertices(face)
        p0 = points[verts[0]]
        for i in range(1, len(verts) - 1):
            v1 = points[verts[i]] - p0
            v2 = points[verts[i + 1]] - p0
            a3 += (v1 ^ v2).length() * 0.5
        u0, w0 = us[uv_ids[0]], vs[uv_ids[0]]
        for i in range(1, len(uv_ids) - 1):
            u1, w1 = us[uv_ids[i]] - u0, vs[uv_ids[i]] - w0
            u2, w2 = us[uv_ids[i + 1]] - u0, vs[uv_ids[i + 1]] - w0
            auv += abs(u1 * w2 - u2 * w1) * 0.5
    return a3, auv


def _unique_shells(shells, pos, tol=1e-5):
    """Drop shells lying exactly on top of another one of the same cluster (stacked copies):
    the proxy needs one copy only, and two identical shells tied by a zero-area bridge made
    u3dLayout overlap clusters. The move measured on the copy is applied to all of them."""
    if len(shells) < 2:
        return list(shells)
    kept = []
    seen = []
    for s in sorted(shells, key=lambda x: -len(x.uvs)):
        sig = frozenset((int(round(pos[(s.mesh, uv)][0] / tol)), int(round(pos[(s.mesh, uv)][1] / tol)))
                        for uv in s.uvs)
        if any(sig <= other for other in seen):
            continue
        seen.append(sig)
        kept.append(s)
    return kept


def _convex_hull(keys, pos):
    """Keys of the convex hull (counter-clockwise), monotone chain."""
    pts = sorted(set(keys), key=lambda k: (pos[k][0], pos[k][1]))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return ((pos[a][0] - pos[o][0]) * (pos[b][1] - pos[o][1])
                - (pos[a][1] - pos[o][1]) * (pos[b][0] - pos[o][0]))

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 1e-14:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 1e-14:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _min_area_angle(keys, pos):
    """Angle (radians) that turns the hull of `keys` so its smallest bounding rectangle is
    axis aligned (rotating calipers: the best rectangle has a side on a hull edge)."""
    hull = _convex_hull(keys, pos)
    if len(hull) < 3:
        return 0.0
    best = None
    pts = [pos[k] for k in hull]
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        ang = math.atan2(y1 - y0, x1 - x0)
        c, s = math.cos(-ang), math.sin(-ang)
        xs = [x * c - y * s for x, y in pts]
        ys = [x * s + y * c for x, y in pts]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if best is None or area < best[0] - 1e-12:
            best = (area, -ang)
    return best[1]


def _poly_area(shell, pos):
    area = 0.0
    for _face, uvs in shell.faces:
        u0, v0 = pos[(shell.mesh, uvs[0])]
        for i in range(1, len(uvs) - 1):
            u1, v1 = pos[(shell.mesh, uvs[i])]
            u2, v2 = pos[(shell.mesh, uvs[i + 1])]
            area += abs((u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0)) * 0.5
    return area


class Progress(object):
    """Real progress in Maya's progress window (nothing in batch mode). Esc cancels.
    With a budget (seconds) every status starts with the time spent, e.g. '53 / 90 s'."""

    def __init__(self, title, enabled=True, budget=None):
        import time
        self.on = enabled and not cmds.about(batch=True)
        self.start = time.time()
        self.budget = budget
        if self.on:
            cmds.progressWindow(title=title, progress=0, maxValue=1000, status="Starting...",
                                isInterruptable=True)

    def update(self, fraction, status):
        if self.on:
            if self.budget:
                import time
                status = "%d / %d s   %s" % (int(time.time() - self.start), int(round(self.budget)), status)
            cmds.progressWindow(edit=True, progress=int(max(0.0, min(1.0, fraction)) * 1000), status=status)

    def cancelled(self):
        return self.on and cmds.progressWindow(query=True, isCancelled=True)

    def close(self):
        if self.on:
            cmds.progressWindow(endProgress=True)
            self.on = False


# ---------------------------------------------------------------- entry points called by the MEL UI
def _selected_meshes():
    """Mesh transforms (full paths) of the selection: objects, their children, or components."""
    out = []
    for node in cmds.ls(selection=True, objectsOnly=True, long=True) or []:
        shapes = cmds.listRelatives(node, allDescendents=True, type="mesh", fullPath=True,
                                    noIntermediate=True) or []
        if cmds.nodeType(node) == "mesh":
            shapes.append(node)
        for shape in shapes:
            if cmds.getAttr(shape + ".intermediateObject"):
                continue
            transform = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
            if transform not in out:
                out.append(transform)
    return out


_WARNED = set()


def _warn_once(text):
    """A warning shown once per Maya session (group reads run often)."""
    if text not in _WARNED:
        _WARNED.add(text)
        cmds.warning(text)


def _group_faces(group_sets):
    """[[(mesh transform full path, face index), ...] per group set]."""
    groups = []
    for set_name in group_sets or []:
        faces = []
        members = cmds.sets(set_name, query=True) or []
        if members:
            sel = om.MSelectionList()
            for m in members:
                try:
                    sel.add(m)
                except RuntimeError:    # gone, or a name 2 objects share: say so (once), skip it
                    _warn_once("UV Max Power: %s holds %s, which Maya cannot find (gone, or a name two "
                               "objects share): left out of the group." % (set_name, m))
            for i in range(sel.length()):
                try:
                    dag, comp = sel.getComponent(i)
                except RuntimeError:
                    continue
                if comp.isNull() or comp.apiType() != om.MFn.kMeshPolygonComponent:
                    continue
                if dag.apiType() == om.MFn.kMesh:
                    dag.pop()
                path = dag.fullPathName()
                for f in om.MFnSingleIndexedComponent(comp).getElements():
                    faces.append((path, f))
        groups.append(faces)
    return groups


def _read_all(meshes):
    data, shells = {}, []
    for m in meshes:
        fn, us, vs, sh = read_mesh(m)
        data[m] = (fn, us, vs)
        shells.extend(sh)
    return data, shells


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


# ---------------------------------------------------------------- whole shells in groups / pins
# A UV shell belongs to ONE group and ONE pin at most. New / Add / Remove always take the whole
# shells of the selection; a shell that already is in another set of the same kind is moved.
# The panel also follows the selection (on_selection): picking a shell can pick its whole group.
def _mesh_shells(mesh):
    """(face -> shell id, shell id -> [faces]) of the current UV set. Faces without UVs are left out."""
    try:
        fn = om.MFnMesh(_dag(mesh))
        uv_set = fn.currentUVSetName()
        _count, ids = fn.getUvShellsIds(uv_set)
        uv_counts, uv_ids = fn.getAssignedUVs(uv_set)
    except RuntimeError:
        return {}, {}
    face_sid, sid_faces = {}, {}
    k = 0
    for face, n in enumerate(uv_counts):
        if n:
            sid = ids[uv_ids[k]]
            face_sid[face] = sid
            sid_faces.setdefault(sid, []).append(face)
        k += n
    return face_sid, sid_faces


class _Tables(object):
    """_mesh_shells per mesh, read once per call."""

    def __init__(self):
        self.data = {}

    def get(self, mesh):
        if mesh not in self.data:
            self.data[mesh] = _mesh_shells(mesh)
        return self.data[mesh]

    def shell(self, mesh, face):
        """Shell key of a face: (mesh, shell id), or (mesh, -1 - face) for a face without UVs."""
        sid = self.get(mesh)[0].get(face)
        return (mesh, sid if sid is not None else -1 - face)

    def faces(self, key):
        mesh, sid = key
        if sid < 0:
            return [(mesh, -1 - sid)]
        return [(mesh, f) for f in self.get(mesh)[1].get(sid, [])]


def _faces_of(items):
    """{(mesh transform path, face)} of any components / objects (converted to faces)."""
    out = set()
    if not items:
        return out
    faces = cmds.polyListComponentConversion(items, toFace=True) or []
    if not faces:
        return out
    sel = om.MSelectionList()
    for f in faces:
        try:
            sel.add(f)
        except RuntimeError:
            pass
    for i in range(sel.length()):
        try:
            dag, comp = sel.getComponent(i)
        except RuntimeError:
            continue
        if comp.isNull() or comp.apiType() != om.MFn.kMeshPolygonComponent:
            continue
        if dag.apiType() == om.MFn.kMesh:
            dag.pop()
        path = dag.fullPathName()
        for f in om.MFnSingleIndexedComponent(comp).getElements():
            out.add((path, f))
    return out


def _whole(faces, tables):
    """Shell keys and all faces of the shells the faces touch."""
    shells = set(tables.shell(m, f) for m, f in faces)
    out = set()
    for key in shells:
        out.update(tables.faces(key))
    return shells, out


def _comps(faces):
    """Face component strings ('|mesh.f[3:9]') of {(mesh, face)}, in ranges."""
    by_mesh = {}
    for m, f in faces:
        by_mesh.setdefault(m, []).append(f)
    out = []
    for m in sorted(by_mesh):
        fs = sorted(by_mesh[m])
        start = prev = fs[0]
        for f in fs[1:] + [None]:
            if f is not None and f == prev + 1:
                prev = f
                continue
            out.append("%s.f[%d]" % (m, start) if start == prev else "%s.f[%d:%d]" % (m, start, prev))
            if f is not None:
                start = prev = f
    return out


def _mesh_transforms(nodes):
    """Mesh transforms (full paths) of nodes: transforms with a mesh, or mesh shapes."""
    out = set()
    for node in nodes:
        if not cmds.objExists(node):
            continue
        if cmds.nodeType(node) == "mesh":
            parents = cmds.listRelatives(node, parent=True, fullPath=True) or []
            out.update(parents)
        elif cmds.listRelatives(node, shapes=True, type="mesh", noIntermediate=True):
            out.update(cmds.ls(node, long=True))
    return out
