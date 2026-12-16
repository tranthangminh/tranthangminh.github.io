# MAX Normal Check: look at a baked normal map through the low poly's UVs and list the places that
# look like bake errors, each one selects the vertices there.
# Python 2 and 3 (Maya 2018-2027), maya.cmds + maya.api.OpenMaya only, no numpy.
# MAX Collections button (Bake > Tools): MAX_RunPythonModuleCMD imports this module and calls
# open_normal_check(). Pasted alone in the Script Editor's Python tab and run: the window opens too.
#
# Use: select the low poly mesh(es), Check. The normal map is the one in the material (bump2d set to
# Tangent Space Normals, aiNormalMap, StingrayPBS...) unless a file is picked. What is found (see
# max_normal_check_find.py for how):
#   Triangle imprint      the colour steps across a low poly line (edge or quad diagonal)
#   Hard edge in shell    a hard edge not split in UV (the mesh alone)
#   Extreme tilt          normals tilted over 70 deg: black in the viewport (missed rays, no cage)
#   Odd spot              a small one-way blob in a flat area
# A row selects the vertices right at that place (its label lists them). Map / Errors in UV Editor
# show the map (or the map with the places drawn on it) in the UV Editor. Save error map writes
#
# Files (all in MAX_Collections/NormalCheck, flat: MAX_RunPythonModuleCMD puts this folder on
# sys.path; every name starts with max_normal_check_ so no other tool's module can clash):
#   max_normal_check.py         this file: the window
#   max_normal_check_find.py    the checks, on plain data (no Maya)
#   max_normal_check_mesh.py    reading the meshes, finding the map in the material, component names
#   max_normal_check_image.py   reading the map, writing the error map (PNG)
from __future__ import division, print_function

import sys as _sys

if __name__ == "__main__":
    # Pasted alone in the Script Editor's Python tab: find the other parts where Install put them.
    import maya.mel as _mel
    _dir = _mel.eval("internalVar -uad") + "scripts/MayaTools/MAX_Collections/NormalCheck"
    if _dir not in _sys.path:
        _sys.path.insert(0, _dir)

import os
import time

import maya.cmds as cmds
import maya.mel as mel

import max_normal_check_find
import max_normal_check_image
import max_normal_check_mesh

# The button reloads only this file: reload the parts too, so an edited part works without restarting
try:
    from importlib import reload as _reload     # Python 3
except ImportError:
    _reload = reload                            # Python 2 (Maya 2018-2020): built in
for _part in (max_normal_check_find, max_normal_check_image, max_normal_check_mesh):
    _reload(_part)

from max_normal_check_find import KINDS, Cancelled, check, draw_marks
from max_normal_check_image import load, write_png
from max_normal_check_mesh import find_normal_maps, picked_meshes, read_mesh, vertex_names

WINDOW = 'MAXNormalCheckWindow'
TITLE = 'Normal Check'
# Controls and optionVars all start with MAXNC_ (Max Normal Check)
F_MAP = 'MAXNC_map'
L_ROWS = 'MAXNC_rows'
T_SUM = 'MAXNC_summary'
SETTINGS = (('MAXNC_extreme', 'Extreme tilt', max_normal_check_find.EXTREME_DEG, 30, 89, 'deg',
             'A normal tilted more than this from the surface is an error (black in the viewport)'),
            ('MAXNC_spot', 'Odd spot', max_normal_check_find.SPOT_DEG, 10, 80, 'deg',
             'A small blob tilted more than this, all one way, in a flat area'),
            ('MAXNC_step', 'Triangle step', max_normal_check_find.STEP, 2, 60, '/255',
             'A colour step this big (0-255) across a low poly line, along most of it, is an imprint. '
             'Lower = finds fainter ones (and more false ones)'))
