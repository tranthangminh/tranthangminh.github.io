# UV Max Power - Check tab: what is wrong with the UVs after a layout, one row each. The shells of
# the selection (objects: all their shells; components: the whole shells they touch), nothing
# selected: the scene. Python 2 (Maya 2018) and 3, no numpy.
#   padding  border UVs closer than Shell padding + offset to another block (Check Padding)
#   overlap  shells partly lying on another one (a stack of the same shape, or a shell wholly inside a
#            bigger one, is fine: build_clusters auto)
#   stacks   stacks of the same shape not exactly on each other (Stack Similar aligns them)
#   self     shells folded onto themselves (two faces of one shell overlap)
#   tiny     shells smaller than N pixels (their longer side)
#   zero     faces with (almost) no UV area, and faces without UVs
#   flipped  shells mirrored (UVs wound the other way) that do not lie on an unflipped twin
#   outside  shells out of the 0-1 tile, or across the edge of a tile
#   hard     hard edges that are not UV seams (normal maps bake a line there)
#   uvset    meshes with more than one UV set, or not on map1
# Padding, overlap and stacks: Layout/Layout_CheckPadding.find_padding; the same shape:
# UVMaxPower_Similar (the one test Stack Similar uses too).
# Fix (stacks, hard, zero only): check_fix; Loose stack: each UV on its pair, Hard edge: Soften Inner
# Edges, Zero UV: the faces projected + unfolded on their own, moved to tile U -1 V 1.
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

from UVMaxPower.UVMaxPower_Blocks import scope
from UVMaxPower.UVMaxPower_Shells import _mesh_transforms, _plural, _read_all, _triangles, _tris_overlap, build_clusters
from UVMaxPower.UVMaxPower_Similar import Shape, in_place, match
from UVMaxPower.UVMaxPower_Similar import _area as _face_area

CHECKS = ("padding", "overlap", "stacks", "self", "tiny", "zero", "flipped", "outside", "hard", "uvset")
ZERO_PX2 = 0.001        # a face below this UV area (square pixels of the map) has no UV area
ALIGNED_PX = 0.1        # a mirror twin this close (pixels) lies on its unflipped twin


class _Found(object):
    """count + word for the row, mode for MEL's selection ('uvs', 'shells', 'faces', 'edges',
    'objects'), comps to select, note for the command line."""

    def __init__(self, count, word, mode, comps, note="", items=None):
        self.count, self.word, self.mode, self.comps, self.note = count, word, mode, comps, note
        self.items = items          # what a Fix needs (zero: {(mesh, face)})


def _ranges(ids):
    ids = sorted(set(ids))
    out, i = [], 0
    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
            j += 1
        out.append("%d" % ids[i] if i == j else "%d:%d" % (ids[i], ids[j]))
        i = j + 1
    return out


def _comps(items, kind):
    """'mesh.kind[a:b]' of {(mesh, index)}."""
    by = {}
    for m, i in items:
        by.setdefault(m, set()).add(i)
    return ["%s.%s[%s]" % (m, kind, r) for m in sorted(by) for r in _ranges(by[m])]


def _shell_faces(shells):
    return _comps([(s.mesh, f) for s in shells for f, _u in s.faces], "f")


class _Scene(object):
    """The meshes / shells in scope, read once per run."""

    def __init__(self):
        self.meshes, keep = scope()
        self.data, shells = _read_all(self.meshes) if self.meshes else ({}, [])
        self.shells = [s for s in shells if keep is None or keep(s)]
        self.whole = keep is None
        self._padding = None

    def padding(self, gap_px, map_size):
        if self._padding is None:
            from UVMaxPower.Layout.Layout_CheckPadding import find_padding
            self._padding = find_padding(self.data, self.shells, gap_px, map_size)
        return self._padding

    def pos(self, s):
        _fn, us, vs = self.data[s.mesh]
        return us, vs


# ---------------------------------------------------------------- the checks
def _padding(sc, o):
    found = sc.padding(o["gap"], o["map"])
    near = found["near"]
    if o["gap"] <= 0:
        return _Found(0, "UV", "uvs", [], "Shell padding + offset is 0 px: no gap to check")
    return _Found(len(near), "UV", "uvs", _comps(near, "map"),
                  "closer than %g px between %s" % (o["gap"], _plural(len(set(c for p in found["pairs"] for c in p)), "block")))


