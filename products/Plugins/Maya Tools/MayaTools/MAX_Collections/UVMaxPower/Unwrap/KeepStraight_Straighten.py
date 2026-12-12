# UV Max Power - Unwrap tab, Keep Straight. The kept edges of each UV shell (Add / Remove / rows) and
# Straighten Locked: those edges as straight UV lines, the rest of their shells unfolded around them.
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
from UVMaxPower.UVMaxPower_MeshData import _dag, _edge_ranges, _edges, _face_ranges, _uv_list, _uv_topology, _write
from UVMaxPower.Unwrap.AutoUnwrap_Unfold import _unfold_pinned
from UVMaxPower.Unwrap.KeepStraight_Solver import arap


# ---------------------------------------------------------------- kept edges, one row per UV shell
# A seam edge (UV border) is ONE mesh edge with TWO UV sides, one in each shell. So a row is an
# objectSet (Lock_NN under UVMaxPower_Locks) of the kept edges PLUS the faces of their UV shell: an
# edge is kept on the side whose face is in the set. Faces, not shell ids: shell ids change when UVs
# are cut / sewn, faces stay. Which side Add / Straighten takes for a selected seam edge (_sides):
#   1. the shell most of the selected edges touch (the shell whose border / lines are selected, in
#      one piece or apart, even when a neighbour shell is still selected),
#   2. equal (only the seam two shells share is selected): the shell of UVs / faces / vertices
#      selected with the edges, 3. then the side the edge is already kept on;
#   still equal: both sides, and it says so.
# The list follows the selection (keep_lit): a row is lit when one of its UV shells is selected whole
# (all its faces or all its UVs: Maya's UV Shell selection gives the faces); anything else lights nothing. Straighten Locked: selected edges are
# straightened at once (no Add needed); else the kept edges of the shells selected whole; else nothing.
PREFIX = "Lock_"
CORNER = 60.0     # degrees: a kept line turning more than this (in 3D) is split there (L corner);
                  # the default of the panel's Corner angle field (passed to straighten_locked)
JOINT = 30.0      # lines meeting within 30 degrees of square: one on U, the other on V; within 30 of
                  # straight on: the same axis


def _comps(items):
    """{mesh transform: {"e", "f", "uv", "v": sets of ids, "vf": set of (vertex, face)}} of components."""
    out = {}
    kinds = {om.MFn.kMeshEdgeComponent: "e", om.MFn.kMeshPolygonComponent: "f", om.MFn.kMeshMapComponent: "uv",
             om.MFn.kMeshVertComponent: "v"}
    for item in items or []:
        # one list per item: a list merges the components of one mesh into its first item's type
        sel = om.MSelectionList()
        try:
            sel.add(item)
            path, comp = sel.getComponent(0)
        except (RuntimeError, IndexError):
            continue
        if comp.isNull():
            continue
        path = om.MDagPath(path)
        if path.apiType() == om.MFn.kMesh:
            path.pop()
        c = out.setdefault(path.fullPathName(), {"e": set(), "f": set(), "uv": set(), "v": set(), "vf": set()})
        kind = comp.apiType()
        if kind in kinds:
            c[kinds[kind]].update(om.MFnSingleIndexedComponent(comp).getElements())
        elif kind == om.MFn.kMeshVtxFaceComponent:
            c["vf"].update(tuple(p) for p in om.MFnDoubleIndexedComponent(comp).getElements())
    return out


class _Mesh(object):
    """Topology, UV shells and points of one mesh, read once per call."""

    def __init__(self, mesh):
        self.mesh = mesh
        self.path = _dag(mesh)
        self.fn = om.MFnMesh(self.path)
        self.uv_set = self.fn.currentUVSetName()
        self.face_uv, self.faces = _uv_topology(self.path, self.uv_set)
        _pairs, self.info = _edges(self.path)
        _n, self.shell_of = self.fn.getUvShellsIds(self.uv_set)
        self.pts = self.fn.getPoints(om.MSpace.kObject)
        self.face_shell = []
        for f, verts in enumerate(self.faces):
            u = self.face_uv.get((f, verts[0]), -1) if verts else -1
            self.face_shell.append(self.shell_of[u] if u >= 0 else None)

    def edge_shells(self, e):
        return set(self.face_shell[f] for f in self.info[e][2] if self.face_shell[f] is not None)

    def shell_faces(self, shell):
        return [f for f, s in enumerate(self.face_shell) if s == shell]

    def shells_of(self, faces=(), uvs=(), vtx_faces=(), verts=()):
        out = set(self.face_shell[f] for f in faces if f < len(self.face_shell))
        out.update(self.shell_of[u] for u in uvs if u < len(self.shell_of))
        out.update(self.face_shell[f] for _v, f in vtx_faces if f < len(self.face_shell))
        if verts:
            verts = set(verts)
            out.update(self.face_shell[f] for f, vs in enumerate(self.faces) if verts.intersection(vs))
        out.discard(None)
        return out

    def picked_shells(self, c):
        """Shells of the UVs / faces / vertices of a _comps entry (edges do not count)."""
        return self.shells_of(c["f"], c["uv"], c["vf"], c["v"])