LABELS = dict(KINDS)
SHORT = {'tri': 'Triangle', 'hard': 'Hard edge', 'tilt': 'Tilt', 'spot': 'Spot'}
TIPS = {'tri': 'The colour steps across a low poly edge / quad diagonal: the triangle shows in the bake',
        'hard': 'A hard edge inside a UV shell: the bake prints a seam there (split the UVs or soften it)',
        'tilt': 'Normals tilted far over: black in the viewport (rays missed the high poly / no cage)',
        'spot': 'A small one-way blob in a flat area (a ray hit the wrong place)'}
PRODUCTS = 'tranthangminh.github.io/products'
ORANGE = (0.859, 0.580, 0.337)
PLAIN = (0.365, 0.365, 0.365)

_ui = {'rows': [], 'meshes': []}     # rows: [(label, component names)]


def _token(name, fallback):
    """A theme colour of MAX Collections (MAX_Collections_Theme.mel), or fallback."""
    try:
        mel.eval('if (!`exists MAX_ThemeInitCMD`) source "%sscripts/MayaTools/MAX_Collections/MAX_Collections_Theme.mel";'
                 % cmds.internalVar(userAppDir=True))
        mel.eval('MAX_ThemeInitCMD();')
        v = mel.eval('global float $gMAX_%s[]; $tmp_maxnc = $gMAX_%s;' % (name, name))
        if v and len(v) == 3:
            return tuple(v)
    except Exception:
        pass
    return fallback


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(int(max(0.0, min(1.0, c)) * 255 + 0.5) for c in rgb)


def _ov(name, default):
    return cmds.optionVar(q=name) if cmds.optionVar(exists=name) else default


def _value(name, default):
    """A setting: from its field, or (window closed) what was kept."""
    if cmds.floatField(name, exists=True):
        return cmds.floatField(name, q=True, v=True)
    return _ov(name, default)


def _keep(name):
    def run(v):
        cmds.optionVar(fv=(name, float(v)))
    return run


def _check_on(kind):
    name = 'MAXNC_on_' + kind
    if cmds.checkBox(name, exists=True):
        return cmds.checkBox(name, q=True, v=True)
    return bool(_ov(name, 1))


# --- map ---------------------------------------------------------------------------------------

def _ui_browse(*args):
    start = cmds.textField(F_MAP, q=True, tx=True)
    picked = cmds.fileDialog2(fileMode=1, caption='Normal map',
                              fileFilter='Images (*.png *.tga *.tif *.tiff *.jpg *.jpeg *.exr *.psd);;All files (*.*)',
                              dir=os.path.dirname(start) if start else None)
    if picked:
        cmds.textField(F_MAP, e=True, tx=picked[0])


def _ui_find(*args, **kw):
    """The normal map of the material of meshes (default: the selected ones) into the field."""
    meshes = kw.get('meshes') or picked_meshes()
    if not meshes:
        _say('Select the low poly mesh first.', warn=True)
        return None
    for m in meshes:
        maps = find_normal_maps(m)
        if maps:
            if cmds.textField(F_MAP, exists=True):
                cmds.textField(F_MAP, e=True, tx=maps[0])
            _say('Normal map from the material of %s.' % m.split('|')[-1])
            return maps[0]
    _say('No normal map in the material of the selection: pick the file (...).', warn=True)
    return None


def _say(text, warn=False):
    """The summary under the Check button (one line per line of text, no wrapping: its height
    follows the lines), and the Script Editor."""
    if cmds.text(T_SUM, exists=True):
        cmds.text(T_SUM, e=True, l=text, h=16 * (text.count('\n') + 1) + 4)
    if warn:
        cmds.warning('Normal Check: ' + text)
    else:
        print('Normal Check: ' + text)


# --- check -------------------------------------------------------------------------------------