def _overlap(sc, o):
    shells = sc.padding(o["gap"], o["map"])["overlap"]
    return _Found(len(shells), "shell", "shells", _shell_faces(shells), "partly lying on another shell")


def _stacks(sc, o):
    loose = sc.padding(o["gap"], o["map"])["loose"]
    return _Found(len(loose), "stack", "shells", _shell_faces([s for k in loose for s in k]),
                  "not exactly on each other (Stack Similar aligns them)")


class _OneFace(object):
    def __init__(self, face, uvs):
        self.faces = [(face, uvs)]


def _face_tris(s, us, vs):
    """[(face, triangle)] of a shell: the triangles of UVMaxPower_Shells._triangles, face by face."""
    return [(f, t) for f, uvs in s.faces for t in _triangles(_OneFace(f, uvs), us, vs)]


def _self_faces(s, us, vs):
    """Faces of one shell that overlap another face of the same shell (touching does not count)."""
    tris = _face_tris(s, us, vs)
    if len(tris) < 2:
        return set()
    u0, v0, u1, v1 = s.bbox
    size = max(u1 - u0, v1 - v0, 1e-12)
    cell = size / max(1.0, math.sqrt(len(tris)))
    eps = size * 1e-7
    grid = {}
    for k, (_f, t) in enumerate(tris):
        b = t[3]
        for gx in range(int((b[0] - u0) / cell), int((b[2] - u0) / cell) + 1):
            for gy in range(int((b[1] - v0) / cell), int((b[3] - v0) / cell) + 1):
                grid.setdefault((gx, gy), []).append(k)
    bad, seen = set(), set()
    for ks in grid.values():
        for x in range(len(ks)):
            fa, ta = tris[ks[x]]
            for y in range(x + 1, len(ks)):
                fb, tb = tris[ks[y]]
                if fa == fb:
                    continue
                key = (ks[x], ks[y])
                if key in seen:
                    continue
                seen.add(key)
                ba, bb = ta[3], tb[3]
                if ba[0] >= bb[2] - eps or bb[0] >= ba[2] - eps or ba[1] >= bb[3] - eps or bb[1] >= ba[3] - eps:
                    continue
                if _tris_overlap(ta, tb, eps):
                    bad.add(fa)
                    bad.add(fb)
    return bad


def _self(sc, o):
    faces, shells = set(), 0
    for s in sc.shells:
        us, vs = sc.pos(s)
        bad = _self_faces(s, us, vs)
        if bad:
            shells += 1
            faces.update((s.mesh, f) for f in bad)
    return _Found(shells, "shell", "faces", _comps(faces, "f"), "folded onto itself (%s)" % _plural(len(faces), "face"))


def _tiny(sc, o):
    limit = float(o["tiny"]) / float(o["map"])
    shells = [s for s in sc.shells if max(s.bbox[2] - s.bbox[0], s.bbox[3] - s.bbox[1]) < limit]
    return _Found(len(shells), "shell", "shells", _shell_faces(shells), "smaller than %g px" % o["tiny"])


class _Pos(object):
    """pos[uv] -> (u, v) over Maya's two lists, for UVMaxPower_Similar._area."""

    def __init__(self, us, vs):
        self.us, self.vs = us, vs

    def __getitem__(self, i):
        return (self.us[i], self.vs[i])


def _area(uvs, us, vs):
    """Signed UV area of one face (negative: wound the other way, mirrored)."""
    return _face_area(uvs, _Pos(us, vs))


def _zero(sc, o):
    limit = ZERO_PX2 / float(o["map"]) ** 2
    faces, none = set(), 0
    for s in sc.shells:
        us, vs = sc.pos(s)
        for f, uvs in s.faces:
            if abs(_area(uvs, us, vs)) < limit:
                faces.add((s.mesh, f))
    if sc.whole:                          # faces without UVs: meshes checked whole only
        for m in sc.meshes:
            fn = sc.data[m][0]
            counts, _ids = fn.getAssignedUVs(fn.currentUVSetName())
            for f, n in enumerate(counts):
                if not n:
                    faces.add((m, f))
                    none += 1
    note = "with no UV area" + (" (%d without UVs)" % none if none else "")
    return _Found(len(faces), "face", "faces", _comps(faces, "f"), note, faces)