def _cache():
    meshes = {}

    def get(mesh):
        if mesh not in meshes:
            meshes[mesh] = _Mesh(mesh)
        return meshes[mesh]
    return get


def _rows(set_names):
    """[(set, mesh, edge ids, face ids)] of the rows (one mesh per row)."""
    out = []
    for s in set_names or []:
        if not cmds.objExists(s):
            continue
        for mesh, c in _comps(cmds.sets(s, query=True) or []).items():
            out.append((s, mesh, c["e"], c["f"]))
    return out


def _sides(M, edges, prefer, kept=None):
    """{shell: set of edges}: the side(s) each selected edge is taken on, (ties, edges without UVs).
    Scored over ALL the selected edges of the mesh: a seam edge goes to the shell most selected
    edges touch (edges of shell A, some on its seam with B, in one piece or apart: all A). Equal:
    the shells in `prefer` (selected UVs / faces / vertices), then the side the edge is already
    kept on (kept: {edge: shells}); still equal: both. `prefer` never overrides the count (shell A
    still selected while B's border is picked: B)."""
    cand = dict((e, M.edge_shells(e)) for e in edges if e in M.info)
    score = {}
    for c in cand.values():
        for sh in c:
            score[sh] = score.get(sh, 0) + 1
    out, ties, none = {}, 0, 0
    for e, c in cand.items():
        if not c:
            none += 1
            continue
        best = max(score[sh] for sh in c)
        take = set(sh for sh in c if score[sh] == best)
        if len(take) > 1:
            for pref in (prefer, (kept or {}).get(e, ())):
                if take & set(pref):
                    take &= set(pref)
                    break
        ties += len(take) > 1
        for sh in take:
            out.setdefault(sh, set()).add(e)
    return out, ties, none


def _kept_sides(M, mesh, rows):
    """{edge: shells it is kept on} from the rows of this mesh."""
    out = {}
    for _s, m, es, fs in rows:
        if m != mesh:
            continue
        for e in es:
            if e in M.info:
                out.setdefault(e, set()).update(M.face_shell[f] for f in M.info[e][2]
                                                if f in fs and M.face_shell[f] is not None)
    return out


def _full_shells(shell_of, ids):
    """Shells all of whose items are in `ids` (shell_of: shell per UV, or per face; None = none)."""
    size, got = {}, {}
    for sh in shell_of:
        size[sh] = size.get(sh, 0) + 1
    for i in ids:
        if i < len(shell_of):
            got[shell_of[i]] = got.get(shell_of[i], 0) + 1
    return set(sh for sh, n in got.items() if sh is not None and n == size[sh])


def _whole_shells(shell_of, face_shell, c):
    """UV shells selected whole: all their UVs, or all their faces (Maya's UV Shell selection is
    stored as the shell's faces, 2018 and 2027). A few faces / UVs, vertices, edges: none."""
    out = _full_shells(shell_of, c["uv"]) if c["uv"] else set()
    if c["f"]:
        out |= _full_shells(face_shell, c["f"])
    return out


def _face_shells(fn, uv_set, shell_of):
    """UV shell of each face (None without UVs), from one API call."""
    counts, ids = fn.getAssignedUVs(uv_set)
    out, k = [], 0
    for n in counts:
        out.append(shell_of[ids[k]] if n else None)
        k += n
    return out