def run_check(path=None, meshes=None, save_map=None):
    """Check the selected meshes (or meshes) against the map (path, else the field, else the one in
    the material). Returns the result of max_normal_check_find.check plus 'rows', or None."""
    meshes = meshes or picked_meshes()
    if not meshes:
        _say('Select the low poly mesh(es), then Check.', warn=True)
        return None
    if path is None and cmds.textField(F_MAP, exists=True):
        path = cmds.textField(F_MAP, q=True, tx=True).strip()
    if not path:
        path = _ui_find(meshes=meshes)
    if not path or not os.path.isfile(path):
        _say('Normal map not found: %s' % (path or '(none)'), warn=True)
        return None
    if save_map is None:
        save_map = bool(_ov('MAXNC_save', 0)) if not cmds.checkBox('MAXNC_save', exists=True) else \
            cmds.checkBox('MAXNC_save', q=True, v=True)
    kinds = tuple(k for k, _ in KINDS if _check_on(k))
    gui = not cmds.about(batch=True)
    t0 = time.time()

    def tick(text, frac):
        if not gui:
            return True
        if cmds.progressWindow(q=True, isCancelled=True):
            return False
        cmds.progressWindow(e=True, status=text, progress=int(max(0.0, min(1.0, frac)) * 100))
        return True

    if gui:
        cmds.progressWindow(title=TITLE, status='Reading', progress=0, isInterruptable=True)
    try:
        tick('Reading the meshes', 0.0)
        data = [d for d in (read_mesh(m) for m in meshes) if d]
        tick('Reading the map', 0.0)
        w, h, px = load(path)
        degs = [_value(s[0], s[2]) for s in SETTINGS]
        result = check(data, w, h, px, extreme_deg=degs[0], spot_deg=degs[1], step=int(degs[2]),
                       mark=save_map, tick=tick, kinds=kinds)
    except Cancelled:
        _say('Cancelled.')
        return None
    except IOError as e:
        _say(str(e), warn=True)
        return None
    finally:
        if gui:
            cmds.progressWindow(endProgress=True)
    result['rows'] = _rows(data, result['places'])
    result['map'] = (path, w, h)
    if save_map and result['mark'] is not None:
        out = os.path.splitext(path)[0] + '_check.png'
        try:
            write_png(out, w, h, result['mark'])
            result['notes'].append('Error map: %s' % out)
        except (IOError, OSError):
            result['notes'].append("Can't write the error map next to the map: %s" % out)
    counts = dict((k, 0) for k, _ in KINDS)
    for p in result['places']:
        counts[p['kind']] += 1
    parts = ['%s %d' % (SHORT[k], counts[k]) for k, _ in KINDS if k in kinds]
    skipped = sum(d['outside'] for d in data)
    if skipped:
        result['notes'].append('%d faces with UVs outside 0-1 were not checked.' % skipped)
    head = ('Nothing found' if not result['places'] else '%d places: %s' % (len(result['places']), ', '.join(parts)))
    _say('%s  (%s, %d x %d, %.1fs)%s' % (head, os.path.basename(path), w, h, time.time() - t0,
                                       ''.join('\n' + n for n in result['notes'])))
    _ui['rows'] = result['rows']
    _ui['meshes'] = [d['name'] for d in data]
    _ui['result'] = result
    _fill_list()
    return result


def _vtx_text(verts, most=4):
    """'vtx 12, 15, 40 +3'"""
    v = sorted(verts)
    return 'vtx ' + ', '.join(str(i) for i in v[:most]) + (' +%d' % (len(v) - most) if len(v) > most else '')


def _rows(data, places):
    """One row per place: (label, the vertices right there). Tilt / Spot: only the vertices at the
    pixels found (max_normal_check_find.near_vertices), not every vertex of the faces under them."""
    rows = []
    for p in places:
        name = data[p['mesh']]['name']
        short = name.split('|')[-1]
        if p['kind'] == 'tri':
            what = '%d line%s, step %d' % (p['size'], '' if p['size'] == 1 else 's', p['strength'])
        elif p['kind'] == 'hard':
            what = 'edge %s' % ', '.join(str(e) for e in sorted(p['edges'])[:4])
        else:
            what = '%d px, up to %d deg' % (p['size'], p['strength'])
        rows.append(('%-9s %s %s  (%s)' % (SHORT[p['kind']], short, _vtx_text(p['verts']), what),
                     vertex_names(name, p['verts'])))
    return rows