def _flipped(sc, o):
    signed = {}
    for s in sc.shells:
        us, vs = sc.pos(s)
        signed[id(s)] = sum(_area(uvs, us, vs) for _f, uvs in s.faces)
    flipped = [s for s in sc.shells if signed[id(s)] < 0]
    if not flipped:
        return _Found(0, "shell", "shells", [], "mirrored")
    # a mirror half lying exactly on its unflipped twin is a mirror stack (one texture for both)
    twin = set()
    near = ALIGNED_PX / float(o["map"])
    for cl in build_clusters(sc.shells, sc.data, groups=None, auto="overlap"):
        flips = [s for s in cl if signed[id(s)] < 0]
        plain = [s for s in cl if signed[id(s)] >= 0]
        if not flips or not plain:
            continue
        shapes = {}
        for s in cl:
            us, vs = sc.pos(s)
            shapes[id(s)] = Shape([uvs for _f, uvs in s.faces], dict((u, (us[u], vs[u])) for u in s.uvs))
        for f in flips:
            for p in plain:
                m = match(shapes[id(f)], shapes[id(p)])
                if m is not None and in_place(m, shapes[id(f)], shapes[id(p)]) <= near:
                    twin.add(id(f))
                    break
    lone = [s for s in flipped if id(s) not in twin]
    return _Found(len(lone), "shell", "shells", _shell_faces(lone),
                  "mirrored, not on an unflipped twin" + (" (%d mirror stacks fine)" % len(twin) if twin else ""))


def _outside(sc, o):
    e = 1e-6
    out, cross = [], []
    for s in sc.shells:
        u0, v0, u1, v1 = s.bbox
        if (math.floor(u0 + e) != math.floor(u1 - e)) or (math.floor(v0 + e) != math.floor(v1 - e)):
            cross.append(s)
        elif u0 < -e or v0 < -e or u1 > 1 + e or v1 > 1 + e:
            out.append(s)
    return _Found(len(out) + len(cross), "shell", "shells", _shell_faces(out + cross),
                  "%d outside 0-1, %d across a tile edge" % (len(out), len(cross)))


def _hard(sc, o):
    """Hard edges whose two faces share the UVs at both ends (not a UV seam)."""
    keep = None
    if not sc.whole:
        keep = set((s.mesh, f) for s in sc.shells for f, _u in s.faces)
    edges = set()
    for m in sc.meshes:
        fn = sc.data[m][0]
        hard = {}                           # (vertex, vertex) sorted -> edge id, hard edges only
        for e in range(fn.numEdges):
            if not fn.isEdgeSmooth(e):
                a, b = fn.getEdgeVertices(e)
                hard[(min(a, b), max(a, b))] = e
        if not hard:
            continue
        v_counts, v_ids = fn.getVertices()
        uv_counts, uv_ids = fn.getAssignedUVs(fn.currentUVSetName())
        sides = {}                          # edge id -> [(uv at the lower vertex, uv at the other)]
        kv = ku = 0
        for f, n in enumerate(v_counts):
            nu = uv_counts[f]
            if nu == n and (keep is None or (m, f) in keep):
                for k in range(n):
                    a, b = v_ids[kv + k], v_ids[kv + (k + 1) % n]
                    e = hard.get((min(a, b), max(a, b)))
                    if e is not None:
                        ua, ub = uv_ids[ku + k], uv_ids[ku + (k + 1) % n]
                        sides.setdefault(e, []).append((ua, ub) if a < b else (ub, ua))
            kv += n
            ku += nu
        for e, s in sides.items():
            if len(s) == 2 and s[0] == s[1]:
                edges.add((m, e))
    return _Found(len(edges), "edge", "edges", _comps(edges, "e"), "hard but not a UV seam")


def _uvset(sc, o):
    bad = []
    for m in sc.meshes:
        sets = cmds.polyUVSet(m, q=True, allUVSets=True) or []
        cur = (cmds.polyUVSet(m, q=True, currentUVSet=True) or [""])[0]
        if len(sets) > 1 or cur != "map1":
            bad.append(m)
    return _Found(len(bad), "mesh", "objects", bad, "with 2+ UV sets or not on map1")


