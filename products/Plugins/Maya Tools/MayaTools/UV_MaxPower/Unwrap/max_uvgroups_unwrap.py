# MAX UV Groups - Unwrap tab: sew the soft edges back after Automatic Mapping + cut on hard edges,
# without ever closing a loop. Python 2 and 3, no numpy.
#
# Automatic Mapping leaves many small UV pieces. Sewing EVERY soft edge would close loops: a
# cylinder side becomes a tube, a sphere a closed ball, and neither can lie flat. So the pieces are
# joined like a tree (Kruskal): each run of soft edges shared by two pieces is one "seam"; seams are
# taken longest first, and a seam is sewn only when its two pieces are not joined yet. A seam that
# would join two pieces already joined (a loop) stays cut. Every result piece stays a flat sheet
# (a disk): a cylinder keeps one cut along its side, a sphere opens like a cross.
from __future__ import division, print_function

if __name__ == "__main__":
    # Run on its own (pasted in the Script Editor's Python tab): put the tool's folders on sys.path,
    # then load the whole tool and open it (MAX_UVGroupsLib.mel). Imported as a module: skipped.
    import os as _os
    import sys as _sys
    import maya.mel as _mel
    _root = _mel.eval("internalVar -uad") + "scripts/MayaTools/UV_MaxPower"
    for _p in [_root] + [_os.path.join(_root, _f) for _f in ("Common", "Groups", "Layout", "Info", "Unwrap")]:
        if _p not in _sys.path:
            _sys.path.append(_p)
    _mel.eval('source "' + _root + '/MAX_UVGroupsLib.mel"')

import math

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


def _seams(mesh):
    """[(length, [edge ids])] of the seams of a mesh: runs of soft edges whose two faces lie in
    two different UV pieces, one run per connected chain, split by piece pair. Also the pieces of
    each seam: [(length, edges, piece a, piece b)]."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    _count, shell_of_uv = fn.getUvShellsIds(uv_set)
    # (face, vertex) -> uv id, face -> piece
    face_uv = {}
    face_piece = {}
    for f, (verts, uvs) in enumerate(_faces(fn, uv_set)):
        for k, v in enumerate(verts):
            face_uv[(f, v)] = uvs[k] if uvs else -1
        if uvs:
            face_piece[f] = shell_of_uv[uvs[0]]
    # candidate edges per piece pair
    pairs = {}
    points = fn.getPoints(om.MSpace.kObject)
    ite = om.MItMeshEdge(path)
    while not ite.isDone():
        e = ite.index()
        faces = ite.getConnectedFaces()
        if len(faces) == 2 and ite.isSmooth:
            f1, f2 = faces
            v1, v2 = ite.vertexId(0), ite.vertexId(1)
            split = (face_uv.get((f1, v1)) != face_uv.get((f2, v1))
                     or face_uv.get((f1, v2)) != face_uv.get((f2, v2)))
            p1, p2 = face_piece.get(f1), face_piece.get(f2)
            if split and p1 is not None and p2 is not None and p1 != p2:
                key = (min(p1, p2), max(p1, p2))
                length = (points[v1] - points[v2]).length()
                pairs.setdefault(key, []).append((e, v1, v2, length))
        _step(ite)
    # split each pair's edges into connected chains (shared vertices)
    seams = []
    for (a, b), edges in pairs.items():
        left = list(edges)
        while left:
            chain = [left.pop()]
            verts = {chain[0][1], chain[0][2]}
            grown = True
            while grown:
                grown = False
                for item in list(left):
                    if item[1] in verts or item[2] in verts:
                        chain.append(item)
                        verts.update((item[1], item[2]))
                        left.remove(item)
                        grown = True
            # a closed chain (as many edges as vertices) glues a whole boundary loop: leave its
            # shortest edge cut, or the two pieces would close into a ball
            if len(chain) >= 3 and len(chain) == len(verts):
                chain.sort(key=lambda c: c[3])
                chain = chain[1:]
            seams.append((sum(c[3] for c in chain), [c[0] for c in chain], a, b))
    return seams


# ---------------------------------------------------------------- close slits (step 4 of Auto Unwrap)
# A seam the tree left cut can dead-end inside ONE piece (its two sides meet at a tip point). The
# edges that must stay cut are found first: hard edges (needed for baking), seams between two
# pieces, and inside a piece only what keeps it a flat sheet. Every other cut edge of a piece is
# sewn (like UV shell > contained edges > sew, then cutting the kept edges again), then the mesh is
# unfolded again. The kept edges come from a zip, one edge at a time from a tip: an edge is sewn
# only when its two sides already share one end (the tip) and the tip has no other open edge (no
# pinch), so the piece stays a flat sheet (never a tube: no shared end; never closed: both ends
# shared). No angle limit (limit=None); with a limit (radians) the angles missing / too many around
# the tips are added up along the slit and the zip stops before the sum passes it.


def _slit_edges(mesh, limit=None):
    """Edge ids of the slits of a mesh to sew (see above), in zip order."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    _count, shell_of_uv = fn.getUvShellsIds(uv_set)
    points = fn.getPoints(om.MSpace.kObject)
    face_uv = {}
    face_shell = {}
    nbr = {}            # uv -> {uv: number of face sides between them}; 1 = open (border) side
    angle = {}          # uv -> sum of the 3D corner angles of its corners
    for f, (verts, uvs) in enumerate(_faces(fn, uv_set)):
        n = len(verts)
        if not uvs:                     # a face without UVs: never sewn
            continue
        face_shell[f] = shell_of_uv[uvs[0]]
        for k in range(n):
            face_uv[(f, verts[k])] = uvs[k]
            a, b = uvs[k], uvs[(k + 1) % n]
            if a != b:
                nbr.setdefault(a, {})[b] = nbr.setdefault(a, {}).get(b, 0) + 1
                nbr.setdefault(b, {})[a] = nbr.setdefault(b, {}).get(a, 0) + 1
            p = points[verts[k]]
            d1, d2 = points[verts[k - 1]] - p, points[verts[(k + 1) % n]] - p
            if d1.length() > 1e-12 and d2.length() > 1e-12:
                angle[uvs[k]] = angle.get(uvs[k], 0.0) + d1.angle(d2)
    todo = []
    ite = om.MItMeshEdge(path)
    while not ite.isDone():
        faces = ite.getConnectedFaces()
        if len(faces) == 2 and ite.isSmooth:
            f1, f2 = faces
            v1, v2 = ite.vertexId(0), ite.vertexId(1)
            s1 = (face_uv.get((f1, v1)), face_uv.get((f1, v2)))
            s2 = (face_uv.get((f2, v1)), face_uv.get((f2, v2)))
            if None not in s1 + s2 and s1 != s2 and face_shell.get(f1) == face_shell.get(f2):
                todo.append((ite.index(), s1, s2))
        _step(ite)

    parent = {}

    def find(a):
        while parent.get(a, a) != a:
            a = parent[a]
        return a

    curve = {}          # tip uv -> curvature added so far along its slit
    out = []
    changed = True
    while changed and todo:
        changed = False
        rest = []           # not sewn in this pass, same order (no list.remove: O(n) each)
        for item in todo:
            e, (a1, b1), (a2, b2) = item
            a1, b1, a2, b2 = find(a1), find(b1), find(a2), find(b2)
            if a1 == a2 and b1 != b2:
                tip, x, y = a1, b1, b2
            elif b1 == b2 and a1 != a2:
                tip, x, y = b1, a1, a2
            else:
                rest.append(item)
                continue
            open_sides = [u for u, c in nbr.get(tip, {}).items() if c == 1]
            if len(open_sides) != 2 or set(open_sides) != set((x, y)) or y in nbr.get(x, {}):
                rest.append(item)
                continue
            total = curve.get(tip, 0.0) + 2.0 * math.pi - angle.get(tip, 0.0)
            if limit is not None and abs(total) > limit:
                rest.append(item)
                continue
            parent[y] = x                                   # y joins x
            angle[x] = angle.get(x, 0.0) + angle.pop(y, 0.0)
            for u, c in nbr.pop(y, {}).items():
                nbr[u].pop(y, None)
                nbr[u][x] = nbr[u].get(x, 0) + c
                nbr.setdefault(x, {})[u] = nbr.setdefault(x, {}).get(u, 0) + c
            curve[x] = total
            out.append(e)
            changed = True
        todo = rest
    return out


