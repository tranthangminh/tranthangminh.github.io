# UV Max Power - Unwrap tab, Auto Unwrap. Steps 3-4: Unfold3D (Legacy Unfold when it fails), and the unfold with pinned UVs
# used by Unfold Inside, Straighten grid / border and Straighten Locked.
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

import maya.cmds as cmds
import maya.api.OpenMaya as om
from UVMaxPower.UVMaxPower_MeshData import _dag, _faces, _uv_list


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


# ---------------------------------------------------------------- unfold inside (Unwrap frame)
# The UVs inside the shells are unfolded, the border of each shell stays exactly where it is: the
# border UVs are pinned (Maya's pins, Unfold3D and Legacy Unfold both keep them), Unfold3D runs,
# then the pins are set back as they were (UVs pinned before stay pinned).
def _unfold_pinned(mesh, target, border):
    """Unfold the shells of uv ids `target`, the uv ids `border` pinned meanwhile (the pins they
    had before come back). True = Unfold3D, False = Legacy Unfold (Unfold3D failed)."""
    was = (cmds.polyPinUV(_uv_list(mesh, border), q=True, value=True) or []) if border else []
    free = [u for u, p in zip(border, was) if p < 0.5]
    if free:
        cmds.polyPinUV(_uv_list(mesh, free), value=1)
    targets = _uv_list(mesh, target)
    try:
        if not cmds.pluginInfo("Unfold3D", query=True, loaded=True):
            cmds.loadPlugin("Unfold3D", quiet=True)
        cmds.u3dUnfold(targets, iterations=1, pack=0, borderintersection=1, triangleflip=1,
                       mapsize=1024, roomspace=0)
        done = True
    except (RuntimeError, AttributeError):
        cmds.unfold(targets, iterations=5000, stoppingThreshold=0.001, globalBlend=0.0,
                    globalMethodBlend=0.5, pinUvBorder=True, pinSelected=False, optimizeAxis=0,
                    useScale=False)
        done = False
    if free:
        cmds.polyPinUV(_uv_list(mesh, free), value=0)
    return done
