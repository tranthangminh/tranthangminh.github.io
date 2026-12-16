# MAX Normal Check - find: the checks, on plain data (no Maya). Python 2 and 3, no numpy (Maya
# 2018 / 2019 have none): whole-image steps use bytearray.translate / find and big-int AND, which run
# in C; Python loops only touch the few pixels / lines that are suspect.
#
# Input: meshes from max_normal_check_mesh.read_mesh, the map from max_normal_check_image.load
# (w, h, RGBA bytes, rows bottom up: pixel x, y is u = (x + 0.5) / w, v = (y + 0.5) / h).
# A pixel's normal: n = rgb / 127.5 - 1; its tilt = the angle between n and the surface normal
# (0, 0, 1). Green up or down (OpenGL / DirectX) changes nothing below: only the tilt and the size of
# colour steps are used.
#
# The checks (each finds places; a place = a group of pixels or lines on one mesh):
#   tri    Triangle imprint: the colour steps sharply ACROSS a line of the low poly (a soft edge
#          inside a UV shell, or a quad diagonal / triangle edge) along most of its length, each
#          side is smooth, and the two sides STAY different 6 px away (the faces are shaded flat,
#          each its own colour). Not taken: a bevel baked over an edge (a smooth ramp, no step), a
#          groove / ridge of the high poly lying on the edge (the colour comes back past it).
#          Sampled at 15-85% of the line (the ends touch other lines): 1.5 px each side for the
#          step, 6 px for how it stays.
#   hard   Hard edge inside a UV shell (from the mesh alone): the bake always prints a seam there.
#   tilt   Extreme tilt: pixels inside a shell tilted more than EXTREME_DEG (70), as an AREA (at
#          least 5 px across), or any pixels turned past 90 deg (facing backwards: never right). A
#          normal that far over is what looks black in the viewport: rays that missed the high
#          poly, or hit it from a too small / missing cage. Thin lines at 70-90 deg are the steep
#          walls of holes and panels in the high poly: right, not taken.
#   spot   Odd spot: a small round blob (not a dash) tilted more than SPOT_DEG (35) all one way,
#          with a flat ring around it (no detail there). Rivets and holes tilt every way round their
#          middle, broken bevel lines are dashes, and detail areas (knurling) have no flat ring.
# Not found from the map alone: a missed ray the baker filled with the flat colour (128, 128, 255).
from __future__ import division, print_function

import sys as _sys

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: open the tool.
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/NormalCheck"
    if _dir not in _sys.path:
        _sys.path.insert(0, _dir)
    import max_normal_check as _tool
    _tool.open_normal_check()

import array
import binascii
import math

EXTREME_DEG = 70.0      # tilt over this inside a shell = error
SPOT_DEG = 35.0         # tilt of an odd spot
STEP = 6                # triangle imprint: colour step (0-255, the largest of R G B) across a line
MIN_PX = 3              # a tilt / spot place has at least this many pixels
BACKWARD_DEG = 90.0     # tilted past this = facing backwards: an error even as a thin line
SPOT_FLAT = 0.8         # share of the ring around a spot that is flat (tilt under FLAT_DEG)
FLAT_DEG = 12.0
SPOT_ONE_WAY = 0.6      # |sum of the tilts| / sum of |tilts|: 1 = all one way, 0 = round (rivet)
SPOT_FILL = 0.35        # pixels / box of a spot (a thin line is a bevel, not a spot)
SPOT_ASPECT = 2.5       # longest / shortest side of a spot's box at most (longer = a dash of a line)
SPOT_RING = 4           # px round a spot that must be flat
STAY = 0.6              # triangle imprint: the step 6 px away is at least this share of the step
LINE_MIN_PX = 6         # shorter lines are not sampled
LINE_SAMPLES = 24       # at most per line
LINE_HITS = 0.6         # share of the samples that must show the step
MAX_PIXELS = 400000     # stop collecting suspect pixels after this many (the note says so)

KINDS = (('tri', 'Triangle imprint'), ('hard', 'Hard edge inside UV shell'),
         ('tilt', 'Extreme tilt'), ('spot', 'Odd spot'))
# colours of each kind in the error map (RGBA); shells are a faint grey under them
MARK = {'tri': (255, 230, 0, 255), 'hard': (0, 220, 255, 255), 'tilt': (255, 40, 40, 255),
        'spot': (255, 140, 0, 255), 'shell': (90, 90, 90, 90)}