def sew_soft(meshes):
    """Step 3: sew the soft-edge seams of each mesh as a tree (see top). Returns 'sewn kept' (soft
    edges sewn, seams kept cut) as text for the MEL side. Meshes that still have a piece that is
    not a flat sheet (a hole through the mesh: donut, handle) are reported with a warning: cut
    those by hand."""
    sewn = kept = 0
    for mesh in meshes:
        seams = _seams(mesh)
        seams.sort(key=lambda s: -s[0])                     # longest first: shortest cuts left
        union = _Union()
        edges = []
        for length, chain, a, b in seams:
            if union.join(a, b):
                edges.extend(chain)
            else:
                kept += 1
        if edges:
            cmds.polyMapSewMove(["%s.e[%d]" % (mesh, e) for e in edges], limitPieceSize=False)
            sewn += len(edges)
    rep = pieces_report(meshes)
    not_flat = [m.split("|")[-1] for m in meshes if any(not (r[1] == 1 and r[2] == 1) for r in rep[m])]
    if not_flat:
        cmds.warning("UV Max Power: Unwrap: a piece still is not flat (hole through the mesh), "
                     "cut it by hand: " + ", ".join(not_flat))
    return "%d %d" % (sewn, kept)


# ---------------------------------------------------------------- Unfold (steps 3 and 4)
# Unfold3D (u3dUnfold) can fail on a mesh ("Unfold3D process error": Maya 2018 in mayapy failed on
# every mesh from about 700 faces, a 288 face one passed). It used to stop the whole Auto Unwrap
# there. Now that mesh gets Maya's Legacy Unfold (unfold) instead, with a warning; when that fails
# too the mesh keeps its pieces as they are and the next steps still run.


def _unfold(mesh):
    """Unfold one mesh: 'u3d', 'legacy' (Unfold3D failed), or '' (both failed)."""
    if not cmds.pluginInfo("Unfold3D", query=True, loaded=True):
        try:
            cmds.loadPlugin("Unfold3D", quiet=True)
        except RuntimeError:
            pass
    try:
        cmds.u3dUnfold(mesh, iterations=1, pack=0, borderintersection=1, triangleflip=1,
                       mapsize=1024, roomspace=0)
        return "u3d"
    except (RuntimeError, AttributeError) as exc:
        why = str(exc).strip()
    try:
        cmds.unfold(mesh + ".map[*]", iterations=5000, stoppingThreshold=0.001, globalBlend=0.0,
                    globalMethodBlend=0.5, pinUvBorder=False, pinSelected=False, optimizeAxis=0,
                    useScale=False)
        print("UV Max Power: Unwrap: Unfold3D failed on %s (%s), Legacy Unfold used." % (mesh.split("|")[-1], why))
        return "legacy"
    except RuntimeError as exc:
        print("UV Max Power: Unwrap: Unfold3D (%s) and Legacy Unfold (%s) failed on %s, its pieces stay "
              "as projected." % (why, str(exc).strip(), mesh.split("|")[-1]))
        return ""


def _unfold_warn(results):
    """One warning for the meshes that did not get Unfold3D ({mesh: _unfold result})."""
    legacy = [m.split("|")[-1] for m, r in results.items() if r == "legacy"]
    failed = [m.split("|")[-1] for m, r in results.items() if r == ""]
    if legacy:
        cmds.warning("UV Max Power: Unwrap: Unfold3D failed, Legacy Unfold used on: " + ", ".join(legacy))
    if failed:
        cmds.warning("UV Max Power: Unwrap: could not unfold (left as projected): " + ", ".join(failed))


def unfold_meshes(meshes):
    """Step 3 (after the sew): Unfold each mesh (_unfold). Returns 'unfold3d legacy failed'."""
    results = dict((m, _unfold(m)) for m in meshes)
    _unfold_warn(results)
    rs = list(results.values())
    return "%d %d %d" % (rs.count("u3d"), rs.count("legacy"), rs.count(""))


def close_slits(meshes):
    """Step 4: the slits left inside a piece are sewn (see above), then each mesh that got a slit
    sewn is unfolded again (same Unfold as step 3). Returns 'slit edges sewn'."""
    sewn = 0
    results = {}
    for mesh in meshes:
        edges = _slit_edges(mesh)
        if not edges:
            continue
        cmds.polyMapSew(["%s.e[%d]" % (mesh, e) for e in edges])
        results[mesh] = _unfold(mesh)
        sewn += len(edges)
    _unfold_warn(results)
    return "%d" % sewn


def pieces_report(meshes):
    """For tests: per mesh, per UV shell: (faces, Euler number V - E + F of the shell in UV space,
    boundary loops). A flat sheet (disk) has Euler 1 and 1 boundary loop."""
    out = {}
    for mesh in meshes:
        path = _dag(mesh)
        fn = om.MFnMesh(path)
        uv_set = fn.currentUVSetName()
        _n, shell_of_uv = fn.getUvShellsIds(uv_set)
        shells = {}
        for _verts, uvs in _faces(fn, uv_set):
            if not uvs:
                continue
            s = shells.setdefault(shell_of_uv[uvs[0]], {"f": 0, "uv": set(), "e": {}})
            s["f"] += 1
            s["uv"].update(uvs)
            for k in range(len(uvs)):
                e = tuple(sorted((uvs[k], uvs[(k + 1) % len(uvs)])))
                s["e"][e] = s["e"].get(e, 0) + 1
        rows = []
        for s in shells.values():
            border = [e for e, c in s["e"].items() if c == 1]
            # boundary loops: connected components of border edges
            adj = {}
            for a, b in border:
                adj.setdefault(a, []).append(b)
                adj.setdefault(b, []).append(a)
            seen, loops = set(), 0
            for v in adj:
                if v in seen:
                    continue
                loops += 1
                stack = [v]
                while stack:
                    x = stack.pop()
                    if x in seen:
                        continue
                    seen.add(x)
                    stack.extend(adj[x])
            rows.append((s["f"], len(s["uv"]) - len(s["e"]) + s["f"], loops))
        out[mesh] = sorted(rows, reverse=True)
    return out