# --- UV Editor -----------------------------------------------------------------------------------
# The map (or the map darkened with the places drawn on it) is loaded into the UV Editor as an image
# of its own (textureWindow -loadImage): it shows even when the mesh's material has no such texture.
# A copy at most UV_SIZE px, written to Maya's temp folder under a new name each time (the UV Editor
# keeps an image by its path), colour management off for it (Maya 2027 crashed in OCIO on a 2048 px
# image loaded this way). Clear takes our images out and puts back the image shown before.
UV_SIZE = 1024
UV_PREFIX = 'MAXNC_uv_'
_uv = {'old': None}


def _uv_panel():
    """The UV Editor's panel, opened when it is not shown."""
    panels = cmds.getPanel(scriptType='polyTexturePlacementPanel') or []
    if not panels or panels[0] not in (cmds.getPanel(visiblePanels=True) or []):
        mel.eval('TextureViewWindow')
        panels = cmds.getPanel(scriptType='polyTexturePlacementPanel') or []
    return panels[0] if panels else None


def _uv_ours(panel):
    """Indexes of the images we loaded (their names hold UV_PREFIX)."""
    names = cmds.textureWindow(panel, q=True, imageNames=True) or []
    return [i for i, n in enumerate(names) if UV_PREFIX in n]


def show_in_uv_editor(errors=False):
    """The normal map (errors=True: darkened, the places of the last check drawn on it) in the UV
    Editor. Returns the file loaded, or None."""
    res = _ui.get('result')
    path = cmds.textField(F_MAP, q=True, tx=True).strip() if cmds.textField(F_MAP, exists=True) else ''
    if res and (errors or not path):
        path = res['map'][0]
    if not path:
        path = _ui_find(meshes=picked_meshes()) or ''
    if not path or not os.path.isfile(path):
        _say('No normal map to show: pick the file or Check first.', warn=True)
        return None
    if errors and not res:
        _say('Check first: the errors come from the last check.', warn=True)
        return None
    try:
        w, h, px = load(path, UV_SIZE)
    except IOError as e:
        _say(str(e), warn=True)
        return None
    if errors:
        px = px.translate(bytearray(int(v * 0.5) for v in range(256)))
        px[3::4] = bytearray(b'\xff') * (w * h)
        draw_marks(px, w, h, res['places'], res['map'][1], res['map'][2])
    tmp = cmds.internalVar(userTmpDir=True)
    for f in os.listdir(tmp):        # earlier copies (shown ones stay in memory)
        if f.startswith(UV_PREFIX):
            try:
                os.remove(os.path.join(tmp, f))
            except OSError:
                pass
    out = os.path.join(tmp, '%s%d.png' % (UV_PREFIX, int(time.time() * 1000))).replace('\\', '/')
    write_png(out, w, h, px)
    panel = _uv_panel()
    if not panel:
        _say('No UV Editor found.', warn=True)
        return None
    if _uv['old'] is None:
        _uv['old'] = (cmds.textureWindow(panel, q=True, imageNumber=True),
                      cmds.textureWindow(panel, q=True, imageDisplay=True))
    cmds.textureWindow(panel, e=True, cmEnabled=False)
    cmds.textureWindow(panel, e=True, loadImage=out)
    ours = _uv_ours(panel)
    if ours:
        cmds.textureWindow(panel, e=True, imageNumber=ours[-1])
    cmds.textureWindow(panel, e=True, cmEnabled=False)
    cmds.textureWindow(panel, e=True, imageDisplay=True)
    _say('UV Editor: %s%s (%d px).' % (os.path.basename(path), ' + errors' if errors else '', w))
    return out