class Cancelled(Exception):
    pass


def _go(tick, text, frac):
    if tick is not None and tick(text, frac) is False:
        raise Cancelled()


# --- shells on the map ---------------------------------------------------------------------------

def raster(w, h, meshes, tick=None):
    """(ids, owners, mask): ids[p] = index in owners [(mesh index, face)] of the triangle whose
    inside holds the middle of pixel p, -1 outside every shell; mask[p] = 1 inside."""
    ids = array.array('i', [-1]) * (w * h)
    mask = bytearray(w * h)
    ones = bytearray(b"\x01") * w
    owners = []
    total = sum(len(m['tris']) for m in meshes) or 1
    done = 0
    for mi, m in enumerate(meshes):
        for f, a, b, c in m['tris']:
            done += 1
            if done % 20000 == 0:
                _go(tick, "Shells on the map", done / total)
            owners.append((mi, f))
            val = len(owners) - 1
            pts = sorted(((a[0] * w, a[1] * h), (b[0] * w, b[1] * h), (c[0] * w, c[1] * h)), key=lambda p: p[1])
            (x0, y0), (x1, y1), (x2, y2) = pts
            if y2 - y0 < 1e-9:
                continue
            ys = max(0, int(math.ceil(y0 - 0.5)))
            ye = min(h - 1, int(math.floor(y2 - 0.5)))
            for row in range(ys, ye + 1):
                yc = row + 0.5
                xa = x0 + (x2 - x0) * (yc - y0) / (y2 - y0)
                if yc < y1:
                    xb = x0 + (x1 - x0) * (yc - y0) / (y1 - y0) if y1 > y0 else x1
                else:
                    xb = x1 + (x2 - x1) * (yc - y1) / (y2 - y1) if y2 > y1 else x1
                if xa > xb:
                    xa, xb = xb, xa
                xs = max(0, int(math.ceil(xa - 0.5)))
                xe = min(w - 1, int(math.floor(xb - 0.5)))
                if xe >= xs:
                    n = xe - xs + 1
                    start = row * w + xs
                    ids[start:start + n] = array.array('i', [val]) * n
                    mask[start:start + n] = ones[:n]
    return ids, owners, mask


def _and(a, b):
    """Byte-wise AND of two equally long 0/1 bytearrays (in C, through one big integer)."""
    n = len(a)
    x = int(binascii.hexlify(bytes(a)), 16) & int(binascii.hexlify(bytes(b)), 16)
    text = ('%x' % x).rjust(2 * n, '0')
    return bytearray(binascii.unhexlify(text))


def tilt(px, p):
    """Tilt of pixel p in degrees (0 = the flat colour 128, 128, 255)."""
    i = 4 * p
    x = px[i] / 127.5 - 1.0
    y = px[i + 1] / 127.5 - 1.0
    z = px[i + 2] / 127.5 - 1.0
    return math.degrees(math.atan2(math.sqrt(x * x + y * y), z))


def tilted(px, mask, deg, tick=None):
    """Pixels inside the shells tilted more than deg, and whether the list was cut at MAX_PIXELS.
    The blue byte picks the suspects first (in C, 12 deg of slack for maps that are not exactly
    normalised), each suspect is then measured."""
    cut = int((math.cos(math.radians(max(0.0, deg - 12.0))) + 1.0) * 127.5) + 1
    table = bytearray(256)
    for i in range(min(256, cut)):
        table[i] = 1
    sus = _and(px[2::4].translate(table), mask)
    out = []
    one = b"\x01"
    i = sus.find(one)
    n = 0
    while i >= 0:
        n += 1
        if n % 50000 == 0:
            _go(tick, "Tilted pixels", 0.5)
        if tilt(px, i) >= deg:
            out.append(i)
            if len(out) >= MAX_PIXELS:
                return out, True
        i = sus.find(one, i + 1)
    return out, False


def clusters(pixels, w):
    """Groups of touching pixels (8 neighbours)."""
    left = set(pixels)
    out = []
    while left:
        seed = left.pop()
        comp = [seed]
        stack = [seed]
        while stack:
            p = stack.pop()
            x = p % w
            for q in (p - w, p + w) + ((p - 1, p - w - 1, p + w - 1) if x > 0 else ()) + \
                    ((p + 1, p - w + 1, p + w + 1) if x < w - 1 else ()):
                if q in left:
                    left.remove(q)
                    comp.append(q)
                    stack.append(q)
        out.append(comp)
    return out


