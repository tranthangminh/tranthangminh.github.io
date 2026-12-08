# MAX Loop Rebuild - apply: describe the selection, choose the places, rebuild_loops() (one undo
# step, several passes when needed) and Shift.
from __future__ import division, print_function

import maya.cmds as cmds
import maya.api.OpenMaya as om

from max_loop_rebuild_base import CHUNK, CORNER_DEG, MODES, _is_nice, _pick_runs, _spread, _sym_spread
from max_loop_rebuild_loops import (
    _Topo, _align_groups, _build_loops, _loop_edges, _loop_pts, _orient, _pkey, _select_quiet,
    _selected_edges, _selected_verts, _undo_on)
from max_loop_rebuild_shape import _arc, _corner_flags, _deg, _final_positions, _shape_points, classify
from max_loop_rebuild_mesh import _fix_pentagons, _increase, _reduce


STRAIGHT = 'an open loop is nearly straight (or an S, or its ends meet): not bent into an arc.'
_last = {}      # last change: selection before, target, offset, settings (for Shift)


def _edge_keys(topo, verts):
    """Edges touching these vertices, as pairs of positions (vertex ids change with every cut,
    the old vertices do not move while cutting)."""
    out = set()
    for v in verts:
        for e in topo.vedges(v):
            a, b = topo.ev(e)
            out.add(frozenset((_pkey(topo.fn.getPoint(a)), _pkey(topo.fn.getPoint(b)))))
    return out


def _soften_new(node, topo, loop_lists, before):
    """Every cut the tool made (all start at a loop vertex) becomes a soft edge. Edges that were
    there before, and the loop's own edges, keep their hard / soft."""
    along = set()
    verts = set()
    for vs, closed in loop_lists:
        verts.update(vs)
        for i in range(len(vs) - (0 if closed else 1)):
            along.add(frozenset((vs[i], vs[(i + 1) % len(vs)])))
    new, seen = [], set()
    for v in verts:
        for e in topo.vedges(v):
            if e in seen:
                continue
            seen.add(e)
            a, b = topo.ev(e)
            if frozenset((a, b)) in along:
                continue
            if frozenset((_pkey(topo.fn.getPoint(a)), _pkey(topo.fn.getPoint(b)))) not in before:
                new.append('%s.e[%d]' % (node, e))
    if new:
        cmds.polySoftEdge(new, a=180)


def _set_pos(node, v, pos):
    """Move a vertex (object space). Positions are worked out from MFnMesh, always in cm; xform reads
    them in the working unit (Preferences > Settings > Linear): convert, or with meters the vertex
    lands 100x too far."""
    k = om.MDistance.internalToUI(1.0)
    cmds.xform('%s.vtx[%d]' % (node, v), objectSpace=True, translation=[c * k for c in pos])


def describe(sel=None, deg=CORNER_DEG):
    """(text for the window, one line per loop size ending in its shape, e.g. '1 loop x 20 edges
    (Circle)'; the edge count the count buttons start from: the one most loops have, the larger on
    a tie, None without loops; the set of shape kinds found; the set of closed True / False found)."""
    sel = _selected_edges() if sel is None else sel
    if not sel:
        return 'Select edge loops', None, set(), set()
    parts, counts, kinds, ends = [], {}, set(), set()
    labels = dict(MODES)
    for node, ids in sel.items():
        topo = _Topo(node)
        loops, err = _build_loops(topo, ids)
        if err:
            return 'Loop Rebuild: ' + err, None, set(), set()
        by = {}
        for l in loops:
            counts[l.edges] = counts.get(l.edges, 0) + 1
            kind = classify(_loop_pts(topo, l), l.closed, deg)
            kinds.add(kind)
            ends.add(bool(l.closed))
            k, ks = by.get((l.edges, l.closed), (0, set()))
            by[(l.edges, l.closed)] = (k + 1, ks | set([kind]))
        for (n, closed), (k, ks) in sorted(by.items()):
            shape = ' / '.join(labels[key] for key, _ in MODES if key in ks)
            parts.append('%d loop%s x %d edges%s (%s)' % (k, 's' if k > 1 else '', n, '' if closed else ', open', shape))
    base = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0] if counts else None
    return '\n'.join(parts), base, kinds, ends