# ---------------------------------------------------------------- clean up
def clean_sets(sets, do=False):
    """Clean Up rows (Groups, Pins, Straighten Edges list): how many of these object sets hold
    faces / edges of the selected meshes (nothing selected: all of them). do: delete them; a set
    that also holds other meshes only loses the members of the selected ones."""
    sets = [s for s in sets if cmds.objExists(s)]
    if not (cmds.ls(selection=True) or []):
        if do and sets:
            cmds.delete(sets)
        return len(sets)
    mine = set(scope()[0])
    owner = {}

    def mesh_of(member):
        node = member.split(".")[0]
        if node not in owner:
            found = _mesh_transforms([node])
            owner[node] = next(iter(found)) if found else None
        return owner[node]

    n = 0
    for s in sets:
        members = cmds.sets(s, q=True) or []
        ours = [x for x in members if mesh_of(x) in mine]
        if not ours:
            continue
        n += 1
        if do:
            if len(ours) == len(members):
                cmds.delete(s)
            else:
                cmds.sets(ours, remove=s)
    return n




# ---------------------------------------------------------------- fix (the rows that can be fixed)
def _fix_stacks(sc, o):
    """Loose stack: every shell of the stack put exactly on the first one, each UV on its pair (the
    match Stack Similar uses; a mirror copy goes on its twin the same way). Only moves UVs."""
    from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
    new, old, done = {}, {}, 0
    for stack in sc.padding(o["gap"], o["map"])["loose"]:
        shapes = []
        for s in stack:
            us, vs = sc.pos(s)
            shapes.append(Shape([uvs for _f, uvs in s.faces], dict((u, (us[u], vs[u])) for u in s.uvs)))
        base = shapes[0]
        for s, shape in zip(stack[1:], shapes[1:]):
            m = match(shape, base, mirror=True)
            if m is None:
                continue
            done += 1
            us, vs = sc.pos(s)
            for u, t in m.pairs.items():
                p = base.pos[t]
                if abs(p[0] - us[u]) > 1e-9 or abs(p[1] - vs[u]) > 1e-9:
                    new.setdefault(s.mesh, {})[u] = p
                    old[(s.mesh, u)] = (us[u], vs[u])
    if new:
        apply_uvs(new, old, "MAX Check Fix Loose stack")
    return "%s put exactly on its twin" % _plural(done, "shell"), "none", []


def _fix_hard(sc, o):
    """Hard edge: Soften Inner Edges (Unwrap tab) on the shells in scope: every edge inside a UV
    shell soft, the seams stay hard."""
    from UVMaxPower.Unwrap.Unwrap_SoftenInnerEdges import soften_inner
    from UVMaxPower.UVMaxPower_MeshData import _picked_uvs
    meshes, picked = _picked_uvs()
    if not meshes:
        meshes, picked = sc.meshes, {}
    total, done = soften_inner(meshes, picked)
    return "%s inside UV shells softened (%d mesh%s), UV seams stay hard" % (
        _plural(total, "edge"), done, "" if done == 1 else "es"), "none", []


ZERO_TILE = (-0.5, 1.5)     # Zero UV fix: the new pieces go to the middle of tile U -1 V 1
ZERO_FIT = 0.9              # ... no bigger than this part of the tile


def _fix_zero(sc, o):
    """Zero UV: the faces with no UV area (and without UVs) get their own UVs: a planar projection
    of those faces only (a new piece, the shells around stay as they are), unfolded, then moved to
    the middle of tile U -1 V 1 and selected, to be placed by hand."""
    from UVMaxPower.Unwrap.AutoUnwrap_Unfold import _unfold_pinned
    from UVMaxPower.UVMaxPower_MeshData import _dag
    import maya.api.OpenMaya as om
    found = _zero(sc, o)
    if not found.count:
        return "nothing to fix", "none", []
    by_mesh = {}
    for m, f in found.items:
        by_mesh.setdefault(m, []).append(f)
    faces_out = []
    for m, faces in by_mesh.items():
        comps = _comps([(m, f) for f in faces], "f")
        cmds.polyProjection(comps, type="Planar", md="b", ch=True)
        ids = set()
        for c in cmds.ls(cmds.polyListComponentConversion(comps, toUV=True) or [], flatten=True) or []:
            ids.add(int(c.rsplit("[", 1)[1].rstrip("]")))
        if ids:
            _unfold_pinned(m, sorted(ids), [])
            fn = om.MFnMesh(_dag(m))
            us, vs = fn.getUVs(fn.currentUVSetName())
            uu = [us[i] for i in ids]
            vv = [vs[i] for i in ids]
            cu, cv = (min(uu) + max(uu)) / 2.0, (min(vv) + max(vv)) / 2.0
            size = max(max(uu) - min(uu), max(vv) - min(vv), 1e-9)
            k = min(1.0, ZERO_FIT / size)
            uv_comps = _comps([(m, i) for i in ids], "map")
            cmds.polyEditUV(uv_comps, pu=cu, pv=cv, su=k, sv=k)
            cmds.polyEditUV(uv_comps, u=ZERO_TILE[0] - cu, v=ZERO_TILE[1] - cv)
        faces_out.extend(comps)
    return "%s unfolded on their own and moved to tile U -1 V 1 (selected): place them" % _plural(
        found.count, "face"), "shells", faces_out