def keep_lit(all_sets=None):
    """The rows to light in the list, one name per line: rows one of whose UV shells is selected
    whole (_whole_shells). Edges, vertices, a few faces / UVs, whole meshes light nothing."""
    comps = _comps(cmds.ls(sl=True, long=True) or [])
    found, lit = {}, []
    for s, mesh, _es, fs in _rows(all_sets):
        c = comps.get(mesh)
        if not c or not (c["uv"] or c["f"]):
            continue
        if mesh not in found:
            fn = om.MFnMesh(_dag(mesh))
            uv_set = fn.currentUVSetName()
            _n, shell_of = fn.getUvShellsIds(uv_set)
            face_shell = _face_shells(fn, uv_set, shell_of)
            found[mesh] = (face_shell, _whole_shells(shell_of, face_shell, c))
        face_shell, whole = found[mesh]
        if whole and any(face_shell[f] in whole for f in fs if f < len(face_shell)):
            lit.append(s)
    return "\n".join(sorted(set(lit)))


def _next_name():
    i = 1
    while cmds.objExists("%s%02d" % (PREFIX, i)):
        i += 1
    return "%s%02d" % (PREFIX, i)


def _short(mesh):
    return mesh.split("|")[-1]


def _side_note(ties, none):
    out = ""
    if ties:
        out += " %d seam edge%s shared by two shells taken on both sides (select a UV of the shell you" \
               " want with the edges)." % (ties, "" if ties == 1 else "s")
    if none:
        out += " %d edge%s without UVs skipped." % (none, "" if none == 1 else "s")
    return out


def keep_add(all_sets=None, root="UVMaxPower_Locks"):
    """Add button: the selected edges into the row of their UV shell (made when missing). The rows lit
    in the list play no part (they only follow the selection). Returns a message."""
    comps = _comps(cmds.ls(sl=True, long=True) or [])
    if not any(c["e"] for c in comps.values()):
        return "Select the edges to keep straight (in the UV Editor or the viewport)."
    if not cmds.objExists(root):
        root = cmds.sets(empty=True, name=root)
    rows = _rows(all_sets)
    get = _cache()
    added, ties, none, shells = 0, 0, 0, 0
    for mesh, c in comps.items():
        if not c["e"]:
            continue
        M = get(mesh)
        by_shell, t, n = _sides(M, c["e"], M.picked_shells(c), _kept_sides(M, mesh, rows))
        ties += t
        none += n
        for sh, es in sorted(by_shell.items()):
            faces = M.shell_faces(sh)
            fset = set(faces)
            best, hits = None, 0
            for s, m, _es, fs in rows:
                k = len(fs & fset) if m == mesh else 0
                if k > hits:
                    best, hits = s, k
            if best is None:
                best = cmds.sets(empty=True, name=_next_name())
                cmds.sets(best, add=root)
                rows.append((best, mesh, set(), fset))
            cmds.sets(_edge_ranges(mesh, es), add=best)
            cmds.sets(_face_ranges(mesh, faces), add=best)
            added += len(es)
            shells += 1
    if not added:
        return "Nothing added." + _side_note(ties, none)
    return "%d edge%s kept straight on %d UV shell%s.%s" % (
        added, "" if added == 1 else "s", shells, "" if shells == 1 else "s", _side_note(ties, none))


def _drop_empty(set_names):
    """Delete rows left without edges; their count."""
    gone = 0
    for s in set_names or []:
        if cmds.objExists(s) and not any(c["e"] for c in _comps(cmds.sets(s, query=True) or []).values()):
            cmds.delete(s)
            gone += 1
    return gone


def keep_remove(picked=None, all_sets=None):
    """Remove button: the selected edges out of the rows (only the picked rows when some are picked;
    with UVs / faces selected too, only the rows of those shells). No edge selected: the picked rows
    are deleted. Rows left without edges are deleted. picked = the rows lit in the list (their
    shell selected, or clicked). Returns a message."""
    comps = _comps(cmds.ls(sl=True, long=True) or [])
    picked = [s for s in (picked or []) if cmds.objExists(s)]
    if not any(c["e"] for c in comps.values()):
        if not picked:
            return "Select the edges to take out, or pick rows to delete."
        cmds.delete(picked)
        return "%d row%s deleted (the UVs stay as they are)." % (len(picked), "" if len(picked) == 1 else "s")
    get = _cache()
    out = 0
    for s, mesh, es, fs in _rows(picked or all_sets):
        c = comps.get(mesh)
        if not c or not c["e"]:
            continue
        M = get(mesh)
        side = M.picked_shells(c)
        if side and not (M.shells_of(fs) & side):
            continue
        gone = es & c["e"]
        if gone:
            cmds.sets(_edge_ranges(mesh, gone), remove=s)
            out += len(gone)
    deleted = _drop_empty(all_sets)
    msg = "%d edge%s taken out" % (out, "" if out == 1 else "s")
    return msg + (", %d empty row%s deleted." % (deleted, "" if deleted == 1 else "s") if deleted else ".")


