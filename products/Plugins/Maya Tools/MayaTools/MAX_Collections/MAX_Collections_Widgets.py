# MAX Collections - Qt side of the max widgets (MAX_Collections_Widgets.mel).
# MEL creates every control with Maya's own command; this file only adds things MEL can't do:
#   watch_columns(form, cell, columns) : re-lay a formLayout when the number of columns that fit changes
#   tab_height(layout, labels, height)     : minimum tab height of a tabLayout
#   set_text_color(control, r, g, b)       : text color through the palette (None = Maya's)
#   sticky_strip(layout, r, g, b, height)  : color strip pinned to the top of a tab page's scroll area
#   add_corner(control, r, g, b, size, icon) : draw an icon (or a colored triangle) in the bottom-left corner
# Everything here is a child of the control's Qt widget, so Qt deletes it with the UI:
# no scriptJob, nothing runs while nothing changes.
# Works on Python 2 (PySide2) and Python 3 (PySide2 / PySide6).
import maya.cmds as cmds
import maya.mel as mel
import maya.utils
import maya.OpenMayaUI as omui

try:
    from PySide6 import QtCore, QtGui, QtWidgets
    from shiboken6 import getCppPointer, isValid, wrapInstance
except ImportError:
    from PySide2 import QtCore, QtGui, QtWidgets
    from shiboken2 import getCppPointer, isValid, wrapInstance

try:
    _long = long  # Python 2
except NameError:
    _long = int

# Keep the Python side of each helper alive: control path -> helper
_watchers = {}
_corners = {}


def _exists(name):
    return cmds.control(name, exists=True) or cmds.layout(name, exists=True)


def _prune(store):
    for key in list(store):
        if not _exists(key):
            store.pop(key, None)


def _widget(name):
    ptr = omui.MQtUtil.findControl(name)
    if not ptr:
        ptr = omui.MQtUtil.findLayout(name)
    if not ptr:
        return None
    return wrapInstance(_long(ptr), QtWidgets.QWidget)


def _on(helper, widget):
    """helper still belongs to `widget`. A window opened again has new controls with the old names: the
    helper kept under such a name is deleted, or still sits on the old control."""
    if helper is None or not isValid(helper):
        return False
    parent = helper.parent()
    return parent is not None and isValid(parent) and getCppPointer(parent)[0] == getCppPointer(widget)[0]


