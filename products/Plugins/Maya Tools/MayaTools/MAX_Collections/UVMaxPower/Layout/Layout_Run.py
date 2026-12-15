# UV Max Power - Layout: what is selected is packed without breaking groups / stacks, by the
# MAX packers (Layout_MaxSearch) or Maya's u3dLayout (Smart / Maya: the clusters are copied into
# one temporary mesh, shells of a cluster tied by thin bridges, the measured moves applied back).
# Python 2 and 3.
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

from UVMaxPower.UVMaxPower_Shells import Progress, _area3d_uv, _bridges, _convex_hull, _dag, _faces_of, _group_faces, _mesh_transforms, _min_area_angle, _plural, _poly_area, _read_all, _selected_meshes, _triangles, _unique_shells, build_clusters, fit_similarity, shells_overlap
from UVMaxPower.UVMaxPower_Shells import texel_density, texel_text
from UVMaxPower.UVMaxPower_WriteUV import _write
from UVMaxPower.Layout.LayoutResult_Choices import _CHOICES, _choice_thumbnails, _finish_choice, _packer
from UVMaxPower.Layout.SelectionInfo_Measure import coverage, coverage_rows


def _prepare(clusters, meshes_data, scale, orient):
    """Positions, texel pre-scale, orientation angle and UV area (unique shells) per cluster."""
    pos = {}
    for shells in clusters:
        for s in shells:
            fn, us, vs = meshes_data[s.mesh]
            for uv in s.uvs:
                pos[(s.mesh, uv)] = (us[uv], vs[uv])
    if scale:
        dens = []
        for shells in clusters:
            a3 = auv = 0.0
            for s in shells:
                fn, us, vs = meshes_data[s.mesh]
                x, y = _area3d_uv(fn, s.faces, us, vs)
                a3 += x
                auv += y
            dens.append(math.sqrt(a3 / auv) if auv > 1e-12 and a3 > 0 else 1.0)
        ref = sorted(dens)[len(dens) // 2] or 1.0
        pre = [d / ref for d in dens]
    else:
        pre = [1.0] * len(clusters)
    angles = []
    areas = []
    for shells in clusters:
        uniq = _unique_shells(shells, pos)
        keys = [(s.mesh, uv) for s in uniq for uv in s.uvs]
        angles.append(_min_area_angle(keys, pos) if orient else 0.0)
        areas.append(sum(_poly_area(s, pos) for s in uniq))
    return pos, pre, angles, areas


def _build_proxy(clusters, pos, pre, angles, hull_clusters):
    """Points / faces of the proxy mesh. Exact copy + bridges, or the convex hull for the clusters
    in hull_clusters (used when the exact copy made u3dLayout overlap pieces). Each cluster is
    pre-scaled (texel density) and pre-rotated (smallest bounding rectangle) about its centre."""
    index, points, counts, connects = {}, [], [], []
    cluster_keys, fallbacks = [], []

    def key_of(shell, uv):
        return (shell.mesh, uv)

    for c, all_shells in enumerate(clusters):
        shells = _unique_shells(all_shells, pos)
        all_keys = [(s.mesh, uv) for s in shells for uv in s.uvs]
        cx = sum(pos[k][0] for k in all_keys) / len(all_keys)
        cy = sum(pos[k][1] for k in all_keys) / len(all_keys)
        kc, ks = math.cos(angles[c]) * pre[c], math.sin(angles[c]) * pre[c]
        quads = None
        if c not in hull_clusters:
            quads = _bridges(shells, key_of, pos)
            if quads is None:
                fallbacks.append(c)
        if quads is None:
            keys = _convex_hull(all_keys, pos)
            if len(keys) < 3:
                keys = []
        else:
            keys = all_keys
        for key in keys:
            index[key] = len(points)
            u, v = pos[key]
            u -= cx
            v -= cy
            points.append(om.MPoint(cx + u * kc - v * ks, cy + u * ks + v * kc, 0.0))
        if quads is None:
            if keys:
                counts.append(len(keys))
                connects.extend(index[key] for key in keys)
        else:
            for s in shells:
                for _face, uvs in s.faces:
                    counts.append(len(uvs))
                    connects.extend(index[(s.mesh, uv)] for uv in uvs)
            for q in quads:
                counts.append(4)
                connects.extend(index[key] for key in q)
        cluster_keys.append(keys)
    return index, points, counts, connects, cluster_keys, fallbacks


def _run_u3d(points, counts, connects, flags):
    """Pack the proxy with u3dLayout and return its new UVs. The proxy stays out of the undo queue."""
    undo_was_on = cmds.undoInfo(query=True, state=True)
    if undo_was_on:
        cmds.undoInfo(stateWithoutFlush=False)
    proxy_transform = None
    try:
        fn_proxy = om.MFnMesh()
        proxy_obj = fn_proxy.create(points, counts, connects)
        fn_proxy.setUVs(om.MFloatArray([p.x for p in points]), om.MFloatArray([p.y for p in points]))
        fn_proxy.assignUVs(om.MIntArray(counts), om.MIntArray(connects))
        proxy_transform = om.MFnDagNode(proxy_obj).fullPathName()
        cmds.u3dLayout(proxy_transform, **flags)
        us_new, vs_new = om.MFnMesh(_dag(proxy_transform)).getUVs()
        return list(us_new), list(vs_new)
    finally:
        if proxy_transform and cmds.objExists(proxy_transform):
            cmds.delete(proxy_transform)
        if undo_was_on:
            cmds.undoInfo(stateWithoutFlush=True)


def _overlapping_clusters(clusters, newpos, eps=1e-6):
    """Indices of clusters that overlap another cluster at their new positions."""
    tris, boxes = [], []
    for shells in clusters:
        tl = []
        for s in shells:
            us = dict((uv, newpos[(s.mesh, uv)][0]) for uv in s.uvs)
            vs = dict((uv, newpos[(s.mesh, uv)][1]) for uv in s.uvs)
            tl.extend(_triangles(s, us, vs))
        tris.append(tl)
        if tl:
            boxes.append((min(t[3][0] for t in tl), min(t[3][1] for t in tl),
                          max(t[3][2] for t in tl), max(t[3][3] for t in tl)))
        else:
            boxes.append((0.0, 0.0, 0.0, 0.0))
    bad = set()
    order = sorted(range(len(clusters)), key=lambda i: boxes[i][0])
    for x, i in enumerate(order):
        for j in order[x + 1:]:
            if boxes[j][0] >= boxes[i][2] - eps:
                break
            if shells_overlap(tris[i], boxes[i], tris[j], boxes[j], eps):
                bad.add(i)
                bad.add(j)
    return bad


def _fit_moves(clusters, pos, cluster_keys, index, us_new, vs_new, turn=True):
    """New position of every UV from the measured move of each cluster; also the scales.
    turn=False (Rotate off): the measured angle is dropped, blocks keep their direction."""
    newpos = {}
    scales = []
    for c, keys in enumerate(cluster_keys):
        if not keys:
            scales.append(1.0)
            for s in clusters[c]:
                for uv in s.uvs:
                    newpos[(s.mesh, uv)] = pos[(s.mesh, uv)]
            continue
        src = [pos[key] for key in keys]
        dst = [(us_new[index[key]], vs_new[index[key]]) for key in keys]
        s_, ang, (cx, cy), (dx, dy) = fit_similarity(src, dst)
        if not turn:
            s_, ang = s_ * math.cos(ang), 0.0     # best scale without turning
        scales.append(s_)
        cos_a, sin_a = math.cos(ang) * s_, math.sin(ang) * s_
        for s in clusters[c]:
            for uv in s.uvs:
                u, v = pos[(s.mesh, uv)]
                u -= cx
                v -= cy
                newpos[(s.mesh, uv)] = (cos_a * u - sin_a * v + dx, sin_a * u + cos_a * v + dy)
    return newpos, scales


def _u3d_flags(quality, mutations, padding_px, margin_px, map_size, rotate, rotate_step):
    flags = {
        "resolution": int(quality),
        "shellSpacing": float(padding_px) / float(map_size),
        "tileMargin": float(margin_px) / float(map_size),
        "preScaleMode": 0,
        # no -ls: Maya's default is uniform scaling to fill the box (-ls 1 = none)
        "preRotateMode": 0,
        "packBox": (0, 1, 0, 1),
    }
    if rotate and rotate_step > 0:
        flags.update(rotateStep=float(rotate_step), rotateMin=0.0, rotateMax=360.0)
    else:
        flags.update(rotateStep=0.0, rotateMin=0.0, rotateMax=0.0)
    if mutations and mutations > 1:
        flags["mutations"] = int(mutations)
    return flags


def auto_grid(map_size, padding_px, target=512):
    """Cells across the tile for the MAX packer, picked from the map size and the padding:
    - a cell is never smaller than 1 px (grid <= map size),
    - the padding is an even number of cells (each piece grows by half the padding in whole
      cells, so the smallest gap the grid keeps is exactly the padding),
    - as close to `target` cells as possible (512 packs best per second; tested on 300+ shells),
      never above 1024 (each pass gets much slower and the final slide fixes the gaps anyway).
    No such grid (padding 1 px, 3 px on 2048...): `target` cells, the final slide pulls the gaps back.
    Map 4096 / 16 px, 2048 / 8, 1024 / 4 and 512 / 2 all give 512."""
    map_size = int(map_size)
    if padding_px <= 0:
        return min(target, map_size)
    best = None
    k = 1
    while True:
        g = int(round(2.0 * k * map_size / float(padding_px)))   # padding = 2k cells
        if g > min(map_size, 1024):
            break
        if g >= 64:
            score = abs(math.log(g / float(target)))
            if best is None or score < best[0]:
                best = (score, g)
        k += 1
    return best[1] if best else min(target, map_size)


def grid_params(grid, map_size, padding_px, margin_px):
    """(grow, margin) in cells. grow = cells each mask is grown by (half the padding, rounded up);
    the masks already carry 'grow' cells of padding on every side, so the border needs less.
    MAX packer and Fit into Free Space."""
    # 1% slack: auto_grid rounds the grid to whole cells, so 6 px / 2.9985 px cells is 2 cells
    cell_px = float(map_size) / grid
    grow = max(1, int(math.ceil(padding_px / cell_px / 2.0 * 0.99)))
    margin = max(0, int(math.ceil(margin_px / cell_px * 0.99)) - grow)
    return grow, margin


# Tries of the Smart packer, best first in quality per second. (quality, mutations)
SMART_TRIES = [(256, 1), (512, 1), (256, 4), (512, 4), (1024, 1), (512, 8), (1024, 4), (1024, 8)]


def layout(clusters, meshes_data, rotate=True, rotate_step=90.0, scale=True,
           padding_px=8, margin_px=4, map_size=2048, quality=None, packer="smart",
           budget=30.0, orient=True, pins=None, progress=True, together=0.0):
    """Pack clusters (lists of Shell) without breaking them, then write the UVs (one undo step).

    packer: "maya"   one u3dLayout pass with the given quality (Maya's own packer, group aware)
            "smart"  each piece pre-rotated to its smallest bounding rectangle, then several
                     u3dLayout passes (SMART_TRIES) inside `budget` seconds; the pass with the
                     highest coverage and no overlap wins
            "raster" MAX packer on a pixel grid (Layout_MaxRaster, needs numpy)
            "tiers"  MAX packer, size classes kept in order (large, medium, small, tiny)
    pins: clusters (indices) that must not move ("raster" / "tiers" only).
    together: Keep parts together 0-1 (MAX packers).
    Returns a report dict (coverage = UV area / tile area of the result). The MAX packers also
    keep up to 5 results to choose from (choices_info / apply_choice).
    """
    import time
    start = time.time()
    timed = packer in ("raster", "tiers", "smart")
    bar = Progress("UV Max Power - Layout", progress, budget if timed else None)
    try:
        if packer in ("raster", "tiers"):
            raster = _packer()
            pos, pre, angles, areas = _prepare(clusters, meshes_data, scale, rotate)
            grid = int(quality) if quality else auto_grid(map_size, padding_px)
            pins = list(pins or [])
            _CHOICES.clear()
            newpos, report = raster.pack(clusters, pos, pre, angles, rotate=rotate,
                                         padding_px=padding_px, margin_px=margin_px, map_size=map_size,
                                         budget=budget * 0.85, pins=pins, bar=bar, grid=grid,
                                         tiers=packer == "tiers", together=together)
            if newpos:
                pin_set = set(pins)
                movable = [c for c in range(len(clusters)) if c not in pin_set]
                _CHOICES.update(clusters=clusters, pos=pos, pins=pins, movable=movable,
                                pad_uv=float(padding_px) / map_size, mar_uv=float(margin_px) / map_size,
                                map_size=map_size, current=0,
                                meshes=dict((m, om.MFnMesh(_dag(m)).numUVs()) for m in meshes_data),
                                items=[{"coverage": c["coverage"], "raw": c["newpos"], "final": None}
                                       for c in report.pop("choices", [])])
                # real outlines: pull the gaps down to the padding (grid rounding made them wider)
                final = _finish_choice(0, raster, max(start + budget, time.time() + 1.5), bar)
                newpos = final["final"]
                report.update(gap_min=final["gap_min"], gap_med=final["gap_med"], coverage=final["coverage"],
                              tighten_rounds=final["rounds"], choices=len(_CHOICES["items"]))
                grow, _m = raster.grid_params(report["grid"], map_size, padding_px, margin_px)
                report["grid_gap"] = 2.0 * grow * float(map_size) / report["grid"]
                _choice_thumbnails()
            report["seconds"] = time.time() - start
            if newpos:
                bad = _overlapping_clusters(clusters, newpos)
                report["overlaps"] = len(bad)
                _write(newpos, pos)
                if _CHOICES.get("items"):
                    _CHOICES["written"] = dict(newpos)    # apply_choice: the UVs must still be these
            return report

        if not cmds.pluginInfo("Unfold3D", query=True, loaded=True):
            cmds.loadPlugin("Unfold3D", quiet=True)
        smart = packer == "smart"
        pos, pre, angles, areas = _prepare(clusters, meshes_data, scale, orient and smart and rotate)
        tries = SMART_TRIES if smart else [(min(int(quality or 512), 1024), 1)]
        best = None
        hull_clusters = set()
        times = []
        for n, (q, mut) in enumerate(tries):
            if bar.cancelled():
                break
            if n and smart:
                # cost grows with quality^2 and with mutations; skip passes that would not end in time
                guess = times[0] * ((q / 256.0) ** 2) * (1.0 + 0.6 * (mut - 1)) * 1.2
                if time.time() - start + guess > budget:
                    continue
            bar.update(float(time.time() - start) / max(budget, 0.001) if smart else 0.2,
                       "Pass %d / %d  (quality %d, mutations %d)" % (n + 1, len(tries), q, mut))
            t0 = time.time()
            flags = _u3d_flags(q, mut, padding_px, margin_px, map_size, rotate, rotate_step)
            for attempt in range(3):
                index, points, counts, connects, cluster_keys, fallbacks = _build_proxy(
                    clusters, pos, pre, angles, hull_clusters)
                us_new, vs_new = _run_u3d(points, counts, connects, flags)
                newpos, scales = _fit_moves(clusters, pos, cluster_keys, index, us_new, vs_new, turn=rotate)
                bad = _overlapping_clusters(clusters, newpos)
                if not bad or bad <= hull_clusters:
                    break
                hull_clusters |= bad
            times.append(time.time() - t0)
            coverage = sum(a * s * s for a, s in zip(areas, scales))
            score = (len(bad), -coverage)
            if best is None or score < best[0]:
                best = (score, newpos, {"coverage": coverage, "overlaps": len(bad),
                                        "hulls": sorted(hull_clusters), "pass": n + 1,
                                        "quality": q, "mutations": mut})
        if best is None:
            return {"coverage": 0.0, "overlaps": 0, "hulls": [], "passes": 0, "cancelled": True}
        report = best[2]
        report["passes"] = len(times)
        report["cancelled"] = bar.cancelled()
        bar.update(1.0, "Writing UVs...")
        _write(best[1], pos)
        report["seconds"] = time.time() - start
        return report
    finally:
        bar.close()


def run_layout(group_sets, auto=True, rotate=True, rotate_step=90.0, scale=True,
               padding_px=8, margin_px=4, map_size=2048, quality=None, packer="smart",
               budget=30.0, pin_sets=None, together=0.0):
    """Layout what is selected, keeping groups and (optionally) overlapping stacks together:
    whole objects -> all their shells; UVs / faces / shells -> only those shells (with their whole
    group / stack). Shells that are not selected stay where they are; pins of the meshes are
    always kept (and avoided) by the MAX packers.
    Returns the report for the UI: one 'Label<TAB>value' row per line."""
    note = ""
    if packer in ("raster", "tiers"):
        try:
            import numpy  # noqa: F401  (the MAX packer needs it: Maya 2022+)
        except ImportError:
            packer = "smart"
            note = "No numpy: Smart packer used"
    meshes = _selected_meshes()
    if not meshes:
        cmds.warning("UV Max Power: select the mesh(es) to lay out.")
        return "Error\tSelect the mesh(es) to lay out."
    data, shells = _read_all(meshes)
    if not shells:
        return "Error\tNo UVs on the selected mesh(es)."
    group_faces = _group_faces(group_sets)
    clusters = build_clusters(shells, data, groups=group_faces, auto=auto)
    pinned = set()
    for faces in _group_faces(pin_sets or []):
        pinned.update(faces)
    # components selected: only the blocks they touch (objects selected whole: all their blocks)
    selection = cmds.ls(selection=True, long=True) or []
    comps = [x for x in selection if "." in x]
    if comps:
        picked = _faces_of(comps)
        whole = _mesh_transforms([x for x in selection if "." not in x])
        clusters = [cl for cl in clusters
                    if any(s.mesh in whole or any((s.mesh, f) in picked or (s.mesh, f) in pinned for f, _u in s.faces)
                           for s in cl)]
        shells = [s for cl in clusters for s in cl]
    # groups that end up in one block (a shell in two groups, or groups lying on top of each other)
    face_group = {}
    for g, faces in enumerate(group_faces):
        for f in faces:
            face_group.setdefault(f, g)
    joined = []
    for cl in clusters:
        gs = sorted(set(face_group[(s.mesh, f)] for s in cl for f, _u in s.faces if (s.mesh, f) in face_group))
        if len(gs) > 1:
            joined.append(" + ".join(group_sets[g] for g in gs))
    pins = []
    for c, cl in enumerate(clusters):
        if any((s.mesh, f) in pinned for s in cl for f, _u in s.faces):
            pins.append(c)
    max_packer = packer in ("raster", "tiers")
    report = layout(clusters, data, rotate=rotate, rotate_step=rotate_step, scale=scale,
                    padding_px=padding_px, margin_px=margin_px, map_size=map_size, quality=quality,
                    packer=packer, budget=budget, pins=pins, together=together)
    if not max_packer:
        _CHOICES.clear()      # the kept results belong to the last MAX layout
    blocks = sum(1 for c in clusters if len(c) > 1)
    if report.get("error"):
        rows = [("Error", report["error"])]
    else:
        # values short: each row is one line in the panel (UVMP_ShowRows)
        rows = [("Shells", "%d  (%d pieces, %d together)" % (len(shells), len(clusters), blocks))]
        # measured on the UVs just written, the same way as the UV Info tab
        measured = coverage(clusters, padding_px, margin_px, map_size)
        cover = coverage_rows(clusters, padding_px, margin_px, map_size, measured=measured)
        if cover:
            rows.extend(cover)
            if max_packer and _CHOICES.get("items"):
                _CHOICES["items"][0]["coverage"] = measured[0]
                _CHOICES["items"][0]["padded"] = measured[1]       # thumbnail label = the + Padding row
        else:
            rows.append(("Coverage", "%.1f%%" % (report.get("coverage", 0.0) * 100.0)))
        if report.get("gap_min") is not None:
            rows.append(("Gap", "min %.1f, typical %.1f px" % (report["gap_min"], report["gap_med"])))
        rows.append(("Texel", texel_text(texel_density(clusters, map_size))))
        rows.append(("Time", "%.1f s" % report.get("seconds", 0.0)))
        if report.get("choices", 0) > 1:
            rows.append(("Results", "%d kept, pick below" % report["choices"]))
        if report.get("tiers"):
            rows.append(("Tiers", report["tiers"]))
        if report.get("pins"):
            rows.append(("Pinned", _plural(report["pins"], "piece")))
        if report.get("hulls"):
            rows.append(("Outline", "%d packed as outline" % len(report["hulls"])))
        if report.get("overlaps"):
            rows.append(("Warning", "%d pieces still overlap" % report["overlaps"]))
        for j in joined:
            rows.append(("Warning", "%s: one block (share shells)" % j))
        if (max_packer and report.get("gap_med") is not None
                and report["gap_med"] > padding_px + max(0.5, 0.1 * padding_px)):
            # the final slide could not pull the gaps back (time ran out): the grid's gap is left
            rows.append(("Note", "gaps ~%g px: give it more Time" % report.get("grid_gap", 0)))
        if report.get("cancelled"):
            rows.append(("Note", "stopped (Esc): best so far kept"))
        if pins and not max_packer:
            rows.append(("Note", "pins: only MAX packers keep them"))
    if note:
        rows.append(("Note", note))
    return "\n".join("%s\t%s" % r for r in rows)