# ---------------------------------------------------------------- mirror (step 9 of Auto Unwrap)
# A mesh whose two halves are mirror images (local X, Y or Z plane through the middle of its
# bounding box, else the world axes): the negative half gets exactly the UVs of the positive half,
# so both halves lie on top of each other in UV (one texture for both sides; the negative half is
# mirrored by itself, no extra flip). Every vertex needs its mirror vertex and every face its
# mirror face, and the middle must be an edge loop on the plane; otherwise the mesh is left as it
# is (reported).
TOL = 1e-4          # of the bounding box diagonal


def _mirror_map(points, faces, axis, centre, tol):
    """{vertex: mirror vertex} and {face: mirror face} for this plane, or None."""
    cell = tol * 4.0
    grid = {}
    for i, p in enumerate(points):
        grid.setdefault((int(round(p[0] / cell)), int(round(p[1] / cell)), int(round(p[2] / cell))), []).append(i)
    vmap = {}
    for i, p in enumerate(points):
        q = list(p)
        q[axis] = 2.0 * centre - q[axis]
        key = (int(round(q[0] / cell)), int(round(q[1] / cell)), int(round(q[2] / cell)))
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        d = (points[j][0] - q[0]) ** 2 + (points[j][1] - q[1]) ** 2 + (points[j][2] - q[2]) ** 2
                        if d <= tol * tol and (best is None or d < best[0]):
                            best = (d, j)
        if best is None:
            return None
        vmap[i] = best[1]
    by_verts = dict((frozenset(vs), f) for f, vs in enumerate(faces))
    fmap = {}
    for f, vs in enumerate(faces):
        g = by_verts.get(frozenset(vmap[v] for v in vs))
        if g is None:
            return None
        fmap[f] = g
    return vmap, fmap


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