# ---------------------------------------------------------------- responsive columns
def _columns_for(width, cell):
    return max(1, int(width) // cell)


class _ColumnWatcher(QtCore.QObject):
    def __init__(self, form, cell, columns, parent):
        super(_ColumnWatcher, self).__init__(parent)
        self.form = form
        self.cell = max(1, int(cell))
        self.columns = int(columns)
        self.width = 0
        self.pending = False

    def eventFilter(self, obj, event):
        if event.type() == QtCore.QEvent.Resize:
            self.width = event.size().width()
            self.schedule()
        return False

    def schedule(self):
        if self.width > 1 and not self.pending and _columns_for(self.width, self.cell) != self.columns:
            # Re-layout after Qt finished this resize, never inside it
            self.pending = True
            maya.utils.executeDeferred(self.apply)

    def apply(self):
        self.pending = False
        if not cmds.formLayout(self.form, exists=True):
            return
        columns = _columns_for(self.width, self.cell)
        if columns == self.columns:
            return
        self.columns = columns
        mel.eval('maxFormLayout("%s", "-columns %d")' % (self.form, columns))


def watch_columns(form, cell=88, columns=3):
    """Follow the width of formLayout `form`. cell = narrowest width of one button (px),
    columns = the column count MEL already laid it out with."""
    _prune(_watchers)
    widget = _widget(form)
    if widget is None:
        return False
    old = _watchers.get(form)
    if _on(old, widget):
        widget.removeEventFilter(old)
    watcher = _ColumnWatcher(form, cell, columns, widget)
    widget.installEventFilter(watcher)
    _watchers[form] = watcher
    watcher.width = widget.width()
    watcher.schedule()
    return True


# ---------------------------------------------------------------- corner mark
class _Corner(QtWidgets.QWidget):
    """Mark in the bottom-left corner: an icon (svg/png) or, without one, a colored triangle.
    Clicks go through to the control underneath."""

    def __init__(self, parent, color, size, icon=""):
        super(_Corner, self).__init__(parent)
        self.setObjectName("maxCorner")
        self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        self.set_look(color, size, icon)
        parent.installEventFilter(self)
        self.show()

    def set_look(self, color, size, icon):
        self.color = QtGui.QColor.fromRgbF(color[0], color[1], color[2])
        self.side = max(2, int(size))
        self.icon = QtGui.QIcon(icon) if icon else None
        if self.icon is not None and self.icon.isNull():
            self.icon = None  # file missing / unreadable: fall back to the triangle
        self.place()
        self.update()

    def eventFilter(self, obj, event):
        if event.type() == QtCore.QEvent.Resize:
            self.place()
        return False

    def place(self):
        parent = self.parentWidget()
        self.setGeometry(0, parent.height() - self.side, self.side, self.side)
        self.raise_()

    def paintEvent(self, event):
        s = self.side
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        if self.icon is not None:
            self.icon.paint(painter, QtCore.QRect(0, 0, s, s))
        else:
            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(self.color)
            painter.drawPolygon(QtGui.QPolygon([QtCore.QPoint(0, 0), QtCore.QPoint(0, s), QtCore.QPoint(s, s)]))
        painter.end()


def add_corner(control, r, g, b, size=8, icon=""):
    """Add (or update) the corner mark of `control`. icon = full path of an svg/png, "" = triangle."""
    _prune(_corners)
    widget = _widget(control)
    if widget is None:
        return False
    corner = _corners.get(control)
    if _on(corner, widget):
        corner.set_look((r, g, b), size, icon)
        return True
    _corners[control] = _Corner(widget, (r, g, b), size, icon)
    return True

def remove_corner(control):
    corner = _corners.pop(control, None)
    if corner is not None and isValid(corner):
        corner.parentWidget().removeEventFilter(corner)
        corner.hide()
        corner.deleteLater()
    return True


# ---------------------------------------------------------------- text color
_palettes = {}  # control path -> its original palette, to undo set_text_color


def set_text_color(control, r=None, g=None, b=None):
    """Text color of `control` through its palette. r = None puts Maya's own colors back."""
    _prune(_palettes)
    widget = _widget(control)
    if widget is None:
        return False
    if control not in _palettes:
        _palettes[control] = QtGui.QPalette(widget.palette())
    if r is None:
        widget.setPalette(_palettes[control])
        widget.update()
        return True
    palette = QtGui.QPalette(widget.palette())
    color = QtGui.QColor.fromRgbF(r, g, b)
    for role in (QtGui.QPalette.WindowText, QtGui.QPalette.ButtonText, QtGui.QPalette.Text):
        palette.setColor(role, color)
    widget.setPalette(palette)
    for child in widget.findChildren(QtWidgets.QWidget):  # the label inside Maya's button
        child.setPalette(palette)
    widget.update()
    return True


# ---------------------------------------------------------------- tab height
def _find_tab_bar(widget, labels):
    """The QTabBar whose tab texts are `labels`. Maya may put the bar of a scrollable tabLayout
    outside the layout's own widget, so look in the widget, then in its parents."""
    labels = list(labels)
    node = widget
    for _ in range(4):
        if node is None:
            break
        bars = node.findChildren(QtWidgets.QTabBar)
        if isinstance(node, QtWidgets.QTabBar):
            bars.insert(0, node)
        for bar in bars:
            if [bar.tabText(i).replace("&&", "&") for i in range(bar.count())] == labels:
                return bar
        node = node.parentWidget()
    return None


def tab_height(layout, labels, height):
    """Minimum height of the tabs of tabLayout `layout` (a style sheet on that bar only, so the rest
    of Maya's tab style stays). Colors set on a tab bar were taken back by Maya; a size is not."""
    widget = _widget(layout)
    if widget is None:
        return False
    bar = _find_tab_bar(widget, labels)
    if bar is None:
        cmds.warning("maxTabLayout: tab bar with tabs %s not found" % (list(labels),))
        return False
    bar.setStyleSheet("QTabBar::tab { min-height: %dpx; }" % int(height))
    return True


# ---------------------------------------------------------------- sticky top strip
# One strip per scroll area, drawn on the scroll area itself (not on the scrolling content), so it
# stays at the top while the content scrolls. Each tab page registers its color; the strip shows
# the color of the page that is visible, and repaints when a page is shown or hidden.
_sticky = {}  # id(scroll area) -> _StickyStrip


def _scroll_area_of(widget):
    node = widget
    while node is not None:
        if isinstance(node, QtWidgets.QScrollArea):
            return node
        node = node.parentWidget()
    return None


class _StickyStrip(QtWidgets.QWidget):
    def __init__(self, area, height):
        super(_StickyStrip, self).__init__(area)
        self.setObjectName("maxStickyStrip")
        self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        self.area = area
        self.side = max(1, int(height))
        self.pages = []  # [(page widget, QColor)]
        area.installEventFilter(self)
        self.place()
        self.show()

    def add_page(self, page, color):
        self.pages = [(p, c) for (p, c) in self.pages if p is not page]
        self.pages.append((page, color))
        page.installEventFilter(self)
        self.update()

    def eventFilter(self, obj, event):
        kind = event.type()
        if obj is self.area and kind in (QtCore.QEvent.Resize, QtCore.QEvent.LayoutRequest, QtCore.QEvent.Show):
            self.place()
        elif kind in (QtCore.QEvent.Show, QtCore.QEvent.Hide):
            self.update()
        return False

    def place(self):
        viewport = self.area.viewport().geometry()
        self.setGeometry(viewport.x(), viewport.y(), viewport.width(), self.side)
        self.raise_()

    def paintEvent(self, event):
        color = None
        for page, page_color in self.pages:
            try:
                if page.isVisible():
                    color = page_color
                    break
            except RuntimeError:
                continue  # page deleted with an older UI
        if color is None:
            return
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), color)
        painter.end()


def sticky_strip(layout, r, g, b, height=3):
    """Colored strip pinned to the top of the scroll area that holds `layout` (a tab page)."""
    page = _widget(layout)
    if page is None:
        return False
    area = _scroll_area_of(page)
    if area is None:
        cmds.warning("maxColumnLayout: no scroll area above " + layout)
        return False
    for key in list(_sticky):
        try:
            _sticky[key].isVisible()
        except RuntimeError:
            _sticky.pop(key, None)  # deleted with an older UI
    strip = _sticky.get(id(area))
    if strip is None or strip.area is not area:
        strip = _StickyStrip(area, height)
        _sticky[id(area)] = strip
    strip.add_page(page, QtGui.QColor.fromRgbF(r, g, b))
    return True
