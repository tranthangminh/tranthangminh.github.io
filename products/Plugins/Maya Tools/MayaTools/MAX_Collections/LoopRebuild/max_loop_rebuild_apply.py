# MAX Loop Rebuild - apply: describe the selection, choose the places, rebuild_loops() (one undo
# step, several passes when needed) and Shift.
from __future__ import division, print_function

import maya.cmds as cmds
import maya.api.OpenMaya as om

from max_loop_rebuild_base import CHUNK, CORNER_DEG, MODES, _is_nice, _pick_runs, _spread, _sym_spread
from max_loop_rebuild_loops import (
    _Topo, _align_groups, _build_loops, _loop_edges, _loop_pts, _orient, _pkey, _select_quiet,
    _selected_edges, _selected_verts, _undo_on)
from max_loop_rebuild_shape import _corner_flags, _deg, _final_positions, _shape_points, classify
from max_loop_rebuild_mesh import _fix_pentagons, _increase, _reduce


_last = {}      # last change: selection before, target, offset, settings (for Shift)


def _set_pos(node, v, pos):
    """Move a vertex (object space). Positions are worked out from MFnMesh, always in cm; xform reads
    them in the working unit (Preferences > Settings > Linear): convert, or with meters the vertex
    lands 100x too far."""
    k = om.MDistance.internalToUI(1.0)
    cmds.xform('%s.vtx[%d]' % (node, v), objectSpace=True, translation=[c * k for c in pos])


def describe(sel=None, deg=CORNER_DEG):
    """(text for the window, one line per loop size ending in its shape, e.g. '1 loop x 20 edges
    (Circle)'; the edge count the count buttons start from: the one most loops have, the larger on
    a tie, None without loops; the set of shape kinds found)."""
    sel = _selected_edges() if sel is None else sel
    if not sel:
        return 'Select edge loops', None, set()
    parts, counts, kinds = [], {}, set()
    labels = dict(MODES)
    for node, ids in sel.items():
        topo = _Topo(node)
        loops, err = _build_loops(topo, ids)
        if err:
            return 'Loop Rebuild: ' + err, None, set()
        by = {}
        for l in loops:
            counts[l.edges] = counts.get(l.edges, 0) + 1
            kind = classify(_loop_pts(topo, l), l.closed, deg)
            kinds.add(kind)
            k, ks = by.get((l.edges, l.closed), (0, set()))
            by[(l.edges, l.closed)] = (k + 1, ks | set([kind]))
        for (n, closed), (k, ks) in sorted(by.items()):
            shape = ' / '.join(labels[key] for key, _ in MODES if key in ks)
            parts.append('%d loop%s x %d edges%s (%s)' % (k, 's' if k > 1 else '', n, '' if closed else ', open', shape))
    base = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0] if counts else None
    return '\n'.join(parts), base, kinds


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


def rebuild_loops(target, offset=0, quiet=False, keep_shape=True, even=False, mode=None, corner_deg=CORNER_DEG):
    """Change every selected loop to target edges (same count: only the shape step). Returns True
    when something changed.
    keep_shape: new vertices go on the loop's curve, not in the middle of the straight edge.
    even: Circle / Corners loops get evenly spaced vertices (see the header).
    keep_shape / even / corner_deg: one value for every loop, or a dict per shape (the window's
    own settings).
    mode: 'circle' / 'corners' / 'freeform', None = what the loops look like.
    A selected vertex on a loop is its fixed vertex."""
    mode_arg = mode
    sel = _selected_edges()
    if not sel:
        cmds.warning('Loop Rebuild: select edge loops.')
        return False
    picked = _selected_verts()
    before = cmds.ls(sl=True, long=True)
    target = int(target)
    if target < 2:
        cmds.warning('Loop Rebuild: the edge count must be 2 or more.')
        return False
    forced = mode is not None
    if mode is None:        # one kind for the whole Apply when all the loops look the same
        kinds = set()
        for node, ids in sel.items():
            topo = _Topo(node)
            for l in _build_loops(topo, ids)[0]:
                kinds.add(classify(_loop_pts(topo, l), l.closed, corner_deg))
        mode = kinds.pop() if len(kinds) == 1 else None
    changed, short = False, False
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
                    if target < l.edges:
                        # removed vertices never touch: closed keeps >= half, open keeps both ends too
                        low = (l.edges + 1) // 2 if l.closed else l.edges - l.edges // 2
                        l.goal = max(target, low, 3 if l.closed else 1)
                    else:
                        l.goal = min(target, 2 * l.edges)
                kind_of = (lambda l, t=topo: mode or classify(_loop_pts(t, l), l.closed, corner_deg))
                pick_remove, pick_insert = _picker(topo, kind_of, offset, corner_deg)
                red = [l for l in loops if l.goal < l.edges]
                inc = [l for l in loops if l.goal > l.edges]
                if red:
                    # polyDelEdge -cv can also drop a transition vertex left with 2 edges, so the
                    # kept vertices are found again by position, not by counting removed ids
                    snap = dict((v, _pkey(topo.fn.getPoint(v))) for l in loops for v in l.verts)
                    snap.update((v, _pkey(topo.fn.getPoint(v))) for v in pk if v < topo.nv)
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
                    mids = _increase(node, topo, inc, pick_insert)
                    for pl in places:
                        for key, pos in pl.items():
                            if key in mids:
                                _set_pos(node, mids[key], pos)
                    topo = _Topo(node)
                    for l in loops:
                        vs = []
                        for a, c in l.pairs():
                            vs.append(a)
                            if frozenset((a, c)) in mids:
                                vs.append(mids[frozenset((a, c))])
                        if not l.closed:
                            vs.append(l.verts[-1])
                        new_sel += _loop_edges(topo, node, vs, l.closed)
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
                if l.edges != target:
                    short = True
                kind = mode or classify(_loop_pts(topo, l), l.closed, corner_deg)
                for v, pos in _final_positions(topo, l, kind, _opt(even, kind), _deg(corner_deg, kind), forced).items():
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
                     even=even, mode=mode_arg, corner_deg=corner_deg)
        if not quiet:
            if short:
                cmds.warning('Loop Rebuild: some loops could not get %d edges (too few vertices between corners).' % target)
            elif not _is_nice(target):
                cmds.warning('Loop Rebuild: %d is not 2^x, 3*2^x or 9*2^x, the mesh is not regular.' % target)
    elif not quiet:
        cmds.warning('Loop Rebuild: nothing to change (same count: turn on Even Spacing, or pick Circle).')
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
                       mode=last['mode'], corner_deg=last['corner_deg'])