def _mirror_one(mesh):
    """Mirror the UVs of one mesh. Returns the axis name used, or the reason it was left alone."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    pts = [(p.x, p.y, p.z) for p in fn.getPoints(om.MSpace.kObject)]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    tol = max(1e-6, TOL * math.sqrt(sum((hi[i] - lo[i]) ** 2 for i in range(3))))
    face_uv, faces = _uv_topology(path, uv_set)
    found = None
    why = "not symmetric"
    for space, points in (("local", pts), ("world", [(p.x, p.y, p.z) for p in fn.getPoints(om.MSpace.kWorld)])):
        wlo = [min(p[i] for p in points) for i in range(3)]
        whi = [max(p[i] for p in points) for i in range(3)]
        for axis in range(3):
            if whi[axis] - wlo[axis] <= tol:
                continue
            centre = (wlo[axis] + whi[axis]) / 2.0
            maps = _mirror_map(points, faces, axis, centre, tol)
            if not maps:
                continue
            vmap, fmap = maps
            side = [0 if abs(p[axis] - centre) <= tol else (1 if p[axis] > centre else -1) for p in points]
            # face side: +1 / -1, or 0 for a face that is its own mirror (a cylinder cap across the
            # middle: it keeps its UVs, cut away from both halves). A face across the middle that is
            # not its own mirror: this plane does not split the mesh, try the next one.
            fside = []
            for f, vs in enumerate(faces):
                s = set(side[v] for v in vs) - set([0])
                if len(s) == 1:
                    fside.append(s.pop())
                elif fmap[f] == f:
                    fside.append(0)
                else:
                    fside = None
                    break
            if fside is None:
                why = "faces cross the middle (no edge loop on the mirror plane)"
                continue
            if -1 not in fside:
                why = "nothing on one side to mirror"
                continue
            found = (space, axis, vmap, fmap, side, fside)
            break
        if found:
            break
    if not found:
        return None, why
    space, axis, vmap, fmap, side, fside = found
    by_pair, einfo = _edges(path)
    name = "%s %s" % (space, "XYZ"[axis])
    # 1. cut between the parts: + half / - half / faces that are their own mirror
    cut = [e for e, (a, b, fs) in einfo.items()
           if len(fs) == 2 and fside[fs[0]] != fside[fs[1]] and not _is_seam(face_uv, a, b, fs)]
    if cut:
        cmds.polyMapCut(["%s.e[%d]" % (mesh, e) for e in cut])
        face_uv, faces = _uv_topology(path, uv_set)
    # 2. seams of the - half = mirror of the seams of the + half
    to_cut, to_sew = [], []
    for e, (a, b, fs) in einfo.items():
        if not fs or any(fside[f] != -1 for f in fs) or len(fs) != 2:
            continue
        m = by_pair.get((min(vmap[a], vmap[b]), max(vmap[a], vmap[b])))
        if m is None:
            continue
        ma, mb, mfs = einfo[m]
        want = _is_seam(face_uv, ma, mb, mfs)
        have = _is_seam(face_uv, a, b, fs)
        if want and not have:
            to_cut.append(e)
        elif have and not want:
            to_sew.append(e)
    if to_cut:
        cmds.polyMapCut(["%s.e[%d]" % (mesh, e) for e in to_cut])
    if to_sew:
        cmds.polyMapSew(["%s.e[%d]" % (mesh, e) for e in to_sew])
    if to_cut or to_sew:
        face_uv, faces = _uv_topology(path, uv_set)
    # 3. every uv of the - half takes the position of its mirror uv in the + half
    us, vs = fn.getUVs(uv_set)
    new, old = {}, {}
    for f, verts in enumerate(faces):
        if fside[f] != -1:
            continue
        g = fmap[f]
        for v in verts:
            uv = face_uv.get((f, v), -1)
            src = face_uv.get((g, vmap[v]), -1)
            if uv < 0 or src < 0:
                continue
            new[uv] = (us[src], vs[src])
            old[(mesh, uv)] = (us[uv], vs[uv])
    if new:
        from max_uvgroups_write import apply_uvs
        apply_uvs({mesh: new}, old)
    return name, None


def mirror_uvs(meshes):
    """Mirror step of Auto Unwrap on each mesh (see above). Returns 'mirrored skipped' as text;
    the meshes left alone are listed in the Script Editor."""
    done, skipped = [], []
    for mesh in meshes:
        try:
            axis, why = _mirror_one(mesh)
        except RuntimeError as exc:
            axis, why = None, str(exc)
        short = mesh.split("|")[-1]
        if axis:
            done.append("%s (%s)" % (short, axis))
        else:
            skipped.append("%s: %s" % (short, why))
    if done:
        print("UV Max Power: Unwrap: mirrored UVs: " + ", ".join(done))
    if skipped:
        print("UV Max Power: Unwrap: no mirror: " + "; ".join(skipped))
    return "%d %d" % (len(done), len(skipped))

# ---------------------------------------------------------------- blocks (steps 13-14 of Auto Unwrap)
# One scale for every mesh (same texel). The longest UV box side of all meshes sets it: that mesh
# fills a k x k block of cells (10 cells per tile side), every other mesh takes the smallest
# block it fits (1..k cells). Blocks are packed big first, each at the first free spot (rows from
# the top, left to right), so small blocks fill the gaps.
# k starts from the mesh count, k0 = floor(10 / ceil(sqrt(n))) (100 -> 1, 25 -> 2, 9 -> 3, 4 -> 5,
# 1 -> 10): n blocks of k0 always fit. Then k grows while every mesh still fits in the 0-1 tile.
# More than 100 meshes: the 4 tiles U / V 0-2 (0-1 first), then finer cells (20, 40... per tile).
PADDING = 0.05      # of a block, each side
TILES = ((0, 0), (1, 0), (0, 1), (1, 1))     # 0-1 first, then right, up, up-right


def _pack(needs, cells, tiles):
    """Place square blocks (needs[i] cells per side) on `tiles` grids of cells x cells, biggest
    first, each at the first free spot of the first tile that has one. [(tile, row, col)] per
    block, or None when one does not fit."""
    order = sorted(range(len(needs)), key=lambda i: (-needs[i], i))
    grids = [[[False] * cells for _r in range(cells)] for _t in range(tiles)]
    spots = [None] * len(needs)
    for i in order:
        k = needs[i]
        placed = False
        for t in range(tiles):
            g = grids[t]
            for r in range(cells - k + 1):
                for c in range(cells - k + 1):
                    if any(g[rr][cc] for rr in range(r, r + k) for cc in range(c, c + k)):
                        continue
                    for rr in range(r, r + k):
                        for cc in range(c, c + k):
                            g[rr][cc] = True
                    spots[i] = (t, r, c)
                    placed = True
                    break
                if placed:
                    break
            if placed:
                break
        if not placed:
            return None
    return spots


def _needs(sizes, longest, k):
    """Block side (cells) of each mesh when the longest one takes k: the smallest that holds it."""
    out = []
    for s in sizes:
        n = int(math.ceil(s / longest * k - 1e-6)) if longest > 0 else 1
        out.append(max(1, min(k, n)))
    return out


def plan_blocks(sizes):
    """(k, cells per tile, tiles, spots) for these longest box sides: see above."""
    n = len(sizes)
    longest = max(sizes) if sizes else 0.0
    modes = [(10, 1), (10, 4)] + [(10 * 2 ** m, 4) for m in range(1, 8)]
    for cells, tiles in modes:
        per_tile = int(math.ceil(float(n) / tiles))
        k0 = cells // int(math.ceil(math.sqrt(per_tile)))
        if k0 < 1:
            continue
        best = None
        for k in range(k0, 0, -1):                  # k0 should fit; smaller if packing says no
            spots = _pack(_needs(sizes, longest, k), cells, tiles)
            if spots:
                best = (k, spots)
                break
        if not best:
            continue
        k, spots = best
        while k < cells:                            # grow while everything still fits
            more = _pack(_needs(sizes, longest, k + 1), cells, tiles)
            if not more:
                break
            k, spots = k + 1, more
        return k, cells, tiles, spots
    raise RuntimeError("too many meshes to lay out")


def grid_layout(meshes):
    """Steps 13-14 of Auto Unwrap: one scale for all meshes, each into its block (plan_blocks).
    Writes the UVs (one undo step) and returns 'scale k cells' for the MEL side."""
    boxes, data = [], {}
    for mesh in meshes:
        fn = om.MFnMesh(_dag(mesh))
        us, vs = fn.getUVs(fn.currentUVSetName())
        used = sorted(set(fn.getAssignedUVs(fn.currentUVSetName())[1]))
        if not used:
            continue
        u = [us[i] for i in used]
        v = [vs[i] for i in used]
        data[mesh] = (used, us, vs)
        boxes.append((mesh, min(u), max(u), min(v), max(v)))
    if not boxes:
        return "1 1 10"
    sizes = [max(b[2] - b[1], b[4] - b[3]) for b in boxes]
    longest = max(sizes)
    k, cells, tiles, spots = plan_blocks(sizes)
    cell = 1.0 / cells
    scale = k * cell * (1.0 - 2.0 * PADDING) / longest if longest > 0 else 1.0
    new, old = {}, {}
    for (mesh, u0, u1, v0, v1), (t, r, c), need in zip(boxes, spots, _needs(sizes, longest, k)):
        tu, tv = TILES[t]
        bu = tu + (c + need / 2.0) * cell
        bv = tv + 1.0 - (r + need / 2.0) * cell
        cu, cv = (u0 + u1) / 2.0, (v0 + v1) / 2.0
        used, us, vs = data[mesh]
        table = new.setdefault(mesh, {})
        for i in used:
            table[i] = ((us[i] - cu) * scale + bu, (vs[i] - cv) * scale + bv)
            old[(mesh, i)] = (us[i], vs[i])
    from max_uvgroups_write import apply_uvs
    apply_uvs(new, old)
    return "%.6f %d %d" % (scale, k, cells)

# ---------------------------------------------------------------- orient (step 7 of Auto Unwrap)
# After Maya's Orient Shells (polyLayoutUV -rotateForBestFit 3: each shell turned straight to U / V),
# every shell is checked:
#  1. tightest angle: when Maya's box is more than 2% bigger than the smallest bounding rectangle
#     of the shell (rotating calipers, max_uvgroups_shells._min_area_angle), that angle is used;
#  2. up: turned by 0 / 90 / 180 / 270 degrees so the object's +Y (its own axes) points to +V in UV.
#     A lying shell (normal close to Y: tops, bottoms) uses the object's +X -> +U instead.
ORIENT_SLACK = 1.02
LYING = 0.7         # |normal . Y| above this: the shell lies flat, use X -> U


def _shell_data(mesh):
    """[(uv ids, [(face verts, face uvs)])] per UV shell, with us, vs and object-space points."""
    path = _dag(mesh)
    fn = om.MFnMesh(path)
    uv_set = fn.currentUVSetName()
    _n, shell_of_uv = fn.getUvShellsIds(uv_set)
    us, vs = fn.getUVs(uv_set)
    pts = fn.getPoints(om.MSpace.kObject)
    shells = {}
    for verts, uvs in _faces(fn, uv_set):
        if not uvs:
            continue
        s = shells.setdefault(shell_of_uv[uvs[0]], ([], []))
        s[1].append((verts, uvs))
    for s in shells.values():
        s[0].extend(sorted(set(u for _v, uvs in s[1] for u in uvs)))
    return list(shells.values()), us, vs, pts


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


def orient_shells(meshes, stacked_only=False):
    """Maya's Orient Shells on each mesh, then the two checks above. Returns 'shells turned'.
    stacked_only (step 11): only the shells of stacks (2+ shells lying on each other, made by
    step 10); a stack turns as one (same shells, same centre)."""
    turned = 0
    from max_uvgroups_shells import _min_area_angle
    for mesh in meshes:
        faces_of = [mesh + ".f[*]"]
        keep = None
        if stacked_only:
            shells, us, vs, _pts = _shell_data(mesh)
            keep = set(u for g in _stacks(shells, us, vs) if len(g) > 1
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
        for uv_ids, faces in shells:
            if keep is not None and uv_ids[0] not in keep:
                continue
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
            total = math.atan2(math.sin(total), math.cos(total))
            if abs(total) < 1e-6:
                continue
            turned += 1
            c, s = math.cos(total), math.sin(total)
            for u in uv_ids:
                x, y = us[u] - cu, vs[u] - cv
                new.setdefault(mesh, {})[u] = (x * c - y * s + cu, x * s + y * c + cv)
                old[(mesh, u)] = (us[u], vs[u])
        if new:
            from max_uvgroups_write import apply_uvs
            apply_uvs(new, old)
    return "%d" % turned

# ---------------------------------------------------------------- stack similar (step 10)
# Maya's Stack Similar (polyUVStackSimilarShells) turns a shell to fit its twin (a box's back face
# ends upside down) and has no flag against it. So shells are stacked here by MOVING only: inside
# one mesh, shells with the same face / UV count and the same box are compared point by point
# after moving one centre onto the other; when every point lands on a point of the other (within
# 1% of the box), it is stacked. The up direction set in step 7 stays; mirror-image shapes (left /
# right) do not match by a move and stay apart.
STACK_TOL = 0.01


def _all_near(pts, targets, tol):
    """True when every point of pts has a point of targets within tol on both U and V. The
    targets go in a grid of tol cells, so each point looks at 3 x 3 cells only (a dense shell of
    thousands of points was compared with every point of the other: minutes per mesh)."""
    grid = {}
    for a, b in targets:
        grid.setdefault((int(math.floor(a / tol)), int(math.floor(b / tol))), []).append((a, b))
    for x, y in pts:
        i, j = int(math.floor(x / tol)), int(math.floor(y / tol))
        if not any(abs(x - a) <= tol and abs(y - b) <= tol
                   for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b in grid.get((i + di, j + dj), ())):
            return False
    return True


def stack_similar(meshes):
    """Step 10, inside each mesh: stack similar shells by moving only (packed in step 12).
    Returns 'stacked'."""
    stacked = 0
    for mesh in meshes:
        shells, us, vs, _pts = _shell_data(mesh)
        new, old = {}, {}
        pieces = []                                   # [[target info, target points]]
        for uv_ids, faces in shells:
            uu = [us[u] for u in uv_ids]
            vv = [vs[u] for u in uv_ids]
            cu, cv = (min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0
            w, h = max(uu) - min(uu), max(vv) - min(vv)
            item = (uv_ids, faces, cu, cv, w, h)
            tol = STACK_TOL * max(w, h, 1e-9)
            pts = [(us[u] - cu, vs[u] - cv) for u in uv_ids]
            match = None
            for piece in pieces:
                t_ids, t_faces, tcu, tcv, tw, th = piece[0]
                if len(t_ids) != len(uv_ids) or len(t_faces) != len(faces):
                    continue
                if abs(tw - w) > tol or abs(th - h) > tol:
                    continue
                if _all_near(pts, piece[1], tol):
                    match = piece
                    break
            if match is None:
                pieces.append([item, pts])
                continue
            du, dv = match[0][2] - cu, match[0][3] - cv
            stacked += 1
            if abs(du) < 1e-12 and abs(dv) < 1e-12:
                continue
            for u in uv_ids:
                new.setdefault(mesh, {})[u] = (us[u] + du, vs[u] + dv)
                old[(mesh, u)] = (us[u], vs[u])
        if new:
            from max_uvgroups_write import apply_uvs
            apply_uvs(new, old)
    return "%d" % stacked


def _stacks(shells, us, vs):
    """Stacks of a mesh: [[shell index, ...]] of 2+ shells with the same face / UV count lying on
    each other (same box centre and size within STACK_TOL), plus the lone shells as [[index]]."""
    info = []
    for uv_ids, faces in shells:
        uu = [us[u] for u in uv_ids]
        vv = [vs[u] for u in uv_ids]
        info.append(((min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0,
                     max(uu) - min(uu), max(vv) - min(vv), len(uv_ids), len(faces)))
    groups = []
    for i, (cu, cv, w, h, nu, nf) in enumerate(info):
        tol = STACK_TOL * max(w, h, 1e-9)
        for g in groups:
            tu, tv, tw, th, tnu, tnf = info[g[0]]
            if (tnu == nu and tnf == nf and abs(tu - cu) <= tol and abs(tv - cv) <= tol
                    and abs(tw - w) <= tol and abs(th - h) <= tol):
                g.append(i)
                break
        else:
            groups.append([i])
    return groups


# ---------------------------------------------------------------- pack each mesh (step 12)
# The pieces of a mesh (a stack = one piece, never pulled apart) into the smallest SQUARE: MaxRects,
# each piece at the free spot highest up, then furthest left, where it fits (holes beside and under
# big pieces get filled); the square's side is found by a binary search, 3 orders tried per size
# (longest side, area, height; biggest first). No turn, no scale, a 2% gap.
PACK_GAP = 0.02


def _maxrects(boxes, side, order):
    """{index: (x, y)} (y down) of boxes (w, h) in a side x side square, or None when one does not fit."""
    free = [(0.0, 0.0, side, side)]
    spots = {}
    eps = 1e-9
    for i in order:
        w, h = boxes[i]
        best = None
        for fx, fy, fw, fh in free:
            if w <= fw + eps and h <= fh + eps and (best is None or (fy, fx) < best):
                best = (fy, fx)
        if best is None:
            return None
        py, px = best
        spots[i] = (px, py)
        keep, added = [], []
        for fr in free:
            fx, fy, fw, fh = fr
            if px >= fx + fw - eps or px + w <= fx + eps or py >= fy + fh - eps or py + h <= fy + eps:
                keep.append(fr)
                continue
            if px > fx + eps:
                added.append((fx, fy, px - fx, fh))
            if px + w < fx + fw - eps:
                added.append((px + w, fy, fx + fw - px - w, fh))
            if py > fy + eps:
                added.append((fx, fy, fw, py - fy))
            if py + h < fy + fh - eps:
                added.append((fx, py + h, fw, fy + fh - py - h))

        def inside(a, b):
            return (a[0] >= b[0] - eps and a[1] >= b[1] - eps and a[0] + a[2] <= b[0] + b[2] + eps
                    and a[1] + a[3] <= b[1] + b[3] + eps)

        new_added = []
        for k, a in enumerate(added):
            if any(inside(a, b) for b in keep):
                continue
            if any(inside(a, b) and (a != b or j < k) for j, b in enumerate(added) if j != k):
                continue
            new_added.append(a)
        keep = [b for b in keep if not any(inside(b, a) for a in new_added)]
        free = keep + new_added
    return spots


def _square_pack(boxes, gap):
    """Offsets (x, y) with v up (0, 0 = bottom left) of boxes (w, h) in the smallest square found,
    and its side."""
    if not boxes:
        return [], 0.0
    big = [(w + gap, h + gap) for w, h in boxes]
    n = len(big)
    orders = [sorted(range(n), key=lambda i: (-max(big[i]), -big[i][0] * big[i][1], i)),
              sorted(range(n), key=lambda i: (-big[i][0] * big[i][1], i)),
              sorted(range(n), key=lambda i: (-big[i][1], -big[i][0], i))]

    def fit(side):
        for order in orders:
            spots = _maxrects(big, side, order)
            if spots is not None:
                return spots
        return None

    lo = max(math.sqrt(sum(w * h for w, h in big)), max(w for w, h in big), max(h for w, h in big))
    hi = lo * 1.15
    best = fit(hi)
    while best is None:
        lo, hi = hi, hi * 1.3
        best = fit(hi)
    for _ in range(12):
        if hi - lo <= 0.003 * hi:
            break
        mid = (lo + hi) / 2.0
        spots = fit(mid)
        if spots is None:
            lo = mid
        else:
            hi, best = mid, spots
    side = max(max(best[i][0] + big[i][0] for i in range(n)), max(best[i][1] + big[i][1] for i in range(n)))
    return [(best[i][0], side - best[i][1] - big[i][1]) for i in range(n)], side


def pack_shells(meshes):
    """Step 12: each mesh's pieces (stacks move as one) packed into the smallest square found.
    Returns 'pieces'."""
    total = 0
    for mesh in meshes:
        shells, us, vs, _pts = _shell_data(mesh)
        groups = _stacks(shells, us, vs)
        boxes, lows, ids = [], [], []
        for g in groups:
            members = [u for s in g for u in shells[s][0]]
            pu = [us[u] for u in members]
            pv = [vs[u] for u in members]
            boxes.append((max(pu) - min(pu), max(pv) - min(pv)))
            lows.append((min(pu), min(pv)))
            ids.append(members)
        if not boxes:
            continue
        total += len(boxes)
        size = math.sqrt(sum(w * h for w, h in boxes))
        offsets, _side = _square_pack(boxes, PACK_GAP * size)
        x0 = min(l[0] for l in lows)
        y0 = min(l[1] for l in lows)
        table = {}
        for members, (ox, oy), (lu, lv) in zip(ids, offsets, lows):
            du, dv = x0 + ox - lu, y0 + oy - lv
            for u in members:
                table[u] = (us[u] + du, vs[u] + dv)
        _write(mesh, table)
    return "%d" % total


# ---------------------------------------------------------------- straighten grids (step 5)
# A shell whose faces form a full rectangle of n x m cells (every inner UV point in 4 cells, the
# border in 2, 4 corners in 1) is laid as a straight grid. A cell is a quad, or two triangles of a
# split quad: the triangle's diagonal is the edge facing its biggest 3D angle, two triangles sharing
# that edge and both choosing it make one cell. Any other triangle or n-gon: the shell is left as is.
#  1. straighten: column widths / row heights = mean 3D length of their edges, the grid's sides on
#     U / V nearest to how the shell lay, same UV area, same centre;
#  2. Unfold along one direction only (polyOptUvs -optimizeAxis: 1 = V, 2 = U), along the shell's
#     long side, so the points slide to less stretch;
#  3. straighten again: each grid line at the mean of its points. A shell about square
#     (sides within 25%) gets 2 and 3 along V, then along U.
GRID_SQUARE = 1.25
# Any shape (the "Straighten grid shells (any shape)" button): a tapered or bent strip cannot keep
# every cell's 3D size on one width per column / one height per row, so the widths / heights are
# fitted in log space half to each cell's area, half to its own width / height (GRID_FIT_SHAPE:
# 1 = sizes only, 0 = area only). The Unfold along one direction is kept only when it lowers the
# area distortion (else the first straight grid stays), shell by shell.
GRID_FIT_SHAPE = 0.5


def _grid_cells(faces, pts):
    """[[4 uv ids]] cells of a shell (quads, split quads joined), or None."""
    cells, tris = [], []
    for verts, uvs in faces:
        if len(uvs) == 4:
            cells.append(list(uvs))
        elif len(uvs) == 3:
            best, k_best = -1.0, 0
            for k in range(3):
                a = om.MVector(pts[verts[(k + 1) % 3]] - pts[verts[k]])
                b = om.MVector(pts[verts[(k + 2) % 3]] - pts[verts[k]])
                if a.length() < 1e-12 or b.length() < 1e-12:
                    return None
                ang = a.angle(b)
                if ang > best:
                    best, k_best = ang, k
            tris.append((uvs, k_best))
        else:
            return None
    diag = {}
    for t, (uvs, k) in enumerate(tris):
        key = frozenset((uvs[(k + 1) % 3], uvs[(k + 2) % 3]))
        diag.setdefault(key, []).append(t)
    for key, ts in diag.items():
        if len(ts) != 2:
            return None
        (u1, k1), (u2, k2) = tris[ts[0]], tris[ts[1]]
        p, q, r = u1[k1], u1[(k1 + 1) % 3], u1[(k1 + 2) % 3]
        cells.append([p, q, u2[k2], r])           # the diagonal q-r gives way to q-s-r
    return cells


def _grid_coords(cells, n_uvs, any_shape=False):
    """{uv: (i, j)} with (0, 0) at a corner when the cells make a full rectangle, else None.
    any_shape: any shape of cells on the square lattice (L, steps, a bent strip, a frame with a
    hole), as long as every UV point gets one lattice point and no two share one."""
    if not cells:
        return None
    edge_cells = {}
    for c, cell in enumerate(cells):
        if len(set(cell)) != 4:
            return None
        for k in range(4):
            edge_cells.setdefault(frozenset((cell[k], cell[(k + 1) % 4])), []).append(c)
    if any(len(cs) > 2 for cs in edge_cells.values()):
        return None
    coords = {}
    first = cells[0]
    for uv, ij in zip(first, ((0, 0), (1, 0), (1, 1), (0, 1))):
        coords[uv] = ij
    done = set([0])
    todo = [0]
    while todo:
        c = todo.pop()
        cell = cells[c]
        cx = sum(coords[u][0] for u in cell) / 4.0
        cy = sum(coords[u][1] for u in cell) / 4.0
        for k in range(4):
            x, y = cell[k], cell[(k + 1) % 4]
            for nb in edge_cells[frozenset((x, y))]:
                if nb in done:
                    continue
                n = cells[nb]
                m = [t for t in range(4) if set((n[t], n[(t + 1) % 4])) == set((x, y))]
                if not m:
                    return None
                m = m[0]
                a, b, c2, d = n[m], n[(m + 1) % 4], n[(m + 2) % 4], n[(m + 3) % 4]
                pa, pb = coords[a], coords[b]
                ex, ey = pb[0] - pa[0], pb[1] - pa[1]
                px, py = -ey, ex
                if px * ((pa[0] + pb[0]) / 2.0 - cx) + py * ((pa[1] + pb[1]) / 2.0 - cy) < 0:
                    px, py = -px, -py
                for uv, ij in ((c2, (pb[0] + px, pb[1] + py)), (d, (pa[0] + px, pa[1] + py))):
                    if coords.setdefault(uv, ij) != ij:
                        return None
                done.add(nb)
                todo.append(nb)
    if len(done) != len(cells) or len(coords) != n_uvs:
        return None
    if len(set(coords.values())) != len(coords):
        return None
    i0 = min(i for i, j in coords.values())
    j0 = min(j for i, j in coords.values())
    coords = dict((u, (i - i0, j - j0)) for u, (i, j) in coords.items())
    if any_shape:
        return coords
    ni = max(i for i, j in coords.values())
    nj = max(j for i, j in coords.values())
    if ni * nj != len(cells) or (ni + 1) * (nj + 1) != len(coords):
        return None
    return coords


def _grid_place(g, steps_i, steps_j):
    """{uv: (u, v)} of grid g with these column widths / row heights, scaled to g's area."""
    at_i = [0.0]
    for s in steps_i:
        at_i.append(at_i[-1] + s)
    at_j = [0.0]
    for s in steps_j:
        at_j.append(at_j[-1] + s)
    w, h = at_i[-1], at_j[-1]
    if g.get("cells_ij") is not None:                 # any shape: the area of its own cells
        placed = sum(steps_i[i] * steps_j[j] for i, j in g["cells_ij"])
    else:
        placed = w * h
    sc = math.sqrt(g["area"] / placed) if placed > 0 else 1.0
    (aiu, aiv), (aju, ajv) = g["ai"], g["aj"]
    cu, cv = g["centre"]
    out = {}
    for u, (i, j) in g["coords"].items():
        x, y = (at_i[i] - w / 2.0) * sc, (at_j[j] - h / 2.0) * sc
        out[u] = (cu + x * aiu + y * aju, cv + x * aiv + y * ajv)
    return out