def clear_uv_editor(*args):
    """Take our images out of the UV Editor, show the image shown before."""
    panels = cmds.getPanel(scriptType='polyTexturePlacementPanel') or []
    if not panels:
        return
    panel = panels[0]
    for i in reversed(_uv_ours(panel)):
        try:
            cmds.textureWindow(panel, e=True, imageNumber=i)
            cmds.textureWindow(panel, e=True, removeImage=True)
        except RuntimeError:
            pass
    if _uv['old'] is not None:
        number, shown = _uv['old']
        try:
            if number >= 0:
                cmds.textureWindow(panel, e=True, imageNumber=number)
            cmds.textureWindow(panel, e=True, imageDisplay=shown)
        except RuntimeError:
            pass
        _uv['old'] = None
    _say('UV Editor: back to its own image.')


def _fill_list():
    if not cmds.textScrollList(L_ROWS, exists=True):
        return
    cmds.textScrollList(L_ROWS, e=True, ra=True)
    for label, _ in _ui['rows']:
        cmds.textScrollList(L_ROWS, e=True, a=label)


def _ui_pick(*args):
    """Rows picked: select their vertices."""
    idx = cmds.textScrollList(L_ROWS, q=True, sii=True) or []
    comps = []
    for i in idx:
        if 0 < i <= len(_ui['rows']):
            comps += _ui['rows'][i - 1][1]
    if comps:
        cmds.select(comps, r=True)


def _ui_select_all(kind=None):
    def run(*args):
        comps = []
        idx = []
        for i, (label, c) in enumerate(_ui['rows']):
            if kind is None or label.startswith(SHORT[kind]):
                comps += c
                idx.append(i + 1)
        if not comps:
            _say('Nothing to select.')
            return
        cmds.textScrollList(L_ROWS, e=True, da=True)
        for i in idx:
            cmds.textScrollList(L_ROWS, e=True, sii=i)
        cmds.select(comps, r=True)
    return run


def _ui_run(*args):
    run_check()


# --- window ------------------------------------------------------------------------------------