def _loops_of(node, ids, picked):
    """Ordered loops of the mesh, each starting at its fixed vertex. (topo, loops, error)."""
    topo = _Topo(node)
    loops, err = _build_loops(topo, ids)
    if err:
        return topo, [], err
    for l in loops:
        _orient(topo, l, picked)
    _align_groups(topo, loops, picked)
    return topo, loops, ''


def _picker(topo, kind_of, offset, deg):
    """(pick_remove, pick_insert) for _reduce / _increase."""
    def fixed(first):
        """Vertices that split the loop into runs (corners, the 2 ends of an open loop, the fixed
        vertex), or None: a closed loop with no corner is spread round from its fixed vertex."""
        kind = kind_of(first)
        if kind == 'circle' and first.closed:
            return None
        # an open arc: only its ends (no turn is over 180)
        flags = _corner_flags(_loop_pts(topo, first), first.closed, 180.0 if kind == 'circle' else _deg(deg, kind))
        out = [i for i, f in enumerate(flags) if f]
        if first.closed:
            return out + [0] if out else None
        return out

    def pick_remove(first, count):
        n = first.edges
        runs = fixed(first)
        if runs is not None:
            return _pick_runs(n, first.closed, count, runs, False)
        return sorted(set((i + offset) % n for i in _sym_spread(n, count, False)))

    def pick_insert(first, count, tri):
        n = first.edges
        runs = fixed(first)
        if runs is not None:
            return _pick_runs(n, first.closed, count, runs, True)
        # mirror-symmetric, unless another place touches more triangles (a Reduce transition:
        # the new vertices go back where Reduce took them)
        sym = _sym_spread(n, count, True)
        cands = [(sum(tri[i] for i in sym), 1, 0, sym)]
        for o in range(n):
            p = _spread(n, count, o, True)
            cands.append((sum(tri[i] for i in p), 0, -o, p))
        best = max(cands, key=lambda c: c[:3])[3]
        return sorted(set((i + offset) % n for i in best))
    return pick_remove, pick_insert


def _opt(value, kind):
    """A setting given for all loops (bool) or per shape ({'circle': .., 'corners': .., 'freeform': ..})."""
    return bool(value.get(kind, False)) if isinstance(value, dict) else bool(value)


def _spacing(value, kind):
    """Even / Smart Spacing of a shape: False, True, or ('smart', focus). Same forms as _opt."""
    v = value.get(kind, False) if isinstance(value, dict) else value
    return v if isinstance(v, tuple) else bool(v)


