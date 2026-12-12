# UV Max Power - which shells move as one block. ONE rule for every command that moves shells
# (Unstack, Align, Snap to Padding), from the two check boxes at the top of the panel:
#   "Select + move whole Group / Pin"              -> the sets given as groups / pins
#   "Select + move whole Auto Group Overlapping"   -> stacks=True (shells lying on top of each other)
# and Lock pins (Group & Pin tab) -> locked: a block with a pinned shell is not moved.
# The MEL side writes the arguments once, UVMP_BlockArgs (GroupPin/GroupPin_SelectFollow.mel).
# Layout uses the same check boxes through build_clusters (UVMaxPower_Shells.py).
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

import maya.cmds as cmds

from UVMaxPower.UVMaxPower_Shells import (_faces_of, _group_faces, _mesh_transforms, _plural, _read_all,
                                          _selected_meshes, build_clusters)


def scope():
    """(meshes, shell filter) of the selection: components -> the whole shells they touch, objects ->
    all their shells (filter None). Nothing selected: every mesh of the scene."""
    meshes = _selected_meshes()
    if not meshes:
        shapes = cmds.ls(type="mesh", noIntermediate=True, long=True) or []
        return sorted(_mesh_transforms(shapes)), None
    selection = cmds.ls(selection=True, long=True) or []
    comps = [x for x in selection if "." in x]
    if not comps:
        return meshes, None
    picked = _faces_of(comps)
    whole = _mesh_transforms([x for x in selection if "." not in x])
    return meshes, lambda s: s.mesh in whole or any((s.mesh, f) in picked for f, _u in s.faces)


def picked_blocks(groups=(), pins=(), stacks=True, locked=(), ties=None):
    """(data, blocks, held) for the selection; data as _read_all gives it, blocks = lists of Shell
    that move together (a shell picked brings its whole block, shells of a group on other meshes
    too), held = how many blocks stay because a shell of theirs is in a locked pin.
    groups / pins / locked: names of object sets. stacks: overlapping shells are one block.
    ties(data, shells): more lists of (mesh, face) that belong together (Unstack: its stacks)."""
    meshes = _selected_meshes()
    if not meshes:
        return {}, [], 0
    meshes, keep = scope()
    picked = set(meshes)
    sets = [f for f in _group_faces(list(groups or []) + list(pins or [])) if f]
    names = list(meshes)
    while True:
        data, shells = _read_all(names)
        wanted = [s for s in shells if s.mesh in picked and (keep is None or keep(s))]
        more = list(ties(data, shells)) if ties else []
        blocks = build_clusters(shells, data, groups=sets + more, auto=bool(stacks))
        wanted = set(id(s) for s in wanted)
        blocks = [b for b in blocks if any(id(s) in wanted for s in b)]
        # a set that also holds shells of a mesh not read yet: read that mesh too
        mine = set((s.mesh, f) for b in blocks for s in b for f, _u in s.faces)
        new = set()
        for faces in sets:
            others = set(m for m, _f in faces) - set(names)
            if others and any(f in mine for f in faces):
                new |= others
        if not new:
            break
        names += sorted(new)
    hold = set()
    for faces in _group_faces(list(locked or [])):
        hold.update(faces)
    free = [b for b in blocks if not any((s.mesh, f) in hold for s in b for f, _u in s.faces)] if hold else blocks
    return data, free, len(blocks) - len(free)


def block_box(block, data):
    """(umin, vmin, umax, vmax) of a block."""
    return (min(s.bbox[0] for s in block), min(s.bbox[1] for s in block),
            max(s.bbox[2] for s in block), max(s.bbox[3] for s in block))


def move_blocks(moves, data):
    """Write [(block, du, dv)] as one undo step. Returns how many blocks really moved."""
    from UVMaxPower.UVMaxPower_WriteUV import apply_uvs
    new, old, moved = {}, {}, 0
    for block, du, dv in moves:
        if abs(du) < 1e-9 and abs(dv) < 1e-9:
            continue
        moved += 1
        for s in block:
            _fn, us, vs = data[s.mesh]
            table = new.setdefault(s.mesh, {})
            for u in s.uvs:
                table[u] = (us[u] + du, vs[u] + dv)
                old[(s.mesh, u)] = (us[u], vs[u])
    if new:
        apply_uvs(new, old)
    return moved


def held_text(held):
    """', 2 blocks with a locked pin stay' for the messages ('' when none)."""
    return ", %s with a locked pin left alone" % _plural(held, "block") if held else ""