def open_normal_check(*args):
    if cmds.window(WINDOW, exists=True):
        cmds.deleteUI(WINDOW, window=True)
    header = _token('headerBake', (0.30, 0.33, 0.36))
    orange = _token('cOrange', ORANGE)
    plain = _token('bgControl', PLAIN)
    cmds.window(WINDOW, title=TITLE, mnb=False, mxb=False, w=380, h=520)
    form = cmds.formLayout()
    top = cmds.columnLayout(adj=True, rs=5)
    cmds.text(l='Select the low poly mesh(es), then Check Normal Map.', al='left', h=20)
    cmds.rowLayout(nc=4, adj=2, cw4=(70, 100, 28, 44), ct4=('left', 'both', 'both', 'both'), co4=(0, 2, 2, 2))
    cmds.text(l='Normal map', al='left')
    cmds.textField(F_MAP, tx='', ann='Empty: the normal map of the mesh\'s material (bump2d Tangent Space '
                                     'Normals, aiNormalMap, StingrayPBS...)')
    cmds.button(l='...', h=22, bgc=plain, c=_ui_browse, ann='Pick the normal map file')
    cmds.button(l='Find', h=22, bgc=plain, c=_ui_find, ann='Put the normal map of the selected mesh\'s material here')
    cmds.setParent('..')

    cmds.frameLayout(l='Settings', cll=True, cl=bool(_ov('MAXNC_settingsClosed', 0)), bgc=header, mw=6, mh=4,
                     cc=lambda *a: cmds.optionVar(iv=('MAXNC_settingsClosed', 1)),
                     ec=lambda *a: cmds.optionVar(iv=('MAXNC_settingsClosed', 0)))
    cmds.columnLayout(adj=True, rs=3)
    for name, label, default, lo, hi, unit, ann in SETTINGS:
        cmds.rowLayout(nc=3, adj=3, cw3=(110, 60, 40), ct3=('right', 'both', 'left'), co3=(0, 4, 4))
        cmds.text(l=label, al='right', ann=ann)
        cmds.floatField(name, v=_ov(name, default), min=lo, max=hi, pre=0, cc=_keep(name), ann=ann)
        cmds.text(l=unit, al='left')
        cmds.setParent('..')
    cmds.text(l='Look for', al='left', fn='smallPlainLabelFont')
    cmds.rowLayout(nc=2, cw2=(170, 170))
    for i, (kind, label) in enumerate(KINDS):
        if i == 2:
            cmds.setParent('..')
            cmds.rowLayout(nc=2, cw2=(170, 170))
        cmds.checkBox('MAXNC_on_' + kind, l=label, v=bool(_ov('MAXNC_on_' + kind, 1)), ann=TIPS[kind],
                      cc=lambda v, k=kind: cmds.optionVar(iv=('MAXNC_on_' + k, int(bool(v)))))
    cmds.setParent('..')
    cmds.checkBox('MAXNC_save', l='Save error map (<map>_check.png next to the map)', v=bool(_ov('MAXNC_save', 0)),
                  ann='Each kind in its colour over the shells: Triangle yellow, Hard edge cyan, Tilt red, Spot orange',
                  cc=lambda v: cmds.optionVar(iv=('MAXNC_save', int(bool(v)))))
    cmds.setParent('..')
    cmds.setParent('..')

    cmds.button(l='Check Normal Map', h=36, bgc=orange, c=_ui_run,
                ann='Check the selected meshes against the normal map; the places found are listed below')
    cmds.text(T_SUM, l='', al='left', h=20, w=100)
    cmds.setParent('..')
    rows = cmds.textScrollList(L_ROWS, ams=True, sc=_ui_pick, fn='fixedWidthFont',
                               ann='Click a place: the vertices right there are selected (listed in the row). Ctrl / Shift: more')
    cmds.popupMenu(parent=rows)
    cmds.menuItem(l='Select all', c=_ui_select_all())
    for kind, label in KINDS:
        cmds.menuItem(l='Select all: ' + label, c=_ui_select_all(kind))
    bottom = cmds.columnLayout(adj=True, rs=4)
    uv = cmds.formLayout()
    b1 = cmds.button(l='Map in UV Editor', h=26, bgc=plain, c=lambda *a: show_in_uv_editor(False),
                     ann='Show the normal map in the UV Editor (a copy at most %d px)' % UV_SIZE)
    b2 = cmds.button(l='Errors in UV Editor', h=26, bgc=plain, c=lambda *a: show_in_uv_editor(True),
                     ann='Show the normal map darkened with the places of the last check on it: '
                         'Triangle yellow, Hard edge cyan, Tilt red, Spot orange')
    b3 = cmds.button(l='Clear', h=26, bgc=plain, c=clear_uv_editor,
                     ann='Take these images out of the UV Editor, show its own image again')
    cmds.setParent('..')
    cmds.formLayout(uv, e=True, attachForm=[(b1, 'left', 0), (b3, 'right', 0)],
                    attachPosition=[(b1, 'right', 1, 40), (b2, 'left', 1, 40), (b2, 'right', 1, 80), (b3, 'left', 1, 80)])
    cmds.rowLayout(nc=2, adj=1, cw2=(100, 90))
    cmds.text(l='More products: <a href="https://%s" style="color:%s">%s</a>' % (PRODUCTS, _hex(orange), PRODUCTS),
              hl=True, al='left', ann='Open the website')
    cmds.button(l='Select all', h=24, bgc=plain, c=_ui_select_all(), ann='Select every place in the list')
    cmds.setParent('..')
    cmds.setParent('..')
    cmds.setParent('..')
    # the list takes the window's height
    cmds.formLayout(form, e=True,
                    attachForm=[(top, 'top', 6), (top, 'left', 6), (top, 'right', 6), (rows, 'left', 6),
                                (rows, 'right', 6), (bottom, 'left', 6), (bottom, 'right', 6), (bottom, 'bottom', 6)],
                    attachControl=[(rows, 'top', 6, top), (rows, 'bottom', 4, bottom)])
    cmds.showWindow(WINDOW)
    _fill_list()


# Pasted in the Script Editor (Python tab) and run: open the window. Imported (the MAX Collections
# button, MAX_RunPythonModuleCMD): nothing runs until the button calls open_normal_check().
if __name__ == "__main__":
    open_normal_check()
