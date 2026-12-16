# MAX Normal Check - image: read a normal map into plain bytes, write a PNG (the error map).
# Python 2 and 3 (Maya 2018-2027); maya.api.OpenMaya (MImage) + the standard library only.
# Pixels: one bytearray RGBA, 4 bytes a pixel, rows from the BOTTOM up (as MImage gives them), so
# row y is v = (y + 0.5) / height, the same way up as UVs.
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
import ctypes
import struct
import zlib


def load(path, max_size=0):
    """(width, height, pixels) of an image file (png, tga, tif, jpg, exr... what Maya reads).
    max_size > 0: made smaller (nearest pixel) when wider / taller than that. Raises IOError."""
    import maya.api.OpenMaya as om
    img = om.MImage()
    try:
        img.readFromFile(path)
    except Exception:
        raise IOError("Can't read the image: %s" % path)
    w, h = [int(x) for x in img.getSize()]
    if not w or not h:
        raise IOError("Empty image: %s" % path)
    if max_size and max(w, h) > max_size:
        s = max_size / float(max(w, h))
        w, h = max(1, int(round(w * s))), max(1, int(round(h * s)))
        img.resize(w, h, False)
        w, h = [int(x) for x in img.getSize()]
    ptr = img.pixels()
    if img.pixelType() == om.MImage.kFloat:
        # exr / hdr: 0..1 floats -> 0..255 bytes
        floats = array.array('f')
        raw = ctypes.string_at(ptr, w * h * 16)
        try:
            floats.frombytes(raw)       # Python 3
        except AttributeError:
            floats.fromstring(raw)      # Python 2
        pixels = bytearray(min(255, max(0, int(f * 255.0 + 0.5))) for f in floats)
    else:
        pixels = bytearray(ctypes.string_at(ptr, w * h * 4))
    if _has_alpha(pixels):
        # Maya 2027's MImage premultiplies (RGB times alpha, alpha 0 = black): read the colours again
        # with Qt, which keeps them; no Qt: divide back (alpha 0 stays black)
        again = _qt_load(path, w, h)
        pixels = again if again is not None else _unpremultiply(pixels)
    return w, h, pixels


def _has_alpha(pixels):
    """Some pixel is not fully opaque (checked in C: alpha bytes mapped to 0 / 1)."""
    table = bytearray(b"\x01") * 256
    table[255] = 0
    return pixels[3::4].translate(table).find(b"\x01") >= 0


def _qt_load(path, w, h):
    """RGBA, rows bottom up, straight (not premultiplied) colours, at w x h; None without Qt."""
    try:
        try:
            from PySide6 import QtCore, QtGui
        except ImportError:
            from PySide2 import QtCore, QtGui
        img = QtGui.QImage(path)
        if img.isNull():
            return None
        if (img.width(), img.height()) != (w, h):
            img = img.scaled(w, h, QtCore.Qt.IgnoreAspectRatio, QtCore.Qt.FastTransformation)
        img = img.convertToFormat(QtGui.QImage.Format_RGBA8888)
        line = img.bytesPerLine()
        raw = bytes(img.constBits())[:line * h]
        if len(raw) < line * h:
            return None
        out = bytearray()
        for y in range(h - 1, -1, -1):
            out += raw[y * line:y * line + 4 * w]
        return out
    except Exception:
        return None


def _unpremultiply(pixels):
    out = bytearray(pixels)
    for i in range(3, len(out), 4):
        a = out[i]
        if 0 < a < 255:
            for c in (i - 3, i - 2, i - 1):
                out[c] = min(255, int(out[c] * 255.0 / a + 0.5))
    return out


def write_png(path, w, h, pixels):
    """Write RGBA pixels (rows bottom up, as load gives them) to a PNG file."""
    row = w * 4
    raw = bytearray()
    for y in range(h - 1, -1, -1):          # PNG rows go top down
        raw += b"\x00"
        raw += pixels[y * row:(y + 1) * row]

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)

    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