def keep_rows(set_names):
    """Rows for the list: 'set<TAB>mesh  UV 3  (12 edges)', by mesh then shell."""
    get = _cache()
    rows = []
    for s, mesh, es, fs in _rows(set_names):
        try:
            shells = sorted(get(mesh).shells_of(fs))
        except RuntimeError:
            shells = []
        label = "%s  UV %s  (%d edge%s)" % (_short(mesh), "+".join(str(sh + 1) for sh in shells) or "?",
                                            len(es), "" if len(es) == 1 else "s")
        rows.append(((_short(mesh), shells), "%s\t%s" % (s, label)))
    return "\n".join(r for _k, r in sorted(rows))


# ---------------------------------------------------------------- straighten
# Relax and straighten in ONE solve (KeepStraight_Solver.arap: every triangle keeps its 3D shape as
# well as it can, the lines are built into the unknowns, so they stay straight but may move and their
# points slide):
#   1. the shells holding the lines are unfolded freely (Unfold3D, the user's own pins kept): the start,
#   2. each shell turned so its lines, on the whole, lie on U / V (directions taken modulo 90 degrees,
#      so square lines agree; not a shell with pins),
#   3. lines are split where 3+ kept edges meet (T, +) and where one turns more than CORNER in 3D
#      (L); lines going straight on through a joint form one group (one shared coordinate), groups
#      meeting square get U and V (one each), a group alone takes the axis nearest to how it lies,
#   4. the solve, per shell,
#   5. each shell scaled back to its UV area before and moved back to its centre (texel and place
#      in the layout kept; not a shell with pins).
# A flipped shell (mirrored UVs) is mirrored in U about its centre first (its pins too), so it goes
# through the steps the right way round (unfolding turns it over anyway), and mirrored back in
# step 5: it stays flipped, its pins exactly where they were.
# Only the shells holding the lines change.


def _runs(pairs, breaks):
    """Runs [(uv ids, 3D lengths)] of UV segments {(a, b): length}, split at nodes of degree != 2
    and at `breaks`; and the number of closed loops left (no end to start from)."""
    nbr = {}
    for (a, b), length in pairs.items():
        nbr.setdefault(a, []).append((b, length))
        nbr.setdefault(b, []).append((a, length))
    used, runs = set(), []
    for start in sorted(nbr):
        if len(nbr[start]) == 2 and start not in breaks:
            continue
        for nxt, length in nbr[start]:
            key = (min(start, nxt), max(start, nxt))
            if key in used:
                continue
            used.add(key)
            ids, lens, cur = [start], [length], nxt
            while True:
                ids.append(cur)
                if len(nbr[cur]) != 2 or cur in breaks:
                    break
                step = [n for n in nbr[cur] if (min(cur, n[0]), max(cur, n[0])) not in used]
                if not step:
                    break
                prev, (cur, length) = cur, step[0]
                used.add((min(prev, cur), max(prev, cur)))
                lens.append(length)
            runs.append((ids, lens))
    left, loops, seen = set(pairs) - used, 0, set()
    for key in left:
        if key[0] in seen:
            continue
        loops += 1
        todo = [key[0]]
        while todo:
            u = todo.pop()
            if u in seen:
                continue
            seen.add(u)
            todo.extend(n for n, _l in nbr[u] if (min(u, n), max(u, n)) in left)
    return runs, loops