def _grid_snap(g, pos):
    """Steps of the grid lines from the points now (each line at the mean of its points along its
    axis), or None when the lines are out of order."""
    steps = []
    for k, axis in ((0, g["ai"]), (1, g["aj"])):
        sums = {}
        for u, ij in g["coords"].items():
            t = pos[u][0] * axis[0] + pos[u][1] * axis[1]
            s = sums.setdefault(ij[k], [0.0, 0])
            s[0] += t
            s[1] += 1
        means = [sums[n][0] / sums[n][1] for n in range(len(sums))]
        d = [b - a for a, b in zip(means, means[1:])]
        if any(x <= 1e-12 for x in d):
            return None
        steps.append(d)
    return steps


def _grid_shell(uv_ids, faces, us, vs, pts, any_shape=False):
    """The grid data of a shell, or None when it is not a full rectangle of cells (any_shape: not a
    lattice of cells of any shape, see _grid_coords)."""
    cells = _grid_cells(faces, pts)
    if cells is None:
        return None
    coords = _grid_coords(cells, len(uv_ids), any_shape)
    if coords is None:
        return None
    vert = {}
    for verts, uvs in faces:
        for v, u in zip(verts, uvs):
            vert[u] = v
    at = dict((ij, u) for u, ij in coords.items())
    ni = max(i for i, j in at)
    nj = max(j for i, j in at)
    cells_ij = None
    cell_area = None
    if any_shape:
        # column widths / row heights fitted to the cells (see GRID_FIT_SHAPE): each cell's 3D
        # width / height (mean of its 2 opposite edges) and area, fitted in log space
        cells_ij, cell_area, data = [], [], []
        for c in cells:
            corner = dict((coords[u], u) for u in c)
            i0 = min(p[0] for p in corner)
            j0 = min(p[1] for p in corner)
            a, b, c2, d = (corner[(i0, j0)], corner[(i0 + 1, j0)], corner[(i0 + 1, j0 + 1)],
                           corner[(i0, j0 + 1)])
            pa, pb, pc, pd = pts[vert[a]], pts[vert[b]], pts[vert[c2]], pts[vert[d]]
            w = (pa.distanceTo(pb) + pd.distanceTo(pc)) / 2.0
            h = (pa.distanceTo(pd) + pb.distanceTo(pc)) / 2.0
            if w <= 1e-12 or h <= 1e-12:
                return None
            cells_ij.append((i0, j0))
            area3 = (om.MVector(pb - pa) ^ om.MVector(pc - pa)).length() / 2.0 + \
                (om.MVector(pc - pa) ^ om.MVector(pd - pa)).length() / 2.0
            cell_area.append(((a, b, c2, d), area3))
            data.append((i0, j0, math.log(w), math.log(h)))
        by_i = [[x for x in data if x[0] == i] for i in range(ni)]
        by_j = [[x for x in data if x[1] == j] for j in range(nj)]
        if not all(by_i) or not all(by_j):
            return None
        lw = [sum(x[2] for x in col) / len(col) for col in by_i]
        lh = [sum(x[3] for x in row) / len(row) for row in by_j]
        k = GRID_FIT_SHAPE
        for _ in range(30):
            lw = [sum((x[2] + x[3] - lh[x[1]]) * (1.0 - k) + x[2] * k for x in col) / len(col)
                  for col in by_i]
            lh = [sum((x[2] + x[3] - lw[x[0]]) * (1.0 - k) + x[3] * k for x in row) / len(row)
                  for row in by_j]
        steps_i = [math.exp(x) for x in lw]
        steps_j = [math.exp(x) for x in lh]
    else:
        def mean_len(a_of, n_lines, n_along):
            out = []
            for a in range(n_lines):
                ls = [pts[vert[at[a_of(a, b)[1]]]].distanceTo(pts[vert[at[a_of(a, b)[0]]]])
                      for b in range(n_along + 1)]
                out.append(sum(ls) / len(ls))
            return out

        steps_i = mean_len(lambda a, b: ((a, b), (a + 1, b)), ni, nj)
        steps_j = mean_len(lambda a, b: ((b, a), (b, a + 1)), nj, ni)
    if not steps_i or not steps_j or min(steps_i + steps_j) <= 1e-12:
        return None
    # the grid's i / j directions as the shell lies now, turned to the nearest U / V
    ei = [0.0, 0.0]
    ej = [0.0, 0.0]
    for (i, j), u in at.items():
        if (i + 1, j) in at:
            n = at[(i + 1, j)]
            ei[0] += us[n] - us[u]
            ei[1] += vs[n] - vs[u]
        if (i, j + 1) in at:
            n = at[(i, j + 1)]
            ej[0] += us[n] - us[u]
            ej[1] += vs[n] - vs[u]
    a = round(math.atan2(ei[1], ei[0]) / (math.pi / 2.0)) * (math.pi / 2.0)
    ai = (round(math.cos(a)), round(math.sin(a)))
    flip = 1.0 if ei[0] * ej[1] - ei[1] * ej[0] >= 0 else -1.0
    aj = (-ai[1] * flip, ai[0] * flip)
    area = 0.0
    for cell in _grid_cells(faces, pts):
        for k in range(4):
            a1, b1 = cell[k], cell[(k + 1) % 4]
            area += us[a1] * vs[b1] - us[b1] * vs[a1]
    uu = [us[u] for u in uv_ids]
    vv = [vs[u] for u in uv_ids]
    return {"coords": coords, "ai": ai, "aj": aj, "area": abs(area) / 2.0,
            "centre": ((min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0),
            "steps": (steps_i, steps_j), "cells_ij": cells_ij, "cell_area": cell_area}


def _grid_area_error(g, pos):
    """Area distortion of grid g at {uv: (u, v)}: area-weighted mean |ln(UV area / 3D area)|, the
    shell's overall scale taken out (lower = closer to 3D)."""
    rows = []
    for (a, b, c, d), area3 in g["cell_area"]:
        s = 0.0
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            s += pos[p][0] * pos[q][1] - pos[q][0] * pos[p][1]
        rows.append((area3, abs(s) / 2.0))
    t3 = sum(r[0] for r in rows)
    tu = sum(r[1] for r in rows)
    if t3 <= 0 or tu <= 0:
        return float("inf")
    k = tu / t3
    return sum(r[0] * abs(math.log(max(r[1], 1e-30) / (r[0] * k))) for r in rows) / t3


def _grid_axes(g):
    """Unfold directions for a grid: [1] (V), [2] (U), or both, long side first."""
    si, sj = sum(g["steps"][0]), sum(g["steps"][1])
    along_u, along_v = (si, sj) if abs(g["ai"][0]) > 0.5 else (sj, si)
    if max(along_u, along_v) <= GRID_SQUARE * min(along_u, along_v):
        return [1, 2]
    return [1] if along_v > along_u else [2]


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
        from max_uvgroups_write import apply_uvs
        apply_uvs(new, old)
    return len(new[mesh])


def straighten_grids(meshes):
    """Step 5: every grid shell straightened, unfolded along one direction, straightened again.
    Returns 'straightened'."""
    return "%d" % _straighten(meshes)[0]


def _straighten(meshes, any_shape=False, picked=None, count_skipped=False):
    """(straightened, skipped): the grid shells of the meshes straightened (step 5 above).
    picked: {mesh: set of uv ids} - only the shells holding one of them. count_skipped: count the
    shells looked at that are not a grid."""
    done = skipped = 0
    for mesh in meshes:
        shells, us, vs, pts = _shell_data(mesh)
        grids = []
        want = None if picked is None else picked.get(mesh)
        for uv_ids, faces in shells:
            if want is not None and not want.intersection(uv_ids):
                continue
            g = _grid_shell(uv_ids, faces, us, vs, pts, any_shape)
            if g is not None:
                grids.append(g)
            elif count_skipped:
                skipped += 1
        if not grids:
            continue
        # 1. straighten
        table = {}
        first = {}                                        # any shape: the first straight grid
        for g in grids:
            placed = _grid_place(g, g["steps"][0], g["steps"][1])
            table.update(placed)
            if any_shape:
                first[id(g)] = placed
        _write(mesh, table)
        # 2. + 3. unfold along V (then U), straighten again
        for axis in (1, 2):
            todo = [g for g in grids if axis in _grid_axes(g)]
            if not todo:
                continue
            ids = [u for g in todo for u in g["coords"]]
            try:
                cmds.polyOptUvs(_uv_ranges(mesh, ids), constructionHistory=True, globalBlend=0.0,
                                globalMethodBlend=0.5, iterations=5000, optimizeAxis=axis,
                                pinSelected=False, pinUvBorder=False, stoppingThreshold=0.001,
                                useScale=False)
            except (RuntimeError, AttributeError) as exc:
                print("UV Max Power: Unwrap: unfold along one direction skipped (%s)" % exc)
                continue
            fn = om.MFnMesh(_dag(mesh))
            nu, nv = fn.getUVs(fn.currentUVSetName())
            pos = dict((u, (nu[u], nv[u])) for u in ids)
            table = {}
            for g in todo:
                steps = _grid_snap(g, pos)
                if steps is None:                 # folded: back to the first straight grid
                    steps = g["steps"]
                g["steps"] = steps
                table.update(_grid_place(g, steps[0], steps[1]))
            _write(mesh, table)
        if any_shape:
            # keep the Unfold along one direction only where it lowered the area distortion
            fn = om.MFnMesh(_dag(mesh))
            nu, nv = fn.getUVs(fn.currentUVSetName())
            table = {}
            for g in grids:
                now = dict((u, (nu[u], nv[u])) for u in g["coords"])
                if _grid_area_error(g, first[id(g)]) < _grid_area_error(g, now):
                    table.update(first[id(g)])
            if table:
                _write(mesh, table)
        done += sum(1 for g in grids if len(g["coords"]) > 4)     # one-cell shells not counted
    return done, skipped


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


def straighten_selected(any_shape=False):
    """The 'Straighten grid shells' buttons (Unwrap frame): selected meshes -> all their grid
    shells, selected components -> only the shells holding them. any_shape: grids of any shape
    (see _grid_coords), else full rectangles only, like step 5. Returns a message."""
    meshes, picked = _picked_uvs()
    if not meshes:
        return "Select meshes, or faces / UVs of the shells to straighten."
    whole = [m for m in meshes if m not in picked]
    done, skipped = _straighten(whole, any_shape, None, True) if whole else (0, 0)
    if picked:
        d2, s2 = _straighten([m for m in meshes if m in picked], any_shape, picked, True)
        done += d2
        skipped += s2
    kind = "grid shells" if any_shape else "rectangle grid shells"
    msg = "%d %s straightened" % (done, kind)
    if skipped:
        msg += ", %d shells skipped (%s)" % (skipped, "not a quad grid" if any_shape
                                             else "not a full rectangle of quads")
    if not done and not skipped:
        msg = "No %s in the selection." % kind
    return msg + "."