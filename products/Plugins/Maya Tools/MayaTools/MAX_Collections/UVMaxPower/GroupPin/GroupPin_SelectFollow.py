# UV Max Power - Group & Pin tab, Groups / Pins. The list counts and the selection follower (whole group / pin / stack, Lock pins).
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
from UVMaxPower.UVMaxPower_Shells import _Tables, _comps, _dag, _faces_of, _mesh_transforms, _read_all, _whole, build_clusters
from UVMaxPower.GroupPin.GroupPin_Sets import _set_shells


# what the panel knows of the sets, for on_selection: rebuilt by refresh()
_SEL = {"set_faces": {}, "face_sets": {}, "kind": {}, "last": set()}


def refresh(group_sets, pin_sets):
    """Counts for the lists and the face index for on_selection.
    Lines 'kind<TAB>name<TAB>shells<TAB>shared<TAB>other sets sharing shells (comma)'."""
    tables = _Tables()
    lines = []
    set_faces, face_sets, kinds = {}, {}, {}
    for kind, names in (("group", group_sets or []), ("pin", pin_sets or [])):
        names = [n for n in names if cmds.objExists(n)]
        owned = _set_shells(names, tables)
        for name in names:
            mine = owned[name]
            others = [o for o in names if o != name and owned[o] & mine]
            shared = set()
            for o in others:
                shared |= owned[o] & mine
            lines.append("%s\t%s\t%d\t%d\t%s" % (kind, name, len(mine), len(shared), ",".join(others)))
            faces = set()
            for key in mine:
                faces.update(tables.faces(key))
            set_faces[name] = faces
            kinds[name] = kind
            for f in faces:
                face_sets.setdefault(f, []).append(name)
    _SEL["set_faces"], _SEL["face_sets"], _SEL["kind"] = set_faces, face_sets, kinds
    return "\n".join(lines)


# stacks of overlapping shells (what Auto group joins) for the selection follower, kept until the
# UVs of the meshes change
_STACKS = {"key": None, "face_stack": {}, "stack_faces": {}}


def _stack_index(meshes):
    """Rebuild _STACKS for these meshes when their UVs changed (stacks may span meshes)."""
    sig = []
    for m in sorted(meshes):
        try:
            fn = om.MFnMesh(_dag(m))
            us, vs = fn.getUVs(fn.currentUVSetName())
        except RuntimeError:
            continue
        sig.append((m, len(us), round(sum(us), 6), round(sum(vs), 6)))
    key = tuple(sig)
    if key == _STACKS["key"]:
        return
    face_stack, stack_faces = {}, {}
    if sig:
        data, shells = _read_all([s[0] for s in sig])
        for i, cl in enumerate(build_clusters(shells, data, groups=None, auto=True)):
            if len(cl) < 2:
                continue
            faces = set((s.mesh, f) for s in cl for f, _u in s.faces)
            stack_faces[i] = faces
            for f in faces:
                face_stack[f] = i
    _STACKS.update(key=key, face_stack=face_stack, stack_faces=stack_faces)


def on_selection(expand=True, stacks=False, lock_pins=False):
    """Called by the panel when the selection changes.
    expand: a shell of a group / pin is picked -> the whole set is picked too; a shell of a fully
            picked set is unpicked -> the whole set is unpicked. Groups chain with stacks (the
            blocks Layout keeps together); pins only for the shells picked by hand.
    stacks: the same for stacks of overlapping shells (Auto group).
    lock_pins: shells of pins cannot be picked here (only what was picked before, e.g. from the
            panel's list, stays picked).
    All off: only remembers the selection (after the panel's own picks) and names the sets.
    Returns 'G:group,names' / 'P:pin,names' (sets touched, for the lists) and 'S:components'
    (to select instead; empty = keep the selection, NONE = clear it)."""
    face_sets = _SEL["face_sets"]
    items = [x for x in (cmds.ls(selection=True) or []) if "." in x]     # components only
    picked = set()
    if items and (face_sets or stacks):
        _shells, picked = _whole(_faces_of(items), _Tables())
    prev = _SEL["last"]
    if stacks and picked:
        _stack_index(set(m for m, _f in picked) | _mesh_transforms(cmds.ls(hilite=True, long=True) or []))

    def owners(f, with_pins=True):
        out = [n for n in face_sets.get(f, ()) if with_pins or _SEL["kind"].get(n) != "pin"] if expand else []
        if stacks:
            sid = _STACKS["face_stack"].get(f)
            if sid is not None:
                out.append(("stack", sid))
        return out

    def faces_of(owner):
        return _STACKS["stack_faces"][owner[1]] if isinstance(owner, tuple) else _SEL["set_faces"][owner]

    pinned = set()
    if lock_pins:
        for name, kind in _SEL["kind"].items():
            if kind == "pin":
                pinned |= _SEL["set_faces"][name]
    cur = picked - ((picked - prev) & pinned) if pinned else picked
    final = cur
    if expand or stacks:
        added = cur - prev
        removed = prev - cur
        # groups and stacks chain like the blocks Layout keeps together (a group shell lying on
        # another shell pulls that stack in); pins only act on the shells picked by hand
        if removed and not added:
            final = set(cur)
            frontier, first, seen = removed, True, set()
            while frontier:
                gone = set()
                for o in set(o for f in frontier for o in owners(f, first)):
                    if o not in seen:
                        seen.add(o)
                        gone |= faces_of(o) & final
                final -= gone
                frontier, first = gone, False
        elif added:
            final = set(cur)
            frontier, first, seen = added, True, set()
            while frontier:
                new = set()
                for o in set(o for f in frontier for o in owners(f, first)):
                    if o not in seen:
                        seen.add(o)
                        new |= faces_of(o) - final
                final |= new
                frontier, first = new, False
        if pinned:
            final -= (final - prev) & pinned          # pins pulled in by a group stay out
    _SEL["last"] = final
    touched = set(n for f in final for n in face_sets.get(f, ()))
    groups = sorted(n for n in touched if _SEL["kind"].get(n) == "group")
    pins = sorted(n for n in touched if _SEL["kind"].get(n) == "pin")
    select = "" if final == picked else (" ".join(_comps(final)) or "NONE")
    return "G:%s\nP:%s\nS:%s" % (",".join(groups), ",".join(pins), select)