def _shell_area(M, shell, us, vs):
    """(UV area, centre u, centre v) of a shell's faces."""
    area = cu = cv = 0.0
    for f, verts in enumerate(M.faces):
        if M.face_shell[f] != shell:
            continue
        ids = [M.face_uv.get((f, v), -1) for v in verts]
        for i in range(1, len(ids) - 1):
            a = ((us[ids[i]] - us[ids[0]]) * (vs[ids[i + 1]] - vs[ids[0]])
                 - (us[ids[i + 1]] - us[ids[0]]) * (vs[ids[i]] - vs[ids[0]])) / 2.0
            a = abs(a)
            area += a
            cu += a * (us[ids[0]] + us[ids[i]] + us[ids[i + 1]]) / 3.0
            cv += a * (vs[ids[0]] + vs[ids[i]] + vs[ids[i + 1]]) / 3.0
    if area <= 0:
        return 0.0, 0.0, 0.0
    return area, cu / area, cv / area


def _flipped(M, shell, us, vs):
    """True when the shell lies mirrored in UV space (signed area of its faces below 0)."""
    area = 0.0
    for f, verts in enumerate(M.faces):
        if M.face_shell[f] != shell:
            continue
        ids = [M.face_uv.get((f, v), -1) for v in verts]
        for i in range(1, len(ids) - 1):
            area += ((us[ids[i]] - us[ids[0]]) * (vs[ids[i + 1]] - vs[ids[0]])
                     - (us[ids[i + 1]] - us[ids[0]]) * (vs[ids[i]] - vs[ids[0]]))
    return area < 0


