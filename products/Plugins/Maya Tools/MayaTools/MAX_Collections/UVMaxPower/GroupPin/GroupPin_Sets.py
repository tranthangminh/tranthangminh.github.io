# UV Max Power - Group & Pin tab, Groups / Pins. New / Add / Remove of groups and pins (whole shells), the shells of the sets, counts.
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
from UVMaxPower.UVMaxPower_Shells import _Tables, _comps, _faces_of, _group_faces, _plural, _whole, read_mesh


def _set_shells(names, tables):
    """{set name: set of shell keys} (a shell is in a set when one of its faces is)."""
    out = {}
    for name, faces in zip(names, _group_faces(names)):
        out[name] = set(tables.shell(m, f) for m, f in faces)
    return out


def assign_shells(kind_sets, target, root="", word="group", mode="add"):
    """New / Add / Remove of the panel, on the whole UV shells of the selection.
    mode "add": the shells go into `target` (created under `root` when it does not exist) and out
    of every other set of `kind_sets`; "remove": out of every set of `kind_sets`.
    Sets left without faces are deleted. One undo step.
    Returns 'set name<TAB>message' (set name empty when nothing was done)."""
    tables = _Tables()
    shells, faces = _whole(_faces_of(cmds.ls(selection=True) or []), tables)
    if not faces:
        return "\tSelect UVs / shells / faces first."
    kind_sets = [s for s in kind_sets if cmds.objExists(s)]
    owned = _set_shells(kind_sets, tables)
    comps = _comps(faces)
    moved = []          # (set, shell count)
    deleted = []
    cmds.undoInfo(openChunk=True, chunkName="UV Max Power %s" % word)
    try:
        for s in kind_sets:
            if mode == "add" and s == target:
                continue
            common = owned.get(s, set()) & shells
            if not common:
                continue
            cmds.sets(comps, remove=s)
            moved.append((s, len(common)))
        if mode == "add":
            if cmds.objExists(target):
                cmds.sets(comps, add=target)
                created = False
            else:
                target = cmds.sets(comps, name=target)
                if root:
                    cmds.sets(target, add=root)
                created = True
        for s in kind_sets:
            if s != target and cmds.objExists(s) and not cmds.sets(s, query=True):
                cmds.delete(s)
                deleted.append(s)
    finally:
        cmds.undoInfo(closeChunk=True)
    if mode == "add":
        msg = ("Created %s (%s)." % (target, _plural(len(shells), "shell")) if created
               else "Added %s to %s." % (_plural(len(shells), "shell"), target))
        if moved:
            msg += " Moved from " + ", ".join("%s (%d)" % (s, n) for s, n in moved) + "."
    else:
        target = ""
        msg = ("Took %s out of %s." % (_plural(sum(n for _s, n in moved), "shell"), ", ".join(s for s, _n in moved))
               if moved else "The selected shells are in no %s." % word)
    if deleted:
        msg += " " + ", ".join(deleted) + (" had no shells left and was deleted." if len(deleted) == 1
                                           else " had no shells left and were deleted.")
    return "%s\t%s" % (target, msg)


def set_stats(set_names):
    """Per set: 'name<TAB>shells<TAB>UVs<TAB>faces' lines, counted over the WHOLE shells the set
    touches (one UV picked is enough to put its shell in a group)."""
    groups = _group_faces(set_names)
    owners = {}      # mesh -> {face: Shell}
    for faces in groups:
        for mesh, _f in faces:
            if mesh in owners:
                continue
            try:
                _fn, _us, _vs, shells = read_mesh(mesh)
            except RuntimeError:
                owners[mesh] = {}
                continue
            table = {}
            for s in shells:
                for f, _u in s.faces:
                    table[f] = s
            owners[mesh] = table
    lines = []
    for name, faces in zip(set_names, groups):
        seen = {}
        for mesh, f in faces:
            s = owners.get(mesh, {}).get(f)
            if s is not None:
                seen[(mesh, s.id)] = s
        n_uv = sum(len(s.uvs) for s in seen.values())
        n_f = sum(len(s.faces) for s in seen.values())
        lines.append("%s\t%d\t%d\t%d" % (name, len(seen), n_uv, n_f))
    return "\n".join(lines)