def rebuild_loops(target, offset=0, quiet=False, keep_shape=True, even=False, mode=None, corner_deg=CORNER_DEG,
                  delta=None):
    """Change every selected loop to target edges (same count: only the shape step). Returns True
    when something changed.
    delta (Relative -1, +2...): instead of one target, each loop goes from its own count by delta
    (15 / 8 / 9 with -1 -> 14 / 7 / 8); target is then ignored. A closed loop keeps 3 edges, an
    open one 1. Each loop's final count is kept by the positions of its vertices: the old vertices
    do not move while cutting, so the loop is found again in the next pass.
    delta 0: nothing is cut, every loop keeps its count, only its vertices are spread again (Even /
    Smart Spacing of its shape).
    Every new cut is a soft edge (the loop's own edges and the old edges keep theirs).
    keep_shape: new vertices go on the loop's curve, not in the middle of the straight edge.
    even: True = evenly spaced vertices, ('smart', focus 0-0.9) = more of them where the loop turns
    hard (see the header).
    keep_shape / even / corner_deg: one value for every loop, or a dict per shape (the window's
    own settings).
    mode: 'circle' / 'corners' / 'freeform', None = what the loops look like. 'circle' makes a closed
    loop round and bends an open one into an arc between its ends.
    A selected vertex on a loop is its fixed vertex."""
    mode_arg = mode
    sel = _selected_edges()
    if not sel:
        cmds.warning('Loop Rebuild: select edge loops.')
        return False
    picked = _selected_verts()
    before = cmds.ls(sl=True, long=True)
    if delta is None:
        target = int(target)
        if target < 2:
            cmds.warning('Loop Rebuild: the edge count must be 2 or more.')
            return False
    else:
        delta = int(delta)
    goal_at = {}        # delta: (node, vertex position) -> that loop's final count
    clamped = set()     # delta: loop sizes that stopped at the minimum

    def final_of(node, topo, l, first):
        if delta is None:
            return target
        for v in l.verts:
            f = goal_at.get((node, _pkey(topo.fn.getPoint(v))))
            if f is not None:
                return f
        if not first:
            return l.edges
        want = l.edges + delta
        f = max(want, 3 if l.closed else 1)
        if f != want:
            clamped.add(l.edges)
        for v in l.verts:
            goal_at[(node, _pkey(topo.fn.getPoint(v)))] = f
        return f
    forced = mode is not None
    if mode is None:        # one kind for the whole Apply when all the loops look the same
        kinds = set()
        for node, ids in sel.items():
            topo = _Topo(node)
            for l in _build_loops(topo, ids)[0]:
                kinds.add(classify(_loop_pts(topo, l), l.closed, corner_deg))
        mode = kinds.pop() if len(kinds) == 1 else None
    changed, short, straight = False, False, False
    cmds.undoInfo(openChunk=True, chunkName=CHUNK)
    try:
        for _pass in range(6):      # more than half / double: 2 passes (or more)
            new_sel, moved = [], False
            for node, ids in _selected_edges().items():
                pk = picked.get(node, set())
                topo, loops, err = _loops_of(node, ids, pk)
                if err:
                    cmds.warning('Loop Rebuild: ' + err)
                    continue
                for l in loops:
                    final = final_of(node, topo, l, _pass == 0)
                    if final < l.edges:
                        # removed vertices never touch: closed keeps >= half, open keeps both ends too
                        low = (l.edges + 1) // 2 if l.closed else l.edges - l.edges // 2
                        l.goal = max(final, low, 3 if l.closed else 1)
                    else:
                        l.goal = min(final, 2 * l.edges)
                kind_of = (lambda l, t=topo: mode or classify(_loop_pts(t, l), l.closed, corner_deg))
                pick_remove, pick_insert = _picker(topo, kind_of, offset, corner_deg)
                red = [l for l in loops if l.goal < l.edges]
                inc = [l for l in loops if l.goal > l.edges]
                if red:
                    # polyDelEdge -cv can also drop a transition vertex left with 2 edges, so the
                    # kept vertices are found again by position, not by counting removed ids
                    snap = dict((v, _pkey(topo.fn.getPoint(v))) for l in loops for v in l.verts)
                    snap.update((v, _pkey(topo.fn.getPoint(v))) for v in pk if v < topo.nv)
                    edges_before = _edge_keys(topo, set(v for l in loops for v in l.verts))
                    removed = _reduce(node, topo, red, pick_remove)
                    gone = set(removed)
                    topo = _Topo(node)
                    where = {}
                    for i, p in enumerate(topo.fn.getPoints()):
                        where.setdefault(_pkey(p), i)

                    def remap(v):
                        return None if v in gone else where.get(snap.get(v))
                    kept = [([remap(v) for v in l.verts if remap(v) is not None], l.closed) for l in loops]
                    _fix_pentagons(node, kept)
                    topo = _Topo(node)
                    _soften_new(node, topo, kept, edges_before)
                    topo = _Topo(node)      # 2018: polySoftEdge leaves the old MFnMesh invalid
                    for keep, closed in kept:
                        new_sel += _loop_edges(topo, node, keep, closed)
                    picked[node] = set(remap(v) for v in pk if remap(v) is not None)
                    moved = moved or bool(removed)
                elif inc:
                    # Keep Shape: where the new vertices go, from the loop as it is now
                    # (Even Spacing places the new vertices along the curve too: they must be on it)
                    places = []
                    for l in inc:
                        k = kind_of(l)
                        use = _opt(keep_shape, k) or _opt(even, k)
                        places.append(_shape_points(topo, l, k, _deg(corner_deg, k)) if use else {})
                    edges_before = _edge_keys(topo, set(v for l in loops for v in l.verts))
                    mids = _increase(node, topo, inc, pick_insert)
                    topo = _Topo(node)
                    lists = []
                    for l in loops:
                        vs = []
                        for a, c in l.pairs():
                            vs.append(a)
                            if frozenset((a, c)) in mids:
                                vs.append(mids[frozenset((a, c))])
                        if not l.closed:
                            vs.append(l.verts[-1])
                        lists.append((vs, l.closed))
                    _soften_new(node, topo, lists, edges_before)     # before moving: by position
                    for pl in places:
                        for key, pos in pl.items():
                            if key in mids:
                                _set_pos(node, mids[key], pos)
                    topo = _Topo(node)
                    for vs, closed in lists:
                        new_sel += _loop_edges(topo, node, vs, closed)
                    moved = moved or bool(mids)
                else:
                    for l in loops:
                        new_sel += _loop_edges(topo, node, l.verts, l.closed)
            if new_sel:     # inside the chunk: one Undo takes back the mesh and the selection
                cmds.select(new_sel, r=True)
            if not moved:
                break
            changed = True
        # last step: circle / even spacing, on the loops as they are now
        for node, ids in _selected_edges().items():
            topo, loops, err = _loops_of(node, ids, picked.get(node, set()))
            for l in loops:
                if l.edges != final_of(node, topo, l, False):
                    short = True
                kind = mode or classify(_loop_pts(topo, l), l.closed, corner_deg)
                places = _final_positions(topo, l, kind, _spacing(even, kind), _deg(corner_deg, kind), forced)
                if forced and kind == 'circle' and not l.closed and not places and not _arc(_loop_pts(topo, l)):
                    straight = True
                for v, pos in places.items():
                    _set_pos(node, v, pos)
                    changed = True
        fixed = ['%s.vtx[%d]' % (node, v) for node, vs in picked.items() for v in sorted(vs)]
        if fixed:
            cmds.select(fixed, add=True)
    finally:
        cmds.undoInfo(closeChunk=True)
    if changed:
        _last.clear()
        _last.update(selection=before, target=target, offset=offset, keep_shape=keep_shape,
                     even=even, mode=mode_arg, corner_deg=corner_deg, delta=delta)
        if not quiet:
            if straight:
                cmds.warning('Loop Rebuild: ' + STRAIGHT)
            elif clamped:
                cmds.warning('Loop Rebuild: loops of %s edges stop at the minimum (closed 3, open 1).'
                             % ', '.join(str(n) for n in sorted(clamped)))
            elif short and delta is not None:
                cmds.warning('Loop Rebuild: some loops could not change by %+d (too few vertices between corners).' % delta)
            elif short:
                cmds.warning('Loop Rebuild: some loops could not get %d edges (too few vertices between corners).' % target)
            elif delta is None and not _is_nice(target):
                cmds.warning('Loop Rebuild: %d is not 2^x, 3*2^x or 9*2^x, the mesh is not regular.' % target)
    elif straight and not quiet:
        cmds.warning('Loop Rebuild: ' + STRAIGHT)
    elif not quiet:
        cmds.warning('Loop Rebuild: nothing to change (same count or 0: only the vertices are spread, turn on '
                     'Even / Smart Spacing in Shape settings).')
    return changed


apply_count = rebuild_loops     # the old name (tests, other scripts)


def shift_last():
    """Right after a change by this tool: take it back and do the same count again with the
    removed / inserted places one vertex further along the loop (still one undo step).
    Returns True when changed."""
    if not (_last and _undo_on() and cmds.undoInfo(q=True, undoName=True) == CHUNK):
        cmds.warning('Loop Rebuild: Shift works right after a count button (or Edges + Enter).')
        return False
    last = dict(_last)
    cmds.undo()
    _select_quiet(last['selection'])
    return rebuild_loops(last['target'], last['offset'] + 1, keep_shape=last['keep_shape'], even=last['even'],
                         mode=last['mode'], corner_deg=last['corner_deg'], delta=last.get('delta'))