def _straighten_mesh(M, sides, corner=CORNER):
    """Relax + straighten the kept sides {(edge, face)} of one mesh; a line turning more than `corner`
    degrees in 3D is split there. (lines, loops, clashes, unfold3d ok)."""
    pts = M.pts
    seg, vert = {}, {}
    for e, f in sides:
        a, b, _fs = M.info[e]
        ua, ub = M.face_uv.get((f, a), -1), M.face_uv.get((f, b), -1)
        if ua < 0 or ub < 0 or ua == ub:
            continue
        seg[(min(ua, ub), max(ua, ub))] = (pts[a] - pts[b]).length()
        vert[ua], vert[ub] = a, b
    nbr = {}
    for a, b in seg:
        nbr.setdefault(a, []).append(b)
        nbr.setdefault(b, []).append(a)
    breaks = set()
    for u, ns in nbr.items():
        if len(ns) == 2:
            d1, d2 = pts[vert[ns[0]]] - pts[vert[u]], pts[vert[ns[1]]] - pts[vert[u]]
            if d1.length() > 1e-12 and d2.length() > 1e-12 and math.degrees(d1.angle(d2)) < 180.0 - corner:
                breaks.add(u)
    runs, loops = _runs(seg, breaks)
    loops += sum(1 for r in runs if r[0][0] == r[0][-1])
    runs = [r for r in runs if r[0][0] != r[0][-1]]
    if not runs:
        return 0, loops, 0, True
    mesh = M.mesh
    shells = set(M.shell_of[u] for ids, _l in runs for u in ids)
    target = sorted(set(u for u in M.face_uv.values() if u >= 0 and M.shell_of[u] in shells))
    us, vs = M.fn.getUVs(M.uv_set)
    before = dict((sh, _shell_area(M, sh, us, vs)) for sh in shells)
    pins = cmds.polyPinUV(_uv_list(mesh, target), query=True, value=True) or []
    pinned = set(u for u, p in zip(target, pins) if p > 0.5)
    pinned_shells = set(M.shell_of[u] for u in pinned)
    # flipped shells: the right way round until step 5
    flipped = set(sh for sh in shells if _flipped(M, sh, us, vs))
    kept = dict((u, (us[u], vs[u])) for u in pinned if M.shell_of[u] in flipped)
    if flipped:
        _write(mesh, dict((u, (2.0 * before[M.shell_of[u]][1] - us[u], vs[u]))
                          for u in target if M.shell_of[u] in flipped))

    # 1. free unfold
    ok = _unfold_pinned(mesh, target, [])
    us, vs = M.fn.getUVs(M.uv_set)
    # 2. turn each shell so its lines lie near U / V (angles x4: square lines agree)
    table = {}
    for sh in shells - pinned_shells:
        sx = sy = 0.0
        for ids, _l in runs:
            if M.shell_of[ids[0]] != sh:
                continue
            du, dv = us[ids[-1]] - us[ids[0]], vs[ids[-1]] - vs[ids[0]]
            w = math.hypot(du, dv)
            if w < 1e-12:
                continue
            a = math.atan2(dv, du) * 4.0
            sx += w * math.cos(a)
            sy += w * math.sin(a)
        turn = -math.atan2(sy, sx) / 4.0 if (sx or sy) else 0.0
        if abs(turn) < 1e-9:
            continue
        _area, cu, cv = _shell_area(M, sh, us, vs)
        c, s = math.cos(turn), math.sin(turn)
        for u in target:
            if M.shell_of[u] == sh:
                x, y = us[u] - cu, vs[u] - cv
                table[u] = (cu + x * c - y * s, cv + x * s + y * c)
    if table:
        _write(mesh, table)
        us, vs = M.fn.getUVs(M.uv_set)

    # 3. groups (straight on through a joint = one group) and their axes
    def out_dir(i, at_start):
        seq = runs[i][0] if at_start else runs[i][0][::-1]
        return pts[vert[seq[min(3, len(seq) - 1)]]] - pts[vert[seq[0]]]
    at = {}
    for i, (ids, _l) in enumerate(runs):
        at.setdefault(ids[0], []).append((i, True))
        at.setdefault(ids[-1], []).append((i, False))
    same_c, square_c = math.cos(math.radians(JOINT)), math.sin(math.radians(JOINT))
    group = list(range(len(runs)))

    def find(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i
    square = []
    for node, ends in at.items():
        for x in range(len(ends)):
            for y in range(x + 1, len(ends)):
                (i, si), (j, sj) = ends[x], ends[y]
                di, dj = out_dir(i, si), out_dir(j, sj)
                if i == j or di.length() < 1e-12 or dj.length() < 1e-12:
                    continue
                c = abs(di * dj) / (di.length() * dj.length())
                if c >= same_c:
                    group[find(i)] = find(j)
                elif c <= square_c:
                    square.append((i, j))
    groups = {}
    for i in range(len(runs)):
        groups.setdefault(find(i), []).append(i)
    links = {}
    for i, j in square:
        gi, gj = find(i), find(j)
        if gi != gj:
            links.setdefault(gi, set()).add(gj)
            links.setdefault(gj, set()).add(gi)
    size = dict((g, sum(sum(runs[i][1]) for i in rs)) for g, rs in groups.items())
    axis, clashes = {}, set()
    for start in sorted(groups, key=lambda g: -size[g]):
        if start in axis:
            continue
        du = sum(abs(us[runs[i][0][-1]] - us[runs[i][0][0]]) for i in groups[start])
        dv = sum(abs(vs[runs[i][0][-1]] - vs[runs[i][0][0]]) for i in groups[start])
        axis[start] = du >= dv
        queue = [start]
        while queue:
            g = queue.pop(0)
            for h in links.get(g, ()):
                if h not in axis:
                    axis[h] = not axis[g]
                    queue.append(h)
                elif axis[h] == axis[g]:
                    clashes.add((min(g, h), max(g, h)))
    members = dict((g, sorted(set(u for i in rs for u in runs[i][0]))) for g, rs in groups.items())

    # 4. the solve, per shell
    vert_of = {}
    for (_f, v), u in M.face_uv.items():
        if u >= 0:
            vert_of[u] = v
    table = {}
    for sh in shells:
        ids = [u for u in target if M.shell_of[u] == sh]
        index = dict((u, i) for i, u in enumerate(ids))
        tris = []
        for f, verts in enumerate(M.faces):
            if M.face_shell[f] != sh:
                continue
            uvs = [index[M.face_uv[(f, v)]] for v in verts]
            for i in range(1, len(uvs) - 1):
                tris.append((uvs[0], uvs[i], uvs[i + 1]))
        pos3 = [(pts[vert_of[u]].x, pts[vert_of[u]].y, pts[vert_of[u]].z) for u in ids]
        lines = dict((g, [index[u] for u in members[g] if u in index]) for g in members)
        res = arap(tris, pos3, [(us[u], vs[u]) for u in ids],
                   [l for g, l in lines.items() if l and axis[g]], [l for g, l in lines.items() if l and not axis[g]],
                   [index[u] for u in ids if u in pinned])
        for u, p in zip(ids, res):
            table[u] = p
    _write(mesh, table)
    # 5. area and centre back, flipped shells mirrored back
    us, vs = M.fn.getUVs(M.uv_set)
    table = {}
    for sh in shells - pinned_shells:
        area0, cu0, cv0 = before[sh]
        area1, cu1, cv1 = _shell_area(M, sh, us, vs)
        if area0 <= 0 or area1 <= 0:
            continue
        k = math.sqrt(area0 / area1)
        ku = -k if sh in flipped else k
        for u in target:
            if M.shell_of[u] == sh:
                table[u] = (cu0 + (us[u] - cu1) * ku, cv0 + (vs[u] - cv1) * k)
    for u in target:
        if u not in table and M.shell_of[u] in flipped:        # with pins: place and size kept
            table[u] = kept.get(u) or (2.0 * before[M.shell_of[u]][1] - us[u], vs[u])
    if table:
        _write(mesh, table)
    return len(runs), loops, len(clashes), ok


def straighten_locked(all_sets=None, corner=CORNER):
    """The 'Straighten Locked' button, by what is selected (the rows lit in the list play no part):
    - a mesh with edges selected: those edges, at once (no Add needed), on the side _sides gives
      (the side they are kept on breaks a tie),
    - else the kept edges of the UV shells selected whole (_whole_shells), those shells only.
    Vertices, a few faces / UVs, whole meshes or nothing selected: nothing is done.
    corner: the panel's Corner angle (degrees): a line turning more than that in 3D is split there.
    Returns a message."""
    get = _cache()
    sides, ties, none, lost = {}, 0, 0, 0
    comps = _comps(cmds.ls(sl=True, long=True) or [])
    by_edges = set(m for m, c in comps.items() if c["e"])
    all_rows = _rows(all_sets)
    for mesh in by_edges:
        c, M = comps[mesh], get(mesh)
        by_shell, t, n = _sides(M, c["e"], M.picked_shells(c), _kept_sides(M, mesh, all_rows))
        ties += t
        none += n
        for sh, es in by_shell.items():
            for e in es:
                sides.setdefault(mesh, set()).update((e, f) for f in M.info[e][2] if M.face_shell[f] == sh)
    # whole UV shells selected (no edge on that mesh): the kept edges of those shells only
    by_rows = 0
    for _s, mesh, es, fs in all_rows:
        c = comps.get(mesh)
        if mesh in by_edges or not c or not (c["uv"] or c["f"]):
            continue
        M = get(mesh)
        whole = _whole_shells(M.shell_of, M.face_shell, c)
        if not any(M.face_shell[f] in whole for f in fs if f < len(M.face_shell)):
            continue
        by_rows += 1
        for e in es:
            if e not in M.info:
                continue
            on = [f for f in M.info[e][2] if f in fs]
            if not on:
                lost += 1
            sides.setdefault(mesh, set()).update((e, f) for f in on if M.face_shell[f] in whole)
    if not any(sides.values()):
        return "Nothing to straighten: select edges (straightened at once, no Add needed), or whole UV " \
               "shells with kept edges (their rows light up in the list)." + _side_note(ties, none)
    where = " and ".join(w for w, on in (("the selected edges", by_edges),
                                         ("the kept edges of the selected shells", by_rows)) if on)
    lines = loops = clashes = 0
    legacy = []
    for mesh, pairs in sorted(sides.items()):
        n, lo, cl, ok = _straighten_mesh(get(mesh), pairs, min(179.0, max(1.0, float(corner))))
        lines += n
        loops += lo
        clashes += cl
        if n and not ok:
            legacy.append(_short(mesh))
    if not lines:
        msg = "Nothing straightened in %s" % where
        if loops:
            msg += " (round loops without corners are left alone)"
        return msg + "." + _side_note(ties, none)
    msg = "%d line%s of %s straightened, their shells unfolded." % (lines, "" if lines == 1 else "s", where)
    if loops:
        msg += " %d round loop%s (no corner) left alone." % (loops, "" if loops == 1 else "s")
    if clashes:
        msg += " %d joint%s could not be square (U / V clash): nearest axis kept." % (clashes, "" if clashes == 1 else "s")
    if lost:
        msg += " %d kept edge%s lost their shell's faces (re-Add them)." % (lost, "" if lost == 1 else "s")
    if legacy:
        msg += " Legacy Unfold used on: " + ", ".join(legacy)
    return msg + _side_note(ties, none)