_RUN = {"padding": _padding, "overlap": _overlap, "stacks": _stacks, "self": _self, "tiny": _tiny,
        "zero": _zero, "flipped": _flipped, "outside": _outside, "hard": _hard, "uvset": _uvset}
_FIX = {"stacks": _fix_stacks, "hard": _fix_hard, "zero": _fix_zero}


# the row labels of the panel (Check/Check_Tab.mel UVMP_CheckRows), for the messages
_NAMES = {"padding": "Padding", "overlap": "Overlap", "stacks": "Loose stack", "self": "Self-overlap", "tiny": "Tiny UV",
          "zero": "Zero UV", "flipped": "Flipped", "outside": "Outside", "hard": "Hard edge", "uvset": "UV set"}


def _options(padding_px, offset_px, map_size, tiny_px):
    return {"gap": float(padding_px) + float(offset_px), "map": float(map_size), "tiny": float(tiny_px)}


def _row(key, r):
    return "%s\t%d\t%s" % (key, r.count, _plural(r.count, r.word))


def check_rows(keys, padding_px=8, offset_px=0, map_size=2048, tiny_px=2):
    """Check All: lines 'key<TAB>count<TAB>text' (count -1: the check failed, see Script Editor)."""
    o = _options(padding_px, offset_px, map_size, tiny_px)
    sc = _Scene()
    if not sc.shells:
        return "\n".join("%s\t0\tno UV shells" % k for k in keys)
    out = []
    for k in keys:
        try:
            out.append(_row(k, _RUN[k](sc, o)))
        except Exception:
            import traceback
            traceback.print_exc()
            out.append("%s\t-1\tfailed" % k)
    return "\n".join(out)


def check_select(key, padding_px=8, offset_px=0, map_size=2048, tiny_px=2):
    """One row's Select: 'key<TAB>count<TAB>text', the message, the mode ('none': keep the
    selection), then the comps (one line each)."""
    o = _options(padding_px, offset_px, map_size, tiny_px)
    sc = _Scene()
    if not sc.shells:
        return "%s\t0\tno UV shells\nNo UV shells to check.\nnone\n" % key
    r = _RUN[key](sc, o)
    name = _NAMES.get(key, key)
    msg = "%s: %s %s." % (name, _plural(r.count, r.word), r.note) if r.count else "%s: none found." % name
    return "%s\t%d\t%s\n%s\n%s\n%s" % (key, r.count, _plural(r.count, r.word), msg, r.mode, " ".join(r.comps))


def check_fix(key, padding_px=8, offset_px=0, map_size=2048, tiny_px=2):
    """One row's Fix (stacks, hard, zero): fixes what the row finds, checks again. The same lines
    as check_select (the row after the fix, message, mode, comps); MEL wraps it in one undo step."""
    o = _options(padding_px, offset_px, map_size, tiny_px)
    sc = _Scene()
    name = _NAMES.get(key, key)
    if not sc.shells:
        return "%s\t0\tno UV shells\nNo UV shells to fix.\nnone\n" % key
    before = _RUN[key](sc, o)
    if not before.count:
        return "%s\n%s: nothing to fix.\nnone\n" % (_row(key, before), name)
    sel = cmds.ls(selection=True, long=True) or []
    what, mode, comps = _FIX[key](sc, o)
    # the check after the fix looks at the same scope as before it
    if sel:
        cmds.select(sel, replace=True)
    else:
        cmds.select(clear=True)
    after = _RUN[key](_Scene(), o)
    left = (" %s still found." % _plural(after.count, after.word)) if after.count else ""
    return "%s\n%s fixed: %s.%s\n%s\n%s" % (_row(key, after), name, what, left, mode, " ".join(comps))