def _is_area(comp, w):
    """At least 5 px across somewhere: some pixel has the 2 pixels on each side (left, right, up,
    down) in the group too. A steep wall is a line 1-4 px wide and has none."""
    s = set(comp)
    for p in comp:
        if (p - 1 in s and p - 2 in s and p + 1 in s and p + 2 in s and
                p - w in s and p - 2 * w in s and p + w in s and p + 2 * w in s):
            return True
    return False


def _is_spot(px, mask, w, h, comp, flat_deg):
    """A small compact blob, tilted all one way, with a flat ring round it."""
    xs = [p % w for p in comp]
    ys = [p // w for p in comp]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    biggest = max(12, int(max(w, h) / 128))     # 16 px on 2K, 32 px on 4K
    if bw > biggest or bh > biggest or len(comp) < SPOT_FILL * bw * bh or len(comp) < 4:
        return False
    if max(bw, bh) > SPOT_ASPECT * min(bw, bh):
        return False
    sx = sy = s = 0.0
    for p in comp:
        x = px[4 * p] / 127.5 - 1.0
        y = px[4 * p + 1] / 127.5 - 1.0
        sx += x
        sy += y
        s += math.sqrt(x * x + y * y)
    if not s or math.sqrt(sx * sx + sy * sy) / s < SPOT_ONE_WAY:
        return False
    inside = set(comp)
    ring = flat = 0
    for y in range(max(0, y0 - SPOT_RING), min(h, y1 + SPOT_RING + 1)):
        for x in range(max(0, x0 - SPOT_RING), min(w, x1 + SPOT_RING + 1)):
            p = y * w + x
            if p in inside or not mask[p]:
                continue
            ring += 1
            if tilt(px, p) < flat_deg:
                flat += 1
    return ring >= 8 and flat >= SPOT_FLAT * ring


# --- lines (triangle imprint) --------------------------------------------------------------------

def _pixel(ids, w, h, x, y):
    if x < 0 or y < 0:
        return -1
    xi, yi = int(x), int(y)
    if xi >= w or yi >= h:
        return -1
    p = yi * w + xi
    return p if ids[p] >= 0 else -1


def _diff(px, p, q):
    i, j = 4 * p, 4 * q
    return max(abs(px[i] - px[j]), abs(px[i + 1] - px[j + 1]), abs(px[i + 2] - px[j + 2]))


def line_step(px, ids, w, h, pa, pb, step):
    """The middle colour step across a line (0-255) when it steps sharply along most of its length
    with smooth sides, else 0."""
    x0, y0 = pa[0] * w, pa[1] * h
    dx, dy = pb[0] * w - x0, pb[1] * h - y0
    length = math.sqrt(dx * dx + dy * dy)
    if length < LINE_MIN_PX:
        return 0
    nx, ny = -dy / length, dx / length
    n = min(LINE_SAMPLES, int(length / 2))
    valid = hits = 0
    steps = []
    for k in range(n):
        t = 0.15 + 0.7 * (k + 0.5) / n
        cx, cy = x0 + dx * t, y0 + dy * t
        q = [_pixel(ids, w, h, cx + nx * o, cy + ny * o) for o in (-6.0, -3.5, -1.5, 1.5, 3.5, 6.0)]
        if -1 in q:
            continue
        valid += 1
        s = _diff(px, q[2], q[3])
        side = max(_diff(px, q[1], q[2]), _diff(px, q[3], q[4]))
        far = _diff(px, q[0], q[5])
        steps.append(s)
        if s >= step and s > 2 * side and far >= STAY * s:
            hits += 1
    if valid < 4 or hits < LINE_HITS * valid:
        return 0
    steps.sort()
    return steps[len(steps) // 2]


def _join(pairs):
    """Groups of items joined by shared vertices: pairs = [(item, vertex a, vertex b)]."""
    parent = {}

    def root(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    for _, a, b in pairs:
        ra, rb = root(a), root(b)
        if ra != rb:
            parent[ra] = rb
    groups = {}
    for item, a, b in pairs:
        groups.setdefault(root(a), []).append(item)
    return list(groups.values())


# --- the whole check -----------------------------------------------------------------------------

def check(meshes, w, h, px, extreme_deg=EXTREME_DEG, spot_deg=SPOT_DEG, step=STEP, mark=False, tick=None,
          kinds=('tri', 'hard', 'tilt', 'spot')):
    """Places found (only the kinds asked for), best first in each kind:
    {'places': [{'kind', 'mesh' (index), 'size' (pixels or lines), 'strength', 'uv' (u, v),
                 'verts' (the vertices right there, every kind), 'faces' + 'pixels' (tilt / spot),
                 'edges' (hard), 'lines' [(pa, pb)] (tri / hard)}],
     'notes': [text], 'mark': RGBA bytes of the error map (mark=True) or None}"""
    places, notes = [], []
    ids, owners, mask = raster(w, h, meshes, tick)
    if mask.find(b"\x01") < 0:
        return {'places': [], 'notes': ['No UV shell of the selection is in tile 0-1 of the map.'], 'mark': None}

    # triangle imprint, mesh by mesh
    total = sum(len(m['lines']) for m in meshes) or 1
    done = 0
    for mi, m in enumerate(meshes):
        found = []
        for kind, a, b, pa, pb in (m['lines'] if 'tri' in kinds else ()):
            done += 1
            if done % 5000 == 0:
                _go(tick, "Triangle imprint", done / total)
            s = line_step(px, ids, w, h, pa, pb, step)
            if s:
                found.append(((a, b, pa, pb, s), a, b))
        for group in _join(found):
            verts = set()
            for a, b, _, _, _ in group:
                verts.update((a, b))
            pa, pb = group[0][2], group[0][3]
            places.append({'kind': 'tri', 'mesh': mi, 'size': len(group), 'verts': verts,
                           'strength': max(g[4] for g in group), 'lines': [(g[2], g[3]) for g in group],
                           'uv': ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)})
        # hard edges inside a shell
        for group in _join([((e, a, b, pa, pb), a, b) for e, a, b, pa, pb in (m['hard'] if 'hard' in kinds else ())]):
            pa, pb = group[0][3], group[0][4]
            verts = set()
            for g in group:
                verts.update(g[1:3])
            places.append({'kind': 'hard', 'mesh': mi, 'size': len(group), 'edges': set(g[0] for g in group),
                           'verts': verts, 'strength': len(group), 'lines': [(g[3], g[4]) for g in group],
                           'uv': ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)})

    # extreme tilt, then odd spots (blobs that hold no extreme pixel)
    _go(tick, "Tilted pixels", 0.0)
    bad, cut = tilted(px, mask, extreme_deg, tick) if ('tilt' in kinds or 'spot' in kinds) else ([], False)
    if cut:
        notes.append("Extreme tilt: more than %d pixels, only the first ones are listed (raise the angle?)." % MAX_PIXELS)
    bad_set = set(bad)
    tilt_places = {}
    for comp in (clusters(bad, w) if 'tilt' in kinds else ()):
        if len(comp) < MIN_PX:
            continue
        back = [p for p in comp if tilt(px, p) >= BACKWARD_DEG]
        if len(back) >= MIN_PX or _is_area(comp, w):
            _add_pixels(tilt_places, 'tilt', comp, ids, owners, w, h, px)
    _go(tick, "Odd spots", 0.0)
    soft, cut = tilted(px, mask, spot_deg, tick) if 'spot' in kinds else ([], False)
    spot_places = {}
    if cut:
        notes.append("Odd spots: too many tilted pixels to look through (raise the spot angle?).")
    else:
        for comp in clusters(soft, w):
            if len(comp) < MIN_PX or any(p in bad_set for p in comp):
                continue
            if _is_spot(px, mask, w, h, comp, min(spot_deg / 2.0, FLAT_DEG)):
                _add_pixels(spot_places, 'spot', comp, ids, owners, w, h, px)
    for found in (tilt_places, spot_places):
        found.pop('_face', None)
        found.pop('_n', None)
        for place in found.values():
            place['verts'] = near_vertices(place, meshes[place['mesh']].get('face_uv', {}), w, h)
    places += list(tilt_places.values()) + list(spot_places.values())

    order = dict((k, i) for i, (k, _) in enumerate(KINDS))
    places.sort(key=lambda p: (order[p['kind']], -p['strength'], -p['size']))
    return {'places': places, 'notes': notes, 'mark': _mark(w, h, mask, places) if mark else None}


def _add_pixels(found, kind, comp, ids, owners, w, h, px):
    """Pixel blobs on the same faces of one mesh are one place."""
    index = found.setdefault('_face', {})       # (mesh, face) -> place number
    faces = {}
    for p in comp:
        mi, f = owners[ids[p]]
        faces.setdefault(mi, set()).add(f)
    cx = sum(p % w for p in comp) / len(comp)
    cy = sum(p // w for p in comp) / len(comp)
    worst = max(tilt(px, p) for p in comp)
    for mi, fs in faces.items():
        keys = set(index[(mi, f)] for f in fs if (mi, f) in index)
        if not keys:
            key = found.get('_n', 0)        # place numbers are never reused (joined ones are popped)
            found['_n'] = key + 1
            found[key] = {'kind': kind, 'mesh': mi, 'size': 0, 'faces': set(), 'pixels': [],
                          'strength': worst, 'uv': ((cx + 0.5) / w, (cy + 0.5) / h)}
        else:
            key = min(keys)
            for other in keys - set([key]):      # this blob joins places: one place
                old = found.pop(other)
                found[key]['faces'] |= old['faces']
                found[key]['size'] += old['size']
                found[key]['pixels'] += old['pixels']
                found[key]['strength'] = max(found[key]['strength'], old['strength'])
                for f in old['faces']:
                    index[(mi, f)] = key
        place = found[key]
        place['faces'] |= fs
        place['size'] += len(comp)
        place['pixels'] += comp
        place['strength'] = max(place['strength'], worst)
        for f in fs:
            index[(mi, f)] = key


def near_vertices(place, face_uv, w, h):
    """The vertices right at a pixel place (not every vertex of the faces under it): those whose UV is
    within NEAR px of one of its pixels (8 px on a 2K map); none that close: the one nearest to its
    middle."""
    near = max(4, int(max(w, h) / 256))
    pixels = set(place['pixels'])
    cands = {}
    for f in place['faces']:
        for v, uv in face_uv.get(f, ()):
            cands[v] = uv
    out = set()
    best, best_d = None, None
    cx, cy = place['uv'][0] * w, place['uv'][1] * h
    for v, (u, vv) in cands.items():
        x, y = int(u * w), int(vv * h)
        d = (x - cx) ** 2 + (y - cy) ** 2
        if best_d is None or d < best_d:
            best, best_d = v, d
        hit = False
        for dy in range(-near, near + 1):
            if hit:
                break
            row = (y + dy) * w
            for dx in range(-near, near + 1):
                if 0 <= x + dx < w and row + x + dx in pixels:
                    hit = True
                    break
        if hit:
            out.add(v)
    if not out and best is not None:
        out.add(best)
    return out


def draw_marks(img, w, h, places, map_w, map_h):
    """Draw the places onto img (RGBA, w x h, rows bottom up: a smaller copy of the map) in their
    colours: lines 1 px, pixel places as dots grown so small ones show."""
    sx, sy = w / float(map_w), h / float(map_h)

    def put(x, y, col):
        if 0 <= x < w and 0 <= y < h:
            img[4 * (y * w + x):4 * (y * w + x) + 4] = col

    for place in places:
        col = bytearray(MARK[place['kind']])
        for pa, pb in place.get('lines', ()):
            x0, y0, x1, y1 = pa[0] * w, pa[1] * h, pb[0] * w, pb[1] * h
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                t = k / float(n)
                put(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), col)
        done = set()
        for p in place.get('pixels', ()):
            x, y = int((p % map_w) * sx), int((p // map_w) * sy)
            if (x, y) in done:
                continue
            done.add((x, y))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    put(x + dx, y + dy, col)


def _mark(w, h, mask, places):
    """The error map: shells faint grey, each place in its kind's colour (lines 1 px, blobs filled
    and grown by 2 px so small ones show)."""
    img = bytearray(4 * w * h)
    for c, value in enumerate(MARK['shell']):      # each channel at once (in C)
        table = bytearray(256)
        table[1] = value
        img[c::4] = mask.translate(table)

    def put(x, y, col):
        if 0 <= x < w and 0 <= y < h:
            img[4 * (y * w + x):4 * (y * w + x) + 4] = col

    for place in places:
        col = bytearray(MARK[place['kind']])
        for pa, pb in place.get('lines', ()):
            x0, y0, x1, y1 = pa[0] * w, pa[1] * h, pb[0] * w, pb[1] * h
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                t = k / float(n)
                cx, cy = int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)
                put(cx, cy, col)
                put(cx + 1, cy, col)
        for p in place.get('pixels', ()):
            x, y = p % w, p // w
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    put(x + dx, y + dy, col)
    return img
