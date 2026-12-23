# -*- coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#                     /\               /\
#                    /  \_____________/  \
#                   /                     \         ┌────────────────────────────────────────┐
#                  |    ___         ___    |        │  O L I V I A                           │
#                  |   (_◒_)       (_◒_)   |        │  tus páginas, en orden                 │
#                  |          ▾            |        │                                        │
#                   \   =    \_/\_/    =  /         │  hecha a mano por M I G U E L  C O D E │
#            ✿       '.__________________.'         │  Miguel Ángel Rincón León · @mianrile  │
#                     /▓▓▓▓▓▓|    |▓▓▓▓▓▓\          │  the empire Labs · Bogotá · 2026       │
#           ❀        /▓▓▓▓▓▓▓|    |▓▓▓▓▓▓▓\         └────────────────────────────────────────┘
#                   (▓▓▓▓▓▓▓▓'----'▓▓▓▓▓▓▓▓)
#                    \__/  \______/  \__/          «no me mires así, solo ordeno tus PDF»
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
Olivia — organizador de páginas PDF para Windows.
Complemento independiente de Corto Suite. Un producto de the empire.

Organiza páginas (quitar, poner, girar, reordenar, exportar) y, desde la 2.1, también
recorta, numera, une, compara, reconoce texto, anota, llena formularios, firma, protege
y guarda en PDF/A. Todo local, sin nube ni cuentas.
"""
import os
import re
import sys
import shutil
import io
import tempfile

import pymupdf
import herramientas
import firmas
import escaner
import revista
import json
import time
import datetime
import conversor
import compresor
from compresor import compress_bytes, NIVELES, NOMBRES, DESCRIPCIONES, human_size
from conversor import CONVERTIBLE, WORD_EXT, convert_to_pdf, convert_batch, scan_folder
from PySide6.QtCore import (QEvent, QThread, QItemSelectionModel, QPropertyAnimation, QVariantAnimation, QEasingCurve, QPoint, QElapsedTimer, Qt, QSize, QTimer, QRectF, QPointF, QByteArray, Signal, QMimeData,
                            QUrl, QRect, QSettings)
from PySide6.QtGui import (QAction, QColor, QFont, QIcon, QImage, QKeySequence, QPainter,
                           QPalette, QPen, QPixmap, QShortcut, QDrag, QLinearGradient,
                           QPainterPath, QPolygonF, QBrush)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QGraphicsOpacityEffect, QGraphicsDropShadowEffect, 
    QAbstractItemView, QApplication, QButtonGroup, QDialog, QDialogButtonBox, QFileDialog,
    QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMenu, QMessageBox, QPushButton, QRadioButton, QSlider, QSpinBox,
    QSplitter, QStackedWidget, QTabWidget, QToolBar, QToolButton, QVBoxLayout,
    QWidget, QScrollArea, QSizePolicy, QStyleFactory, QCheckBox, QComboBox, QDoubleSpinBox,
    QGridLayout, QTextEdit)

APP_NAME = "Olivia"
APP_VERSION = "2.4.1"
__autor__ = "Miguel Ángel Rincón León (MIGUEL CODE · @mianrile) · the empire"
__huella__ = "ᓚᘏᗢ Olivia · concepto, personaje y dirección: Miguel Rincón · the empire Labs · 2026"
COMPANY = "the empire"
COPYRIGHT = "© 2026 Miguel Rincón · the empire · código abierto (AGPL-3.0)"
FOOTER = "Olivia · complemento de Corto Suite  ·  un producto de the empire  ·  © 2026 · código abierto"
TAGLINE = "Tus páginas, en orden."

# Paleta: rosa pastel, lavanda y un toque dorado
# Paleta de Corto Suite: tinta sumi, papel washi, bermellón y oro; cerezo como acento.
THEMES = {
    "claro": dict(
        WASHI="#F4EFE7", SURFACE="#FBF9F5", PINK_PALE="#ECE6DC", INK="#1C191A", MUTED="#776E68",
        LINE="#E1D8CC", BORDER="#D3C8BB", HOVER="#ECE4D8", PINK="#9E2A3A", PINK_DARK="#7E1F2D",
        PINK_SOFT="#F0DEDA", RIBBON="#1C191A", RIBBON_TEXT="#F2ECE4", PRIMARY="#1C191A",
        PRIMARY_HOVER="#3A3336", GOLD="#B0863A", LAVENDER="#B0863A", LAVENDER_SOFT="#F3EAD7",
        VERMILION="#C2412D", DISABLED="#B9AFA7", PETAL="#E7B6BA", LEAD="#4A4245", SCROLL="#D6CBBE"),
    "oscuro": dict(
        WASHI="#141214", SURFACE="#1B181A", PINK_PALE="#0F0D0F", INK="#ECE5DB", MUTED="#9B908A",
        LINE="#2D282A", BORDER="#3B3437", HOVER="#272225", PINK="#C9485A", PINK_DARK="#E8828F",
        PINK_SOFT="#3A1F25", RIBBON="#0A090A", RIBBON_TEXT="#EDE6DD", PRIMARY="#9E2A3A",
        PRIMARY_HOVER="#B53547", GOLD="#C9A14A", LAVENDER="#C9A14A", LAVENDER_SOFT="#33291A",
        VERMILION="#D2523A", DISABLED="#5E555A", PETAL="#C98390", LEAD="#CFC6BC", SCROLL="#3C3538"),
}
THEME = "claro"
globals().update(THEMES[THEME])

RENDER_W = 280          # ancho al que se dibujan las miniaturas (px)
UNDO_LIMIT = 50
UNDO_MAX_BYTES = 400 * 1024 * 1024
MIME_PAGES = "application/x-olivia-pdf-pages"
TEMP_DIR = os.path.join(tempfile.gettempdir(), "OliviaPDF")

# ---------------------------------------------------------------------------
# Íconos de línea (SVG en código)
# ---------------------------------------------------------------------------
_ICON_PATHS = {
    "open":   '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "save":   '<path d="M5 3h11l4 4v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 1-2z"/><path d="M8 3v5h7V3"/><rect x="7" y="13" width="10" height="6" rx="1"/>',
    "undo":   '<path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
    "redo":   '<path d="m15 14 5-5-5-5"/><path d="M20 9H10a6 6 0 0 0 0 12h3"/>',
    "rotate": '<path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 3v6h-6"/>',
    "delete": '<path d="M4 7h16"/><path d="M10 11v6M14 11v6"/><path d="M6 7l1 13a2 2 0 0 0 2 1h6a2 2 0 0 0 2-1l1-13"/><path d="M9 7V4h6v3"/>',
    "export": '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/><path d="M12 11v7M9 15l3 3 3-3"/>',
    "insert": '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/><path d="M12 11v7M8.5 14.5h7"/>',
    "duplicate": '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M4 16V5a2 2 0 0 1 2-2h11"/>',
    "split":  '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>',
    "help":   '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14"/><circle cx="12" cy="17.5" r=".6" fill="currentColor"/>',
    "select": '<path d="M9 11l3 3 8-8"/><path d="M20 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h11"/>',
    "convert": '<path d="M4 4h6l2 2v6H4z"/><path d="M13 14h5l2 2v5h-7z"/><path d="M6 15v2a2 2 0 0 0 2 2h3M18 10V8a2 2 0 0 0-2-2h-2"/><path d="m9 17 2 2-2 2M16 4l-2 2 2 2"/>',
    "copy":   '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h2"/>',
    "cut":    '<circle cx="6" cy="18" r="2.6"/><circle cx="18" cy="18" r="2.6"/><path d="M7.8 16.2 18 4M16.2 16.2 6 4"/>',
    "paste":  '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1"/><rect x="9" y="2.5" width="6" height="3.5" rx="1"/><path d="M9 12h6M9 16h4"/>',
    "send":   '<path d="M4 6h9a3 3 0 0 1 3 3v9"/><path d="m12 14 4 4 4-4"/><rect x="3" y="3" width="6" height="7" rx="1"/>',
    "fit":    '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    "print":  '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="8" rx="2"/><path d="M7 14h10v7H7z"/><path d="M17.5 12h.01"/>',
    "moon":   '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "sun":    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "close":  '<path d="M6 6l12 12M18 6 6 18"/>',
    "sparkle": '<path d="M12 3c.6 4.2 1.8 5.4 6 6-4.2.6-5.4 1.8-6 6-.6-4.2-1.8-5.4-6-6 4.2-.6 5.4-1.8 6-6z" fill="currentColor"/>',
    # 2.1
    "check":  '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "scan":   '<path d="M4 15h16v4a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M6 15V5a1 1 0 0 1 1-1h8l3 3v8"/><path d="M2.5 12h19" stroke-dasharray="2 1.6"/>',
    "crop":   '<path d="M6 2v14a2 2 0 0 0 2 2h14"/><path d="M18 22V8a2 2 0 0 0-2-2H2"/>',
    "number": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M10 15.5h4M12 15.5V9l-1.6 1.2"/>',
    "header": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M7 6.5h10M7 17.5h10"/><path d="M8 10h8M8 13h5" opacity=".45"/>',
    "pen":    '<path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19z"/><path d="M14.5 6.5l3 3"/>',
    "lock":   '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/><path d="M12 14.5v2.5"/>',
    "merge":  '<path d="M4 4h6v6H4zM4 14h6v6H4z"/><path d="M10 7h3a2 2 0 0 1 2 2v2M10 17h3a2 2 0 0 0 2-2v-2"/><rect x="15" y="9" width="6" height="6" rx="1"/>',
    "compare": '<rect x="3" y="4" width="7.5" height="16" rx="1.5"/><rect x="13.5" y="4" width="7.5" height="16" rx="1.5"/><path d="M5.5 8h3M5.5 11h3M16 8h3M16 11h3"/><path d="M16 14.5h3" stroke-width="3" opacity=".5"/>',
    "compress": '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/><path d="M12 10v3M12 16v2M10.5 12.5 12 14l1.5-1.5"/>',
    "image":  '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="9.5" r="1.8"/><path d="m21 16-5-5-9 9"/>',
    "ocr":    '<path d="M3 7V4h3M18 4h3v3M21 17v3h-3M6 20H3v-3"/><path d="M7.5 15.5 10 8.5l2.5 7M8.3 13.3h3.4M14.5 8.5v7h1.7a1.8 1.8 0 0 0 0-3.6h-1.7 1.4a1.7 1.7 0 0 0 0-3.4z"/>',
    "form":   '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M7.5 8h9"/><rect x="7.5" y="11" width="9" height="3" rx=".6"/><path d="M7.5 17.5l1 1 2-2"/>',
    "sign":   '<path d="M3 17c2.5-1 3-6 5-6s1 5 3 5 2.5-4 4-4 1.5 3 3 3"/><path d="M3 21h18"/>',
    "meta":   '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/><path d="m9 13 6 6M15 13l-6 6"/>',
    "redact": '<rect x="3" y="9" width="18" height="6" rx="1" fill="currentColor"/><path d="M4 5h9M4 19h12"/>',
    "magazine": '<path d="M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5z"/><path d="M12 6.5v13"/><path d="M6 9h3M6 12h3M15 9h3M15 12h3" opacity=".5"/>',
    "archive": '<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9"/><path d="M10 13h4"/>',
    "hand":   '<path d="M5 3.5l13 6.5-5.5 1.5L10 17z"/>',
    "highlight": '<path d="m9 11-6 6v3h9l3-3"/><path d="m22 12-4.6 4.6a2 2 0 0 1-2.8 0l-5.2-5.2a2 2 0 0 1 0-2.8L14 4"/>',
    "underline": '<path d="M6 4v7a6 6 0 0 0 12 0V4"/><path d="M4 21h16"/>',
    "strike": '<path d="M16 6.5C15 5 13.6 4.5 12 4.5c-2.5 0-4 1.3-4 3s1.6 2.5 4 3"/><path d="M8 17.5c1 1.5 2.4 2 4 2 2.5 0 4-1.3 4-3 0-.9-.4-1.6-1.2-2.1"/><path d="M4 12h16"/>',
    "note":   '<path d="M4 4h16v11l-5 5H4z"/><path d="M15 20v-5h5"/>',
    "comment": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 9h8M8 12.5h5"/>',
    "rect":   '<rect x="4" y="5" width="16" height="14" rx="1.5"/>',
    "text":   '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
    "edittext": '<path d="M4 7V5h10v2M9 5v12M7 17h4"/><path d="M14 20l.6-2.4 5-5a1.4 1.4 0 0 1 2 2l-5 5z"/>',
}


def resource_path(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


# Iconografía ilustrada (assets/*.png) para las acciones principales
IMG_ICONS = {"help": "olivia_head"}


def asset_pixmap(name, s):
    img = QImage(resource_path("assets", name + ".png"))
    if img.isNull():
        return QPixmap()
    dpr = QApplication.instance().devicePixelRatio() if QApplication.instance() else 1.0
    pm = QPixmap.fromImage(img.scaled(int(s * dpr), int(s * dpr), Qt.KeepAspectRatio, Qt.SmoothTransformation))
    pm.setDevicePixelRatio(dpr)
    return pm
_IMG_CACHE = {}


def _img_icon(name):
    if name in _IMG_CACHE:
        return _IMG_CACHE[name]
    path = resource_path("assets", IMG_ICONS[name] + ".png")
    src = QImage(path)
    if src.isNull():
        _IMG_CACHE[name] = None
        return None
    icon = QIcon()
    for s in (24, 32, 48, 64, 96):
        icon.addPixmap(QPixmap.fromImage(src.scaled(s, s, Qt.KeepAspectRatio, Qt.SmoothTransformation)), QIcon.Normal)
        g = src.scaled(s, s, Qt.KeepAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_ARGB32)
        for y in range(g.height()):
            for x in range(g.width()):
                c = g.pixelColor(x, y)
                v = int(0.3 * c.red() + 0.59 * c.green() + 0.11 * c.blue())
                v = int(v * 0.4 + 255 * 0.6)
                g.setPixelColor(x, y, QColor(v, v, v, int(c.alpha() * 0.55)))
        icon.addPixmap(QPixmap.fromImage(g), QIcon.Disabled)
    _IMG_CACHE[name] = icon
    return icon


def make_icon(name, color=None, size=48, line=False):
    color = color or INK
    if not line and name in IMG_ICONS:
        ic = _img_icon(name)
        if ic is not None:
            return ic
    body = _ICON_PATHS[name]
    icon = QIcon()
    for c, mode in ((color, QIcon.Normal), (DISABLED, QIcon.Disabled)):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
               f'stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
               f'{body.replace("currentColor", c)}</svg>')
        r = QSvgRenderer(QByteArray(svg.encode()))
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        r.render(p)
        p.end()
        icon.addPixmap(pm, mode)
    return icon


def _star_path(cx, cy, r, angle=None):
    """Pétalo de sakura (forma de gota con muesca en la punta)."""
    import math
    a = math.radians(angle if angle is not None else ((cx * 7.3 + cy * 3.7) % 360))
    path = QPainterPath()
    path.moveTo(0, r)
    path.cubicTo(-r * 0.95, r * 0.35, -r * 0.7, -r * 0.8, -r * 0.18, -r)
    path.lineTo(0, -r * 0.72)
    path.lineTo(r * 0.18, -r)
    path.cubicTo(r * 0.7, -r * 0.8, r * 0.95, r * 0.35, 0, r)
    from PySide6.QtGui import QTransform
    tr = QTransform()
    tr.translate(cx, cy)
    tr.rotateRadians(a)
    return tr.map(path)


def draw_sakura(p, cx, cy, r, color=None, center=None, rot=0.0):
    """Flor de cerezo de cinco pétalos con muesca."""
    import math
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color or PETAL))
    for k in range(5):
        ang = rot + k * 72
        a = math.radians(ang - 90)
        p.drawPath(_star_path(cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55, r * 0.55, ang + 180))
    p.setBrush(QColor(center or VERMILION))
    p.drawEllipse(QPointF(cx, cy), r * 0.16, r * 0.16)
    p.restore()


def draw_branch(p, x, y, scale=1.0, flip=False, alpha=1.0):
    """Rama de cerezo a pincel (tinta) con algunas flores y botones."""
    p.save()
    p.translate(x, y)
    p.scale(-scale if flip else scale, scale)
    p.setOpacity(p.opacity() * alpha)
    ink = QColor(INK)
    ink.setAlpha(200)
    path = QPainterPath()
    path.moveTo(0, 0)
    path.cubicTo(60, 10, 110, 40, 170, 30)
    path.cubicTo(210, 24, 240, 50, 280, 46)
    p.setPen(QPen(ink, 7, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)
    twig = QPainterPath()
    twig.moveTo(110, 36)
    twig.cubicTo(130, 70, 150, 86, 180, 96)
    twig2 = QPainterPath()
    twig2.moveTo(200, 30)
    twig2.cubicTo(215, 5, 235, -8, 258, -12)
    p.setPen(QPen(ink, 4, Qt.SolidLine, Qt.RoundCap))
    p.drawPath(twig)
    p.drawPath(twig2)
    for (fx, fy, fr, rot) in ((172, 28, 20, 10), (184, 98, 15, 40), (258, -12, 14, 25), (286, 46, 12, 0),
                              (70, 16, 11, 55)):
        draw_sakura(p, fx, fy, fr, PETAL, VERMILION, rot)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(PINK))
    for (bx, by) in ((140, 58), (232, 40), (96, 30)):
        p.drawEllipse(QPointF(bx, by), 4.5, 5.5)
    p.restore()


def _star4_path(cx, cy, r):
    """Destello de cuatro puntas."""
    path = QPainterPath()
    k = r * 0.28
    path.moveTo(cx, cy - r)
    path.quadTo(cx + k, cy - k, cx + r, cy)
    path.quadTo(cx + k, cy + k, cx, cy + r)
    path.quadTo(cx - k, cy + k, cx - r, cy)
    path.quadTo(cx - k, cy - k, cx, cy - r)
    return path


def draw_logo(p, s):
    """Logo: cuadro redondeado rosa→lavanda, hoja blanca, luna creciente y destello dorados."""
    p.setRenderHint(QPainter.Antialiasing)
    k = s / 64.0
    g = QLinearGradient(0, 0, s, s)
    g.setColorAt(0, QColor("#F48FB9"))
    g.setColorAt(1, QColor("#A98BEB"))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawRoundedRect(QRectF(2 * k, 2 * k, 60 * k, 60 * k), 16 * k, 16 * k)
    # hoja
    p.setBrush(QColor("white"))
    page = QPainterPath()
    page.moveTo(18 * k, 12 * k)
    page.lineTo(38 * k, 12 * k)
    page.lineTo(48 * k, 22 * k)
    page.lineTo(48 * k, 52 * k)
    page.lineTo(18 * k, 52 * k)
    page.closeSubpath()
    p.drawPath(page)
    p.setBrush(QColor("#FBD3E6"))
    p.drawPolygon(QPolygonF([QPointF(38 * k, 12 * k), QPointF(48 * k, 22 * k), QPointF(38 * k, 22 * k)]))
    # luna creciente
    moon = QPainterPath()
    moon.addEllipse(QPointF(31 * k, 36 * k), 9 * k, 9 * k)
    cut = QPainterPath()
    cut.addEllipse(QPointF(35 * k, 32.5 * k), 7.8 * k, 7.8 * k)
    p.setBrush(QColor(GOLD))
    p.drawPath(moon.subtracted(cut))
    # destello
    p.setBrush(QColor(GOLD))
    p.drawPath(_star_path(42 * k, 42 * k, 4.6 * k))


_LOGO = None


def _logo_image():
    global _LOGO
    if _LOGO is None:
        _LOGO = QImage(resource_path("assets", "logo.png"))
    return _LOGO


def app_icon():
    img = _logo_image()
    if not img.isNull():
        icon = QIcon()
        for s in (16, 24, 32, 48, 64, 128, 256):
            icon.addPixmap(QPixmap.fromImage(img.scaled(s, s, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
        return icon
    return _app_icon_drawn()


def _app_icon_drawn():
    icon = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        pm = QPixmap(s, s)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        draw_logo(p, s)
        p.end()
        icon.addPixmap(pm)
    return icon


def logo_pixmap(s):
    img = _logo_image()
    if not img.isNull():
        dpr = QApplication.instance().devicePixelRatio() if QApplication.instance() else 1.0
        pm = QPixmap.fromImage(img.scaled(int(s * dpr), int(s * dpr), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        pm.setDevicePixelRatio(dpr)
        return pm
    pm = QPixmap(s, s)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_logo(p, s)
    p.end()
    return pm


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def parse_ranges(text, page_count):
    """'1-3, 7, 10-' -> índices (base 0) en el orden escrito, sin repetir."""
    text = text.strip()
    if not text:
        raise ValueError("Escribe las páginas, por ejemplo: 1-3, 7, 10-12")
    result, seen = [], set()
    for part in re.split(r"[,;\s]+", text):
        if not part:
            continue
        m = re.fullmatch(r"(\d*)\s*-\s*(\d*)", part)
        if m:
            a = int(m.group(1)) if m.group(1) else 1
            b = int(m.group(2)) if m.group(2) else page_count
        elif part.isdigit():
            a = b = int(part)
        else:
            raise ValueError(f"No entiendo «{part}». Usa números y guiones, por ejemplo: 1-3, 7")
        if a < 1 or b < 1 or a > page_count or b > page_count:
            raise ValueError(f"«{part}» está fuera del documento (tiene {page_count} páginas).")
        step = 1 if b >= a else -1
        for n in range(a, b + step, step):
            if n - 1 not in seen:
                seen.add(n - 1)
                result.append(n - 1)
    if not result:
        raise ValueError("No se reconoció ninguna página.")
    return result


def ranges_text(rows):
    """[0,1,2,6] -> '1-3, 7'"""
    rows = sorted(rows)
    out, i = [], 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and rows[j + 1] == rows[j] + 1:
            j += 1
        out.append(f"{rows[i] + 1}" if i == j else f"{rows[i] + 1}-{rows[j] + 1}")
        i = j + 1
    return ", ".join(out)


def safe_filename(name):
    name = re.sub(r'[\\/:*?"<>|]', "-", name).strip().strip(".")
    return name or "Documento"


def subset_doc(doc, rows):
    """Documento nuevo solo con esas páginas, en ese orden (rápido aun con documentos grandes)."""
    new = pymupdf.open()
    i = 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and rows[j + 1] == rows[j] + 1:
            j += 1
        new.insert_pdf(doc, from_page=rows[i], to_page=rows[j])
        i = j + 1
    return new


def save_doc(doc, path, **cifrado):
    """Guarda con la escritura de archivos de Python (maneja bien tildes y rutas de Windows)."""
    data = doc.tobytes(garbage=4, deflate=True, use_objstms=1, **cifrado)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    return data


def render_page(page, width, highlights=None):
    zoom = width / max(page.rect.width, 1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy()
    pm = QPixmap.fromImage(img)
    if highlights:
        p = QPainter(pm)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(201, 161, 74, 95))
        m = page.rotation_matrix * pymupdf.Matrix(zoom, zoom)
        for r in highlights:
            rr = pymupdf.Rect(r) * m
            p.drawRect(QRectF(rr.x0, rr.y0, rr.width, rr.height))
        p.end()
    return pm


def open_pdf_file(path, parent):
    """Abre un PDF desde memoria (así el archivo original no queda bloqueado)."""
    name = os.path.basename(path)
    with open(path, "rb") as f:
        data = f.read()
    doc = pymupdf.open(stream=data, filetype="pdf")
    if doc.needs_pass:
        while True:
            pwd, ok = QInputDialog.getText(parent, "PDF protegido",
                                           f"«{name}» tiene contraseña. Escríbela para abrirlo:",
                                           QLineEdit.Password)
            if not ok:
                return None
            if doc.authenticate(pwd):
                doc._olivia_pw = pwd
                break
            QMessageBox.warning(parent, "Contraseña incorrecta", "Esa contraseña no funcionó. Inténtalo de nuevo.")
    if doc.page_count == 0:
        raise ValueError("El archivo no tiene páginas.")
    return doc


def open_in_system(path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa
        elif sys.platform == "darwin":
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}" >/dev/null 2>&1 &')
    except Exception:
        pass


def show_folder_with_file(path):
    if sys.platform.startswith("win"):
        try:
            import subprocess
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            return
        except Exception:
            pass
    open_in_system(os.path.dirname(path))


def is_convertible(path):
    return os.path.splitext(path)[1].lower() in CONVERTIBLE


def is_supported_drop(mime):
    return mime.hasUrls() and any(u.isLocalFile() and (u.toLocalFile().lower().endswith(".pdf")
                                                      or is_convertible(u.toLocalFile())
                                                      or os.path.isdir(u.toLocalFile()))
                                  for u in mime.urls())


def is_pdf_url_drop(mime):
    return mime.hasUrls() and any(u.isLocalFile() and u.toLocalFile().lower().endswith(".pdf")
                                  for u in mime.urls())



# ---------------------------------------------------------------------------
# Animaciones (suaves, sin sonido)
# ---------------------------------------------------------------------------
_ANIMS = []


def _keep(anim):
    _ANIMS.append(anim)
    anim.finished.connect(lambda: _ANIMS.remove(anim) if anim in _ANIMS else None)
    return anim


def fade_in(widget, ms=340):
    """Aparición suave de un panel."""
    if widget is None:
        return
    eff = QGraphicsOpacityEffect(widget)
    eff.setOpacity(0.0)
    widget.setGraphicsEffect(eff)
    a = QPropertyAnimation(eff, b"opacity")
    a.setDuration(ms)
    a.setStartValue(0.0)
    a.setEndValue(1.0)
    a.setEasingCurve(QEasingCurve.OutCubic)
    a.finished.connect(lambda: widget.setGraphicsEffect(None))
    _keep(a).start()


def fade_window(win, ms=220):
    """Aparición suave de una ventana o diálogo."""
    try:
        win.setWindowOpacity(0.0)
        a = QPropertyAnimation(win, b"windowOpacity")
        a.setDuration(ms)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.OutCubic)
        _keep(a).start()
    except Exception:
        win.setWindowOpacity(1.0)


def ribbon(text):
    """Cinta negra con línea rosada para encabezar los diálogos (lenguaje de Corto Suite)."""
    w = QFrame()
    w.setObjectName("ribbon")
    lay = QHBoxLayout(w)
    lay.setContentsMargins(14, 0, 14, 0)
    w.setFixedHeight(34)
    lb = QLabel(text.upper())
    lb.setObjectName("ribbonText")
    lay.addWidget(lb)
    lay.addStretch()
    sm = QLabel("OLIVIA")
    sm.setObjectName("ribbonBrand")
    lay.addWidget(sm)
    return w


class FadeDialog(QDialog):
    def showEvent(self, e):
        super().showEvent(e)
        fade_window(self)


class SparkleBurst(QWidget):
    """Lluvia breve de destellos y una lunita que sube y se desvanece."""
    def __init__(self, parent, center):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setGeometry(parent.rect())
        self.center = QPointF(center)
        import math, random
        self._math = math
        rnd = random.Random()
        cols = [GOLD, PETAL, PINK, PETAL, GOLD, VERMILION]
        self.parts = []
        for i in range(18):
            ang = (i / 18.0) * 2 * math.pi + rnd.uniform(-0.18, 0.18)
            dist = rnd.uniform(60, 150)
            self.parts.append((ang, dist, rnd.uniform(4, 9), cols[i % len(cols)], rnd.uniform(0, 0.25)))
        self.duration = 1150.0
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)
        self.show()
        self.raise_()

    def _tick(self):
        if self.clock.elapsed() > self.duration:
            self.timer.stop()
            self.deleteLater()
            return
        self.update()

    def paintEvent(self, e):
        t = min(1.0, self.clock.elapsed() / self.duration)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        m = self._math
        for ang, dist, size, col, delay in self.parts:
            k = max(0.0, min(1.0, (t - delay) / (1 - delay)))
            if k <= 0:
                continue
            ease = 1 - (1 - k) ** 3
            x = self.center.x() + m.cos(ang) * dist * ease
            y = self.center.y() + m.sin(ang) * dist * ease - 30 * ease
            alpha = int(255 * (1 - k) ** 1.4)
            c = QColor(col)
            c.setAlpha(alpha)
            p.setBrush(c)
            r = size * (0.6 + 0.8 * m.sin(m.pi * min(1, k * 1.3)))
            p.drawPath(_star_path(x, y, max(1.5, r)))
        # luna creciente que sube
        k = t
        c = QColor(GOLD)
        c.setAlpha(int(230 * m.sin(m.pi * k)))
        p.setBrush(c)
        cx, cy = self.center.x(), self.center.y() - 20 - 50 * (1 - (1 - k) ** 2)
        moon = QPainterPath()
        moon.addEllipse(QPointF(cx, cy), 13, 13)
        cut = QPainterPath()
        cut.addEllipse(QPointF(cx + 6, cy - 5), 11, 11)
        p.drawPath(moon.subtracted(cut))
        p.end()


class ConvertWorker(QThread):
    progress = Signal(int, str)
    finished_all = Signal(list)

    def __init__(self, jobs, parent=None, copies=(), nivel=None):
        super().__init__(parent)
        self.jobs = jobs
        self.copies = list(copies)
        self.nivel = nivel

    def run(self):
        for src, dst in self.copies:
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
            except Exception:
                pass
        try:
            results = convert_batch(self.jobs, lambda n, src: self.progress.emit(n, os.path.basename(src)))
        except Exception as ex:
            results = [(src, out, None, str(ex)) for src, out in self.jobs]
        if self.nivel:
            ok = [r for r in results if not r[3]]
            for k, (src, out, how, err) in enumerate(ok):
                self.progress.emit(-(k + 1), f"{k + 1}/{len(ok)}")
                try:
                    with open(out, "rb") as f:
                        data = f.read()
                    small = compress_bytes(data, self.nivel)
                    if len(small) < len(data):
                        tmp = out + ".tmp"
                        with open(tmp, "wb") as f:
                            f.write(small)
                        os.replace(tmp, out)
                except Exception:
                    pass
        self.finished_all.emit(results)


class CompressWorker(QThread):
    progress = Signal(str)
    done = Signal(object)

    def __init__(self, data, parent=None, niveles=("alta", "equilibrado", "liviano")):
        super().__init__(parent)
        self.data = data
        self.niveles = niveles

    def run(self):
        res = {}
        for n in self.niveles:
            self.progress.emit(f"Calculando la versión «{NOMBRES[n]}»…")
            try:
                res[n] = compress_bytes(self.data, n)
            except Exception:
                res[n] = self.data
        self.done.emit(res)


class SizeOption(QFrame):
    clicked = Signal(str)

    def __init__(self, key, size, base, recommended=False):
        super().__init__()
        self.key = key
        self.setObjectName("sizeOption")
        self.setCursor(Qt.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        col = QVBoxLayout()
        col.setSpacing(2)
        t = QLabel(f"<b>{NOMBRES[key]}</b>" + (f"  <span style='color:{PINK_DARK}'>✦ recomendado</span>" if recommended else ""))
        d = QLabel(DESCRIPCIONES[key])
        d.setObjectName("muted")
        d.setWordWrap(True)
        col.addWidget(t)
        col.addWidget(d)
        lay.addLayout(col, 1)
        right = QVBoxLayout()
        right.setSpacing(0)
        sz = QLabel(human_size(size))
        sz.setObjectName("sizeBig")
        sz.setAlignment(Qt.AlignRight)
        pct = (1 - size / base) * 100 if base else 0
        dl = QLabel(f"{pct:.0f} % menos" if pct >= 1 else "casi igual")
        dl.setObjectName("muted")
        dl.setAlignment(Qt.AlignRight)
        right.addWidget(sz)
        right.addWidget(dl)
        lay.addLayout(right)
        self.set_selected(False)

    def set_selected(self, on):
        self.setProperty("selected", on)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, e):
        self.clicked.emit(self.key)


class SizeDialog(FadeDialog):
    """Muestra cuánto pesa cada versión y deja escoger."""
    def __init__(self, parent, results, base_size, source_size=None, heading="", source_label="Original"):
        super().__init__(parent)
        self.setWindowTitle("¿Qué tamaño prefieres?")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        lay.addWidget(ribbon("Tamaño del PDF"))
        top = QHBoxLayout()
        cat = QLabel()
        cat.setPixmap(asset_pixmap("olivia_head", 64))
        top.addWidget(cat)
        txt = QVBoxLayout()
        h = QLabel(f"<span style='font-size:13pt'><b>{heading or '¿Qué tamaño prefieres?'}</b></span>")
        h.setWordWrap(True)
        info = f"Sin optimizar pesaría <b>{human_size(base_size)}</b>."
        if source_size:
            info = f"{source_label}: <b>{human_size(source_size)}</b> · " + info
        i = QLabel(info + " Elige la versión que quieras guardar; el contenido es el mismo en las tres.")
        i.setWordWrap(True)
        i.setObjectName("muted")
        txt.addWidget(h)
        txt.addWidget(i)
        top.addLayout(txt, 1)
        lay.addLayout(top)
        sizes = {k: len(v) for k, v in results.items()}
        rec = "equilibrado"
        if sizes.get("alta", 0) <= sizes.get("equilibrado", 0) * 1.15:
            rec = "alta"   # casi no hay imágenes: la mejor calidad no cuesta peso
        self.choice = rec
        self.cards = {}
        for k in ("alta", "equilibrado", "liviano"):
            if k not in results:
                continue
            c = SizeOption(k, sizes[k], base_size, recommended=(k == rec))
            c.clicked.connect(self._pick)
            self.cards[k] = c
            lay.addWidget(c)
        if max(sizes.values()) <= min(sizes.values()) * 1.15:
            n = QLabel("Este documento casi no tiene imágenes, por eso las tres versiones pesan casi lo mismo.")
            n.setObjectName("muted")
            n.setWordWrap(True)
            lay.addWidget(n)
        bb = QDialogButtonBox()
        ok = bb.addButton("Guardar esta versión", QDialogButtonBox.AcceptRole)
        ok.setObjectName("primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self._pick(rec)

    def _pick(self, k):
        self.choice = k
        for key, c in self.cards.items():
            c.set_selected(key == k)


class PresetDialog(FadeDialog):
    """Para lotes: elegir el tamaño una vez para todos los archivos."""
    def __init__(self, parent, count):
        super().__init__(parent)
        self.setWindowTitle("Tamaño de los PDF")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Tamaño de los PDF"))
        h = QLabel(f"<b>¿Con qué tamaño guardo los {count} PDF?</b>")
        lay.addWidget(h)
        self.group = QButtonGroup(self)
        self.keys = ["alta", "equilibrado", "liviano"]
        for i, k in enumerate(self.keys):
            r = QRadioButton(f"{NOMBRES[k]}" + ("  (recomendado)" if k == "equilibrado" else "")
                             + f"\n{DESCRIPCIONES[k]}")
            self.group.addButton(r, i)
            lay.addWidget(r)
            if k == "equilibrado":
                r.setChecked(True)
        bb = QDialogButtonBox()
        ok = bb.addButton("Empezar", QDialogButtonBox.AcceptRole)
        ok.setObjectName("primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def nivel(self):
        return self.keys[max(0, self.group.checkedId())]


class BusyOverlay(QWidget):
    """Velo suave con un anillo de destellos girando mientras se trabaja."""
    sub = "El contenido no se modifica: solo se pasa a PDF"

    def __init__(self, parent, text):
        super().__init__(parent)
        self.text = text
        self.setGeometry(parent.rect())
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)
        self._alpha = 1.0
        self.show()
        self.raise_()
        fade_in(self, 260)

    def set_text(self, t):
        self.text = t
        self.update()

    def close_soft(self):
        an = QVariantAnimation(self)
        an.setDuration(260)
        an.setStartValue(1.0)
        an.setEndValue(0.0)
        an.valueChanged.connect(self._set_alpha)
        an.finished.connect(self.deleteLater)
        _keep(an).start()

    def _set_alpha(self, v):
        self._alpha = float(v)
        self.update()

    def mousePressEvent(self, e):
        e.accept()

    def paintEvent(self, e):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        a = self._alpha
        veil = QColor(WASHI)
        veil.setAlpha(int(215 * a))
        p.fillRect(self.rect(), veil)
        cx, cy = self.width() / 2, self.height() / 2 - 20
        card = QRectF(cx - 220, cy - 120, 440, 236)
        p.setPen(QPen(QColor(LINE), 1))
        p.setBrush(QColor(SURFACE))
        p.drawRoundedRect(card, 22, 22)
        t = self.clock.elapsed() / 1000.0
        p.setPen(Qt.NoPen)
        cols = [PETAL, GOLD, PINK]
        ccx, ccy = cx, cy - 36
        for i in range(10):
            ang = t * 1.8 + i * (2 * math.pi / 10)
            k = 0.5 + 0.5 * math.sin(t * 4 + i)
            c = QColor(cols[i % 3])
            c.setAlpha(int((110 + 145 * k) * a))
            p.setBrush(c)
            p.drawPath(_star_path(ccx + math.cos(ang) * 62, ccy + math.sin(ang) * 46, 3.5 + 4 * k))
        if not hasattr(self, "_cat"):
            self._cat = asset_pixmap("olivia_head", 84)
        bob = 5 * math.sin(t * 3.2)
        p.setOpacity(a)
        p.drawPixmap(QPointF(ccx - 42, ccy - 42 + bob), self._cat)
        p.setOpacity(1.0)
        cy = cy + 6
        p.setPen(QColor(INK))
        f = QFont(self.font())
        f.setPointSize(11)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(card.left() + 16, cy + 30, card.width() - 32, 26), Qt.AlignCenter | Qt.TextSingleLine,
                   p.fontMetrics().elidedText(self.text, Qt.ElideMiddle, int(card.width() - 32)))
        f.setBold(False)
        f.setPointSize(9)
        p.setFont(f)
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(card.left() + 16, cy + 56, card.width() - 32, 22), Qt.AlignCenter, self.sub)
        p.end()


class DropOverlay(QWidget):
    """Zona para soltar archivos: aparece al arrastrar desde el Explorador."""
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setAcceptDrops(True)
        self.cards = []
        self.hover = -1
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.hide()

    def appear(self, mime):
        urls = [u.toLocalFile() for u in mime.urls() if u.isLocalFile()]
        self.folders = [p for p in urls if os.path.isdir(p)]
        self.files = [p for p in urls if not os.path.isdir(p) and (p.lower().endswith(".pdf") or is_convertible(p))]
        t = self.main.cur
        n_files = len(self.files)
        if self.folders:
            self.cards = [("folder", "Convertir la carpeta a PDF",
                           "Word y Excel pasan a PDF con los mismos nombres y subcarpetas")]
        elif t is not None:
            sel = t.selected_rows()
            where = f"después de la página {sel[-1] + 1}" if sel else "al final"
            self.cards = [("add", f"Agregar a «{t.name}»", f"Sus páginas se ponen {where}"),
                          ("open", "Abrir aparte", "En una pestaña nueva (Word y Excel se convierten a PDF)")]
        else:
            only_office = n_files and all(is_convertible(p) for p in self.files)
            self.cards = [("open", "Convertir a PDF" if only_office else "Abrir",
                           "Suelta aquí" + (" — se guarda como PDF sin cambiar el contenido" if only_office else ""))]
        self.hover = -1
        self.setGeometry(self.main.rect())
        if not self.isVisible():
            self.show()
            fade_in(self, 220)
        self.raise_()
        self.timer.start(30)

    def _card_rects(self):
        n = len(self.cards)
        w = min(340, (self.width() - 80 - 30 * (n - 1)) / max(n, 1))
        h = 190
        total = n * w + (n - 1) * 30
        x0 = (self.width() - total) / 2
        y = self.height() / 2 - h / 2
        return [QRectF(x0 + i * (w + 30), y, w, h) for i in range(n)]

    def _at(self, pos):
        for i, r in enumerate(self._card_rects()):
            if r.adjusted(-15, -15, 15, 15).contains(QPointF(pos)):
                return i
        return 0 if len(self.cards) == 1 else -1

    def dragEnterEvent(self, e):
        e.setDropAction(Qt.CopyAction)
        e.accept()

    def dragMoveEvent(self, e):
        self.hover = self._at(e.position().toPoint())
        if self.hover >= 0:
            e.setDropAction(Qt.CopyAction)
            e.accept()
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self.vanish()

    def dropEvent(self, e):
        idx = self._at(e.position().toPoint())
        e.setDropAction(Qt.CopyAction)
        e.accept()
        kind = self.cards[idx][0] if idx >= 0 else None
        folders, files = list(self.folders), list(self.files)
        self.vanish()
        if kind == "folder":
            QTimer.singleShot(0, lambda: self.main.convert_folders(folders))
            if files:
                QTimer.singleShot(0, lambda: self.main.open_paths(files))
        elif kind == "add":
            QTimer.singleShot(0, lambda: self.main.add_to_current(files))
        elif kind == "open":
            QTimer.singleShot(0, lambda: self.main.open_paths(files))

    def vanish(self):
        self.timer.stop()
        self.hide()

    def paintEvent(self, e):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(255, 240, 247, 225))
        t = self.clock.elapsed() / 1000.0
        p.setPen(Qt.NoPen)
        for k, (fx, fy, r, c) in enumerate(((0.15, 0.2, 10, GOLD), (0.85, 0.25, 13, LAVENDER),
                                           (0.2, 0.8, 12, PINK), (0.82, 0.78, 9, GOLD))):
            col = QColor(c)
            col.setAlpha(int(90 + 120 * (0.5 + 0.5 * math.sin(t * 2 + k))))
            p.setBrush(col)
            p.drawPath(_star_path(self.width() * fx, self.height() * fy, r))
        f = QFont(self.font())
        for i, (rect, (kind, title, sub)) in enumerate(zip(self._card_rects(), self.cards)):
            on = i == self.hover
            r = rect.adjusted(-6, -6, 6, 6) if on else rect
            p.setPen(QPen(QColor(PINK if on else "#F0B8D2"), 3 if on else 2, Qt.SolidLine if on else Qt.DashLine))
            p.setBrush(QColor(PINK_SOFT if on else "#FFFFFF"))
            p.drawRoundedRect(r, 24, 24)
            icon = {"add": "insert", "open": "open", "folder": "convert"}[kind]
            p.drawPixmap(int(r.center().x() - 22), int(r.top() + 30),
                         make_icon(icon, PINK_DARK, 88).pixmap(44, 44))
            f.setPointSize(13)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor(INK))
            p.drawText(QRectF(r.left() + 14, r.top() + 88, r.width() - 28, 30), Qt.AlignCenter,
                       p.fontMetrics().elidedText(title, Qt.ElideMiddle, int(r.width() - 28)))
            f.setPointSize(9.5)
            f.setBold(False)
            p.setFont(f)
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(r.left() + 18, r.top() + 120, r.width() - 36, 56),
                       Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, sub)
        p.end()


class Toast(QFrame):
    """Aviso elegante que sube desde abajo y se retira solo."""
    def __init__(self, parent, html, actions=()):
        super().__init__(parent)
        self.setObjectName("toast")
        sh = QGraphicsDropShadowEffect(self)
        sh.setBlurRadius(28)
        sh.setOffset(0, 6)
        sh.setColor(QColor(0, 0, 0, 60))
        self.setGraphicsEffect(sh)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 10, 10)
        lay.setSpacing(10)
        lg = QLabel()
        bro = asset_pixmap("hanko", 34)
        lg.setPixmap(bro if not bro.isNull() else logo_pixmap(34))
        txt = QLabel(html)
        txt.setTextFormat(Qt.RichText)
        lay.addWidget(lg)
        lay.addWidget(txt, 1)
        for label, fn in actions:
            b = QPushButton(label)
            b.setObjectName("soft")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(fn)
            b.clicked.connect(self.dismiss)
            lay.addWidget(b)
        x = QToolButton()
        x.setIcon(make_icon("close", MUTED))
        x.setAutoRaise(True)
        x.clicked.connect(self.dismiss)
        lay.addWidget(x)
        self.adjustSize()
        self.setFixedWidth(min(max(self.sizeHint().width(), 420), parent.width() - 40))
        self.adjustSize()
        self._final = QPoint((parent.width() - self.width()) // 2, parent.height() - self.height() - 112)
        self.move(self._final.x(), parent.height())
        self.show()
        self.raise_()
        self._slide(self.pos(), self._final, 420, QEasingCurve.OutBack)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.dismiss)
        self._hide_timer.start(9000)

    def _slide(self, a, b, ms, curve, then=None):
        an = QPropertyAnimation(self, b"pos")
        an.setDuration(ms)
        an.setStartValue(a)
        an.setEndValue(b)
        an.setEasingCurve(curve)
        if then:
            an.finished.connect(then)
        _keep(an).start()

    def enterEvent(self, e):
        self._hide_timer.stop()

    def leaveEvent(self, e):
        self._hide_timer.start(4000)

    def dismiss(self):
        if getattr(self, "_leaving", False):
            return
        self._leaving = True
        self._slide(self.pos(), QPoint(self.x(), self.parentWidget().height() + 10), 320,
                    QEasingCurve.InCubic, self.deleteLater)

# ---------------------------------------------------------------------------
# Lista de miniaturas
# ---------------------------------------------------------------------------
class ThumbList(QListWidget):
    filesDropped = Signal(list, int)     # archivos PDF soltados + posición
    moveRequested = Signal(list, int)    # filas seleccionadas, posición de inserción

    def __init__(self, tab):
        super().__init__()
        self.tab = tab
        self._drop_target = None
        self.setViewMode(QListWidget.IconMode)
        self.setFlow(QListWidget.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListWidget.Adjust)
        self.setMovement(QListWidget.Snap)
        self.setSpacing(12)
        self.setUniformItemSizes(True)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(False)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.verticalScrollBar().setSingleStep(24)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.setMouseTracking(True)
        self._hover_row = -1
        self._hover_pos = None
        self._hover_timer = QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.timeout.connect(self._show_hover)
        self._hover = None
        self.verticalScrollBar().valueChanged.connect(lambda _: self.hide_hover())

    # --- vista previa al pasar el mouse
    def mouseMoveEvent(self, e):
        super().mouseMoveEvent(e)
        if e.buttons():
            self.hide_hover()
            return
        item = self.itemAt(e.position().toPoint())
        row = self.row(item) if item else -1
        if row != self._hover_row:
            self.hide_hover()
            self._hover_row = row
            if row >= 0:
                self._hover_pos = e.globalPosition().toPoint()
                self._hover_timer.start(550)
        elif row >= 0 and not (self._hover and self._hover.isVisible()):
            self._hover_pos = e.globalPosition().toPoint()

    def _show_hover(self):
        if self._hover_row < 0 or self._hover_row >= self.tab.doc.page_count:
            return
        if self._hover is None:
            self._hover = HoverPreview()
        self._hover.show_for(self.tab.doc[self._hover_row], self._hover_pos, self.tab.hits.get(self._hover_row))

    def hide_hover(self):
        self._hover_timer.stop()
        self._hover_row = -1
        if self._hover is not None:
            self._hover.hide()

    def leaveEvent(self, e):
        self.hide_hover()
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        self.hide_hover()
        super().mousePressEvent(e)

    # --- arrastrar páginas (dentro: reordenar; fuera: crea un PDF en el Explorador)
    def startDrag(self, actions):
        self.hide_hover()
        rows = sorted(self.row(i) for i in self.selectedItems())
        if not rows:
            return
        mime = QMimeData()
        mime.setData(MIME_PAGES, ",".join(map(str, rows)).encode())
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(self._drag_pixmap(rows))
        drag.exec(Qt.MoveAction, Qt.MoveAction)
        self._set_target(None)

    def _drag_pixmap(self, rows):
        base = self.item(rows[0]).icon().pixmap(QSize(90, 117))
        pm = QPixmap(base.width() + 16, base.height() + 16)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        if len(rows) > 1:
            p.setPen(QPen(QColor(LINE), 1))
            p.setBrush(QColor("white"))
            p.drawRect(QRectF(10, 10, base.width(), base.height()))
        p.drawPixmap(4, 4, base)
        p.setPen(QPen(QColor(PINK), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(4, 4, base.width(), base.height()))
        r = QRectF(pm.width() - 34, 0, 34, 24)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(PINK))
        p.drawRoundedRect(r, 12, 12)
        p.setPen(QColor("white"))
        f = QFont()
        f.setBold(True)
        f.setPixelSize(13)
        p.setFont(f)
        p.drawText(r, Qt.AlignCenter, str(len(rows)))
        p.end()
        return pm

    def _target_index(self, pos):
        item = self.itemAt(pos)
        if item is None:
            # después de la última miniatura si estamos por debajo / a la derecha
            return self.count()
        rect = self.visualItemRect(item)
        return self.row(item) + (1 if pos.x() > rect.center().x() else 0)

    def _set_target(self, idx):
        if idx != self._drop_target:
            self._drop_target = idx
            self.viewport().update()

    def dragEnterEvent(self, e):
        if e.source() is self:
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if e.source() is self:
            self._set_target(self._target_index(e.position().toPoint()))
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self._set_target(None)

    def dropEvent(self, e):
        target = self._target_index(e.position().toPoint())
        self._set_target(None)
        if e.source() is self:
            rows = sorted(self.row(i) for i in self.selectedItems())
            e.setDropAction(Qt.IgnoreAction)
            e.accept()
            if rows:
                self.moveRequested.emit(rows, target)
            return
        if e.source() is None and is_pdf_url_drop(e.mimeData()):
            urls = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
            paths = [p for p in urls if p.lower().endswith(".pdf")]
            others = [p for p in urls if is_convertible(p)]
            e.acceptProposedAction()
            if paths:
                self.filesDropped.emit(paths, target)
            if others:
                QTimer.singleShot(0, lambda: self.tab.main.convert_files(others))
            return
        e.ignore()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self._drop_target is None or self.count() == 0:
            return
        idx = self._drop_target
        if idx < self.count():
            r = self.visualItemRect(self.item(idx))
            x = r.left() - 7
        else:
            r = self.visualItemRect(self.item(self.count() - 1))
            x = r.right() + 7
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(PINK))
        p.drawRoundedRect(QRectF(x - 2, r.top() + 6, 5, r.height() - 12), 2.5, 2.5)
        p.drawPath(_star_path(x + 0.5, r.top() + 4, 7))
        p.end()


# ---------------------------------------------------------------------------
# Zona "suelta aquí para crear un PDF"
# ---------------------------------------------------------------------------
class ExportZone(QFrame):
    pagesDropped = Signal()
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("exportZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Arrastra páginas hasta aquí, o selecciónalas y haz clic, para guardarlas como un PDF aparte")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        ic = QLabel()
        ic.setPixmap(make_icon("export", PINK, 48).pixmap(24, 24))
        self.text = QLabel()
        self.text.setObjectName("exportText")
        self.text.setWordWrap(True)
        self.text.setAlignment(Qt.AlignCenter)
        lay.addWidget(ic)
        lay.addSpacing(4)
        lay.addWidget(self.text, 1)
        self.set_hover(False)

    def set_hover(self, on):
        self.setProperty("hover", on)
        self.text.setText("Suéltalas aquí para crear tu PDF ✦" if on else
                          "Arrastra páginas aquí para crear un PDF propio")
        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, e):
        if isinstance(e.source(), ThumbList):
            e.setDropAction(Qt.CopyAction)
            e.accept()
            self.set_hover(True)
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if isinstance(e.source(), ThumbList):
            e.setDropAction(Qt.CopyAction)
            e.accept()

    def dragLeaveEvent(self, e):
        self.set_hover(False)

    def dropEvent(self, e):
        self.set_hover(False)
        e.setDropAction(Qt.CopyAction)
        e.accept()
        QTimer.singleShot(0, self.pagesDropped.emit)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()



# ---------------------------------------------------------------------------
# Página en grande (al lado de las miniaturas)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Olivia 2.1 — herramientas nuevas (páginas, documentos, conversión, edición, seguridad, PDF/A)
# ---------------------------------------------------------------------------
class TareaWorker(QThread):
    """Trabajo largo en segundo plano sobre una copia del documento (nunca sobre el que se ve)."""
    progress = Signal(str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self.fn = fn

    def run(self):
        try:
            self.done.emit(self.fn(lambda t: self.progress.emit(str(t))))
        except Exception as ex:  # se muestra en la interfaz
            self.failed.emit(str(ex) or ex.__class__.__name__)


def run_task(main, text, fn, on_done, on_fail=None):
    """Muestra a Olivia trabajando mientras corre `fn(progreso)` en otro hilo."""
    if getattr(main, "_task", None) is not None:
        main.flash("Espera a que termine lo que está en curso.", error=True)
        return
    busy = BusyOverlay(main, text)
    busy.sub = "Todo pasa en este equipo."
    w = TareaWorker(fn, main)
    main._task = w
    w.progress.connect(busy.set_text)

    def fin(res):
        w.wait()
        main._task = None
        busy.close_soft()
        on_done(res)

    def mal(msg):
        w.wait()
        main._task = None
        busy.close_soft()
        if on_fail:
            on_fail(msg)
        else:
            QMessageBox.warning(main, "No se pudo terminar", msg)
    w.done.connect(fin)
    w.failed.connect(mal)
    w.start()
    return w


def _dlg(parent, title, band=None, width=520):
    d = FadeDialog(parent)
    d.setWindowTitle(title)
    d.setMinimumWidth(width)
    lay = QVBoxLayout(d)
    lay.setSpacing(8)
    lay.addWidget(ribbon(band or title))
    return d, lay


def _botones(d, lay, ok_text, cancel="Cancelar"):
    bb = QDialogButtonBox()
    ok = bb.addButton(ok_text, QDialogButtonBox.AcceptRole)
    ok.setObjectName("primary")
    if cancel:
        bb.addButton(cancel, QDialogButtonBox.RejectRole)
    bb.accepted.connect(d.accept)
    bb.rejected.connect(d.reject)
    lay.addWidget(bb)
    return ok


def _nota(text):
    lb = QLabel(text)
    lb.setObjectName("muted")
    lb.setWordWrap(True)
    return lb


def _alcance(lay, tab, label="Aplicar a"):
    """Selector «todas / seleccionadas». Devuelve una función que da las filas elegidas."""
    sel = tab.selected_rows()
    row = QHBoxLayout()
    row.addWidget(QLabel(label + ":"))
    r_all = QRadioButton(f"Todas las páginas ({tab.doc.page_count})")
    r_sel = QRadioButton(f"Solo las seleccionadas ({len(sel)})")
    r_sel.setEnabled(bool(sel))
    (r_sel if len(sel) > 1 else r_all).setChecked(True)
    g = QButtonGroup(lay.parentWidget() if lay.parentWidget() else None)
    g.addButton(r_all)
    g.addButton(r_sel)
    row.addWidget(r_all)
    row.addWidget(r_sel)
    row.addStretch()
    lay.addLayout(row)
    lay._grupo_alcance = g  # que no se lo lleve el recolector
    return lambda: (sel if r_sel.isChecked() and sel else list(range(tab.doc.page_count)))


class MiniPreview(QLabel):
    """Vista previa de una página con un cambio aplicado sobre una copia."""
    def __init__(self, w=260, h=330):
        super().__init__()
        self.setFixedSize(w, h)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName("miniPreview")

    def show_doc_page(self, doc, i=0, rects=()):
        page = doc[i]
        pr = page.rect
        z = min((self.width() - 16) / max(pr.width, 1), (self.height() - 16) / max(pr.height, 1))
        dpr = self.devicePixelRatioF()
        pix = page.get_pixmap(matrix=pymupdf.Matrix(z * dpr, z * dpr), alpha=False)
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy()
        pm = QPixmap.fromImage(img)
        if rects:
            p = QPainter(pm)
            p.setPen(QPen(QColor(PINK), 2 * dpr, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            for r in rects:
                v = pymupdf.Rect(r) * page.rotation_matrix
                v.normalize()
                p.drawRect(QRectF(v.x0 * z * dpr, v.y0 * z * dpr, v.width * z * dpr, v.height * z * dpr))
            p.end()
        pm.setDevicePixelRatio(dpr)
        self.setPixmap(pm)


def _copia_pagina(doc, i):
    d = pymupdf.open()
    d.insert_pdf(doc, from_page=i, to_page=i)
    return d


# ------------------------------------------------------------------ 1. páginas
class RecortarDialog(FadeDialog):
    def __init__(self, tab):
        super().__init__(tab.main)
        self.tab = tab
        self.setWindowTitle("Recortar márgenes")
        outer = QHBoxLayout(self)
        left = QVBoxLayout()
        outer.addLayout(left, 1)
        left.addWidget(ribbon("Recortar márgenes"))
        left.addWidget(_nota("Recorta lo que se ve de cada página. No se borra nada del contenido: "
                             "si te arrepientes, Deshacer (Ctrl+Z)."))
        self.r_auto = QRadioButton("Ajustar al contenido (quita los bordes en blanco)")
        self.r_man = QRadioButton("Quitar márgenes fijos")
        self.r_auto.setChecked(True)
        g = QButtonGroup(self)
        g.addButton(self.r_auto)
        g.addButton(self.r_man)
        left.addWidget(self.r_auto)
        h = QHBoxLayout()
        h.addSpacing(26)
        h.addWidget(QLabel("Dejar un borde de"))
        self.holgura = QDoubleSpinBox()
        self.holgura.setRange(0, 50)
        self.holgura.setValue(5)
        self.holgura.setSuffix(" mm")
        h.addWidget(self.holgura)
        h.addStretch()
        left.addLayout(h)
        left.addWidget(self.r_man)
        grid = QGridLayout()
        grid.setContentsMargins(26, 0, 0, 0)
        self.m = []
        for k, nombre in enumerate(("Izquierda", "Arriba", "Derecha", "Abajo")):
            s = QDoubleSpinBox()
            s.setRange(0, 200)
            s.setValue(10)
            s.setSuffix(" mm")
            grid.addWidget(QLabel(nombre), k // 2, (k % 2) * 2)
            grid.addWidget(s, k // 2, (k % 2) * 2 + 1)
            s.valueChanged.connect(lambda _: (self.r_man.setChecked(True), self.refresh()))
            self.m.append(s)
        left.addLayout(grid)
        self.filas = _alcance(left, tab)
        left.addStretch()
        _botones(self, left, "Recortar")
        self.prev = MiniPreview()
        outer.addWidget(self.prev)
        self.holgura.valueChanged.connect(lambda _: (self.r_auto.setChecked(True), self.refresh()))
        g.buttonClicked.connect(lambda _: self.refresh())
        self.refresh()

    def opciones(self):
        return dict(modo="auto" if self.r_auto.isChecked() else "manual",
                    margenes_mm=tuple(s.value() for s in self.m), holgura_mm=self.holgura.value())

    def refresh(self):
        row = max(0, self.tab.viewer.row)
        d = _copia_pagina(self.tab.doc, row)
        antes = pymupdf.Rect(d[0].rect)
        try:
            herramientas.recortar(d, [0], **self.opciones())
        except ValueError:
            pass
        # se muestra la página entera con el recorte marcado
        full = _copia_pagina(self.tab.doc, row)
        r = herramientas.a_pagina(full[0], pymupdf.Rect(0, 0, antes.width, antes.height))
        crop = d[0].cropbox
        base = full[0].cropbox_position
        marca = pymupdf.Rect(crop.x0 - base.x, crop.y0 - base.y, crop.x1 - base.x, crop.y1 - base.y)
        self.prev.show_doc_page(full, 0, [marca] if marca != r else [])


class EstamparDialog(FadeDialog):
    """Numerar páginas o poner encabezado y pie de página (mismo motor)."""
    FORMATOS = [("1", "{n}"), ("Página 1", "Página {n}"), ("Página 1 de 10", "Página {n} de {total}"),
                ("1 / 10", "{n} / {total}"), ("– 1 –", "– {n} –")]

    def __init__(self, tab, modo="numerar"):
        super().__init__(tab.main)
        self.tab = tab
        self.modo = modo
        titulo = "Numerar páginas" if modo == "numerar" else "Encabezado y pie de página"
        self.setWindowTitle(titulo)
        outer = QHBoxLayout(self)
        left = QVBoxLayout()
        outer.addLayout(left, 1)
        left.addWidget(ribbon(titulo))
        self._tick = QTimer(self)
        self._tick.setSingleShot(True)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        if modo == "numerar":
            self.pos = QComboBox()
            for k, v in herramientas.NOMBRE_POS.items():
                self.pos.addItem(v, k)
            self.pos.setCurrentIndex(list(herramientas.NOMBRE_POS).index("id"))
            self.fmt = QComboBox()
            for k, v in self.FORMATOS:
                self.fmt.addItem(k, v)
            self.fmt.setCurrentIndex(2)
            grid.addWidget(QLabel("Dónde"), 0, 0)
            grid.addWidget(self.pos, 0, 1)
            grid.addWidget(QLabel("Cómo"), 1, 0)
            grid.addWidget(self.fmt, 1, 1)
            self.inicio = QSpinBox()
            self.inicio.setRange(0, 99999)
            self.inicio.setValue(1)
            grid.addWidget(QLabel("Empezar en"), 2, 0)
            grid.addWidget(self.inicio, 2, 1)
            for w in (self.pos, self.fmt):
                w.currentIndexChanged.connect(lambda _: self.refresh())
            self.inicio.valueChanged.connect(lambda _: self.refresh())
        else:
            self.campos = {}
            grid.addWidget(QLabel("<b>Izquierda</b>"), 0, 1)
            grid.addWidget(QLabel("<b>Centro</b>"), 0, 2)
            grid.addWidget(QLabel("<b>Derecha</b>"), 0, 3)
            for fila, (nombre, pref) in enumerate((("Encabezado", "s"), ("Pie", "i")), start=1):
                grid.addWidget(QLabel(nombre), fila, 0)
                for col, suf in enumerate("icd", start=1):
                    e = QLineEdit()
                    e.setMinimumWidth(170)
                    e.textChanged.connect(lambda _: self._tick.start(250))
                    grid.addWidget(e, fila, col)
                    self.campos[pref + suf] = e
            self.campos["sc"].setText("{archivo}")
            self.campos["id"].setText("Página {n} de {total}")
            self.inicio = QSpinBox()
            self.inicio.setRange(0, 99999)
            self.inicio.setValue(1)
            grid.addWidget(QLabel("Primer número"), 3, 0)
            grid.addWidget(self.inicio, 3, 1)
            self.inicio.valueChanged.connect(lambda _: self.refresh())
        left.addLayout(grid)
        if modo != "numerar":
            chips = QHBoxLayout()
            chips.addWidget(QLabel("Insertar:"))
            for etiqueta, cod in (("Nº de página", "{n}"), ("Total", "{total}"), ("Fecha", "{fecha}"),
                                  ("Nombre del archivo", "{archivo}")):
                b = QPushButton(etiqueta)
                b.setObjectName("link")
                b.setCursor(Qt.PointingHandCursor)
                b.clicked.connect(lambda _=False, c=cod: self._insertar(c))
                chips.addWidget(b)
            chips.addStretch()
            left.addLayout(chips)
        estilo = QGridLayout()
        self.fuente = QComboBox()
        for k, v in (("Sans (Helvetica)", "sans"), ("Serif (Times)", "serif"), ("Zen Kaku (suite)", "suite")):
            self.fuente.addItem(k, v)
        self.tam = QDoubleSpinBox()
        self.tam.setRange(5, 36)
        self.tam.setValue(10)
        self.tam.setSuffix(" pt")
        self.margen = QDoubleSpinBox()
        self.margen.setRange(2, 60)
        self.margen.setValue(10)
        self.margen.setSuffix(" mm")
        self.color = QComboBox()
        for k, v in (("Tinta", "#1C191A"), ("Gris", "#6E6762"), ("Cerezo", "#9E2A3A"), ("Azul", "#1F4E8C")):
            self.color.addItem(k, v)
        estilo.addWidget(QLabel("Letra"), 0, 0)
        estilo.addWidget(self.fuente, 0, 1)
        estilo.addWidget(QLabel("Tamaño"), 0, 2)
        estilo.addWidget(self.tam, 0, 3)
        estilo.addWidget(QLabel("Distancia al borde"), 1, 0)
        estilo.addWidget(self.margen, 1, 1)
        estilo.addWidget(QLabel("Color"), 1, 2)
        estilo.addWidget(self.color, 1, 3)
        left.addLayout(estilo)
        self.omitir = QCheckBox("Sin número en la primera página (portada)")
        left.addWidget(self.omitir)
        self.filas = _alcance(left, tab)
        left.addStretch()
        _botones(self, left, "Aplicar")
        self.prev = MiniPreview()
        outer.addWidget(self.prev)
        self._tick.timeout.connect(self.refresh)
        for w in (self.fuente, self.color):
            w.currentIndexChanged.connect(lambda _: self.refresh())
        for w in (self.tam, self.margen):
            w.valueChanged.connect(lambda _: self._tick.start(150))
        self.omitir.toggled.connect(lambda _: self.refresh())
        self.refresh()

    def _insertar(self, cod):
        w = QApplication.focusWidget()
        if not isinstance(w, QLineEdit) or w not in self.campos.values():
            w = self.campos["ic"]
        w.insert(cod)
        w.setFocus()

    def textos(self):
        if self.modo == "numerar":
            return {self.pos.currentData(): self.fmt.currentData()}
        return {k: e.text() for k, e in self.campos.items() if e.text().strip()}

    def opciones(self):
        return dict(textos=self.textos(), fuente=self.fuente.currentData(), tam=self.tam.value(),
                    color=self.color.currentData(), margen_mm=self.margen.value(), inicio=self.inicio.value(),
                    omitir_primera=self.omitir.isChecked(), archivo=self.tab.base_name())

    def refresh(self):
        row = max(0, self.tab.viewer.row)
        d = _copia_pagina(self.tab.doc, row)
        o = self.opciones()
        o["inicio"] = o["inicio"] + row
        o["omitir_primera"] = False
        try:
            herramientas.estampar(d, [0], **o)
        except Exception:
            pass
        self.prev.show_doc_page(d, 0)


# ------------------------------------------------------------------ 2. entre documentos
class UnirDialog(FadeDialog):
    def __init__(self, main, carpeta):
        super().__init__(main)
        self.main = main
        self.carpeta = carpeta
        self.setWindowTitle("Unir una carpeta en un solo PDF")
        self.resize(620, 620)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Unir carpeta en un solo PDF"))
        lay.addWidget(QLabel(f"Carpeta: <b>{carpeta}</b>"))
        opts = QHBoxLayout()
        self.sub = QCheckBox("Incluir subcarpetas")
        self.sub.setChecked(True)
        self.office = QCheckBox("Incluir Word y Excel (se convierten)")
        self.office.setChecked(True)
        self.marc = QCheckBox("Un marcador por archivo")
        self.marc.setChecked(True)
        for c in (self.sub, self.office, self.marc):
            opts.addWidget(c)
        opts.addStretch()
        lay.addLayout(opts)
        lay.addWidget(_nota("Este es el orden en que quedarán. Arrástralos para cambiarlo, o quita la marca "
                            "a los que no quieras."))
        self.lista = QListWidget()
        self.lista.setObjectName("results")
        self.lista.setDragDropMode(QAbstractItemView.InternalMove)
        lay.addWidget(self.lista, 1)
        self.info = _nota("")
        lay.addWidget(self.info)
        self.ok = _botones(self, lay, "Unir")
        self.sub.toggled.connect(lambda _: self.cargar())
        self.office.toggled.connect(lambda _: self.cargar())
        self.lista.itemChanged.connect(lambda _: self._contar())
        self.cargar()

    def cargar(self):
        ext = (".pdf",) + (tuple(CONVERTIBLE) if self.office.isChecked() else ())
        self.lista.clear()
        for p in herramientas.listar_carpeta(self.carpeta, self.sub.isChecked(), ext):
            it = QListWidgetItem(os.path.relpath(p, self.carpeta))
            it.setData(Qt.UserRole, p)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled)
            it.setCheckState(Qt.Checked)
            self.lista.addItem(it)
        self._contar()

    def _contar(self):
        n = len(self.rutas())
        self.info.setText(f"{n} archivo{'s' if n != 1 else ''} para unir." if n else
                          "No hay archivos para unir en esta carpeta.")
        self.ok.setEnabled(n > 0)

    def rutas(self):
        return [self.lista.item(i).data(Qt.UserRole) for i in range(self.lista.count())
                if self.lista.item(i).checkState() == Qt.Checked]


class CompareView(QLabel):
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName("pageLabel")
        self.setMinimumSize(200, 200)

    def mostrar(self, doc, idx, marcas):
        if idx is None:
            self.setPixmap(QPixmap())
            self.setText("(esta página no existe en esta versión)")
            return
        self.setText("")
        page = doc[idx]
        pr = page.rect
        w, h = max(200, self.width() - 20), max(200, self.height() - 20)
        z = min(w / pr.width, h / pr.height)
        dpr = self.devicePixelRatioF()
        pix = page.get_pixmap(matrix=pymupdf.Matrix(z * dpr, z * dpr), alpha=False)
        pm = QPixmap.fromImage(QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy())
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        for rects, col in marcas:
            c = QColor(col)
            p.setPen(QPen(c, 1.5 * dpr))
            c.setAlpha(60)
            p.setBrush(c)
            for r in rects:
                v = herramientas.a_pantalla(page, r)
                p.drawRect(QRectF(v.x0 * z * dpr - 1, v.y0 * z * dpr - 1, v.width * z * dpr + 2, v.height * z * dpr + 2))
        p.end()
        pm.setDevicePixelRatio(dpr)
        self.setPixmap(pm)


# ᓚᘏᗢ  ojo de gata: encuentra las diferencias · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
class CompareWindow(FadeDialog):
    ROJO, VERDE, ORO = "#C2412D", "#2E8B57", "#B0863A"

    def __init__(self, main, a, b, nombre_a, nombre_b, resultado):
        super().__init__(main)
        self.main, self.a, self.b, self.res = main, a, b, resultado
        self.nombre_a, self.nombre_b = nombre_a, nombre_b
        self.setWindowTitle("Comparar versiones")
        scr = QApplication.primaryScreen().availableGeometry()
        self.resize(int(scr.width() * 0.88), int(scr.height() * 0.88))
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Comparar versiones"))
        ncamb = sum(1 for r in resultado if r["estado"] != "igual")
        head = QLabel(f"<b>A:</b> {nombre_a} &nbsp;&nbsp;·&nbsp;&nbsp; <b>B:</b> {nombre_b} &nbsp;&nbsp;·&nbsp;&nbsp; "
                      f"{len(resultado)} páginas comparadas, <b style='color:{PINK_DARK}'>{ncamb} con cambios</b>")
        lay.addWidget(head)
        ley = QLabel(f"<span style='color:{self.ROJO}'>■</span> texto quitado &nbsp; "
                     f"<span style='color:{self.VERDE}'>■</span> texto nuevo &nbsp; "
                     f"<span style='color:{self.ORO}'>■</span> se ve distinto (imágenes, sellos, firmas)")
        ley.setObjectName("muted")
        lay.addWidget(ley)
        sp = QSplitter(Qt.Horizontal)
        self.lista = QListWidget()
        self.lista.setObjectName("results")
        self.solo = QCheckBox("Solo páginas con cambios")
        self.solo.setChecked(ncamb > 0)
        lw = QWidget()
        ll = QVBoxLayout(lw)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.addWidget(self.solo)
        ll.addWidget(self.lista, 1)
        sp.addWidget(lw)
        mid = QWidget()
        ml = QVBoxLayout(mid)
        ml.setContentsMargins(0, 0, 0, 0)
        pages = QHBoxLayout()
        self.va, self.vb = CompareView(), CompareView()
        pages.addWidget(self.va, 1)
        pages.addWidget(self.vb, 1)
        ml.addLayout(pages, 1)
        self.cambios = QLabel()
        self.cambios.setWordWrap(True)
        self.cambios.setTextFormat(Qt.RichText)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setWidget(self.cambios)
        sc.setMaximumHeight(150)
        ml.addWidget(sc)
        sp.addWidget(mid)
        sp.setSizes([260, 1200])
        lay.addWidget(sp, 1)
        bb = QHBoxLayout()
        b_rep = QPushButton(make_icon("export"), " Guardar informe en PDF…")
        b_rep.clicked.connect(self.guardar_informe)
        bb.addWidget(b_rep)
        bb.addStretch()
        b_close = QPushButton("Cerrar")
        b_close.setObjectName("primary")
        b_close.clicked.connect(self.accept)
        bb.addWidget(b_close)
        lay.addLayout(bb)
        self.solo.toggled.connect(lambda _: self.llenar())
        self.lista.currentRowChanged.connect(self.mostrar)
        self.llenar()

    def llenar(self):
        self.lista.clear()
        for k, r in enumerate(self.res):
            if self.solo.isChecked() and r["estado"] == "igual":
                continue
            a = f"{r['a'] + 1}" if r["a"] is not None else "—"
            b = f"{r['b'] + 1}" if r["b"] is not None else "—"
            est = {"igual": "igual", "cambia": "cambios", "agregada": "nueva en B", "quitada": "quitada en B"}[r["estado"]]
            n = ""
            if r["difs"]:
                n = f" ({len(r['difs']['cambios']) + len(r['difs']['img_a'])})"
            it = QListWidgetItem(f"A {a}  ↔  B {b}   ·   {est}{n}")
            it.setData(Qt.UserRole, k)
            if r["estado"] != "igual":
                it.setForeground(QColor(PINK_DARK))
            self.lista.addItem(it)
        if self.lista.count():
            self.lista.setCurrentRow(0)
        else:
            self.cambios.setText("Las dos versiones son iguales.")

    def mostrar(self, row):
        it = self.lista.item(row)
        if it is None:
            return
        r = self.res[it.data(Qt.UserRole)]
        d = r["difs"] or {"quitado": [], "agregado": [], "img_a": [], "img_b": [], "cambios": []}
        self.va.mostrar(self.a, r["a"], [(d["quitado"], self.ROJO), (d["img_a"], self.ORO)])
        self.vb.mostrar(self.b, r["b"], [(d["agregado"], self.VERDE), (d["img_b"], self.ORO)])
        import html as _h
        if r["estado"] in ("agregada", "quitada"):
            self.cambios.setText("Esta página " + ("solo está en B." if r["estado"] == "agregada" else "ya no está en B."))
            return
        out = []
        for op, ta, tb in d["cambios"][:120]:
            if ta:
                out.append(f"<span style='color:{self.ROJO}; text-decoration: line-through'>{_h.escape(ta)}</span>")
            if tb:
                out.append(f"<span style='color:{self.VERDE}'>{_h.escape(tb)}</span>")
            out.append("&nbsp;&nbsp;·&nbsp;&nbsp;")
        if d["img_a"] or d["img_b"]:
            out.append(f"<span style='color:{self.ORO}'>{max(len(d['img_a']), len(d['img_b']))} zona(s) se ven distintas.</span>")
        self.cambios.setText("".join(out) or "Sin diferencias en esta página.")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QTimer.singleShot(60, lambda: self.mostrar(self.lista.currentRow()))

    def guardar_informe(self):
        sug = os.path.join(self.main.last_dir, safe_filename(
            f"Comparación {os.path.splitext(self.nombre_a)[0]} vs {os.path.splitext(self.nombre_b)[0]}")[:150] + ".pdf")
        path, _ = QFileDialog.getSaveFileName(self, "Guardar el informe de la comparación", sug, "Documento PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        doc = herramientas.informe_comparacion(self.a, self.b, self.res, self.nombre_a, self.nombre_b)
        save_doc(doc, path)
        self.main.notify_saved(path, doc.page_count, extra="Informe de comparación")


# ------------------------------------------------------------------ 3. conversión
class ImagenesDialog(FadeDialog):
    def __init__(self, tab):
        super().__init__(tab.main)
        self.setWindowTitle("PDF a imágenes")
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("PDF a imágenes"))
        lay.addWidget(_nota("Cada página se guarda como una imagen aparte, con el número de página en el nombre."))
        g = QGridLayout()
        self.fmt = QComboBox()
        self.fmt.addItem("PNG (sin pérdida, ideal para texto)", "png")
        self.fmt.addItem("JPG (más liviano, ideal para fotos)", "jpg")
        self.dpi = QComboBox()
        for k, v in (("Pantalla (96 ppp)", 96), ("Buena (150 ppp)", 150), ("Impresión (300 ppp)", 300),
                     ("Máxima (600 ppp)", 600)):
            self.dpi.addItem(k, v)
        self.dpi.setCurrentIndex(1)
        self.cal = QSpinBox()
        self.cal.setRange(30, 100)
        self.cal.setValue(88)
        self.cal.setSuffix(" % calidad JPG")
        g.addWidget(QLabel("Formato"), 0, 0)
        g.addWidget(self.fmt, 0, 1)
        g.addWidget(QLabel("Resolución"), 1, 0)
        g.addWidget(self.dpi, 1, 1)
        g.addWidget(QLabel("Calidad"), 2, 0)
        g.addWidget(self.cal, 2, 1)
        lay.addLayout(g)
        self.fmt.currentIndexChanged.connect(lambda _: self.cal.setEnabled(self.fmt.currentData() == "jpg"))
        self.cal.setEnabled(False)
        self.filas = _alcance(lay, tab, "Páginas")
        _botones(self, lay, "Elegir carpeta y guardar…")


class OcrDialog(FadeDialog):
    def __init__(self, tab):
        super().__init__(tab.main)
        self.setWindowTitle("Reconocer texto (OCR)")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Reconocer texto · OCR"))
        esc = herramientas.paginas_escaneadas(tab.doc)
        sin = [i for i in range(tab.doc.page_count) if not herramientas.tiene_texto(tab.doc[i])]
        head = QHBoxLayout()
        cat = QLabel()
        cat.setPixmap(asset_pixmap("olivia_head", 54))
        head.addWidget(cat)
        head.addWidget(_nota(
            "Olivia lee las páginas escaneadas y les pone el texto debajo, invisible: la página se ve igual, "
            "pero ya se puede buscar, seleccionar y copiar. Todo pasa en este equipo."), 1)
        lay.addLayout(head)
        resumen = (f"<b>{len(sin)}</b> de {tab.doc.page_count} páginas no tienen texto"
                   + (f" ({len(esc)} parecen escaneadas)." if esc else "."))
        lay.addWidget(QLabel(resumen))
        g = QGridLayout()
        self.idioma = QComboBox()
        for k, v in (("Español e inglés", "spa+eng"), ("Español", "spa"), ("Inglés", "eng")):
            self.idioma.addItem(k, v)
        self.dpi = QComboBox()
        for k, v in (("Normal (300 ppp)", 300), ("Letra muy pequeña (400 ppp)", 400), ("Rápido (200 ppp)", 200)):
            self.dpi.addItem(k, v)
        g.addWidget(QLabel("Idioma"), 0, 0)
        g.addWidget(self.idioma, 0, 1)
        g.addWidget(QLabel("Lectura"), 1, 0)
        g.addWidget(self.dpi, 1, 1)
        lay.addLayout(g)
        self.solo = QCheckBox("Solo las páginas que no tienen texto (recomendado)")
        self.solo.setChecked(True)
        lay.addWidget(self.solo)
        self.filas = _alcance(lay, tab, "Páginas")
        _botones(self, lay, "Reconocer texto")


# ------------------------------------------------------------------ 4. edición
COLORES_EDICION = [("Cerezo", "#9E2A3A"), ("Tinta", "#1C191A"), ("Azul", "#1F4E8C"),
                   ("Verde", "#2E7D4F"), ("Oro", "#B0863A"), ("Amarillo", "#F2C94C")]
HERRAMIENTAS_EDICION = [
    # clave, ícono, texto, ayuda
    ("mano", "hand", "Elegir", "Clic en una nota o marca para elegirla; doble clic para cambiar su texto; Supr para borrarla"),
    ("resaltar", "highlight", "Resaltar", "Arrastra sobre el texto para resaltarlo"),
    ("subrayar", "underline", "Subrayar", "Arrastra sobre el texto para subrayarlo"),
    ("tachar", "strike", "Tachar", "Arrastra sobre el texto para tacharlo (sigue siendo legible)"),
    ("nota", "note", "Nota", "Clic donde quieras dejar una nota adhesiva"),
    ("comentario", "comment", "Comentario", "Arrastra para dibujar un cuadro de comentario"),
    ("dibujar", "pen", "Dibujar", "Dibuja a mano alzada"),
    ("recuadro", "rect", "Recuadro", "Arrastra para encerrar algo en un recuadro"),
    ("texto", "text", "Texto nuevo", "Arrastra o haz clic donde quieras escribir texto en la página"),
    ("editar", "edittext", "Editar texto", "Clic sobre una línea de texto para corregirla"),
    ("campo", "form", "Formulario", "Clic en un campo para llenarlo (o usa «Llenar todo el formulario»)"),
    ("firma", "sign", "Firmar", "Clic o arrastra donde va la firma"),
    ("redactar", "redact", "Tachar datos", "Arrastra sobre lo que se debe borrar de verdad (se aplica con «Aplicar»)"),
]


# ᓚᘏᗢ  lápiz en mano · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
class EditBar(QFrame):
    """Barra de herramientas de edición que aparece sobre la página."""
    def __init__(self, viewer):
        super().__init__()
        self.viewer = viewer
        self.setObjectName("editBar")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(2)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.botones = {}
        for clave, icono, texto, ayuda in HERRAMIENTAS_EDICION:
            b = QToolButton()
            b.setCheckable(True)
            b.setIcon(make_icon(icono))
            b.setIconSize(QSize(20, 20))
            b.setToolTip(f"{texto}: {ayuda}")
            b.setText(texto)
            b.setObjectName("editTool")
            b.setToolButtonStyle(Qt.ToolButtonIconOnly)
            b.setProperty("icon_name", icono)
            self.group.addButton(b)
            b.clicked.connect(lambda _=False, k=clave: viewer.set_tool(k))
            lay.addWidget(b)
            self.botones[clave] = b
            if clave in ("mano", "recuadro", "editar"):
                sep = QFrame()
                sep.setFrameShape(QFrame.VLine)
                sep.setObjectName("editSep")
                lay.addWidget(sep)
        self.color_btn = QToolButton()
        self.color_btn.setObjectName("editTool")
        self.color_btn.setToolTip("Color de las marcas, trazos y recuadros")
        self.color_btn.setPopupMode(QToolButton.InstantPopup)
        m = QMenu(self.color_btn)
        for nombre, hexa in COLORES_EDICION:
            pm = QPixmap(16, 16)
            pm.fill(QColor(hexa))
            m.addAction(QIcon(pm), nombre, lambda h=hexa: self.set_color(h))
        self.color_btn.setMenu(m)
        lay.addWidget(self.color_btn)
        self.color = None
        self.set_color(None)
        lay.addSpacing(8)
        self.hint = QLabel()
        self.hint.setObjectName("muted")
        self.hint.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        lay.addWidget(self.hint, 1)
        self.b_apply = QPushButton("Aplicar tachados")
        self.b_apply.setObjectName("soft")
        self.b_apply.setToolTip("Borra de verdad lo que está debajo de las marcas negras")
        self.b_apply.clicked.connect(lambda: viewer.tab.apply_redactions())
        lay.addWidget(self.b_apply)
        self.b_signed = QPushButton("Guardar firmado")
        self.b_signed.setObjectName("signedBtn")
        self.b_signed.setToolTip("Firmar digitalmente el documento con tu certificado y guardarlo")
        self.b_signed.clicked.connect(lambda: viewer.tab.main.save_signed())
        lay.addWidget(self.b_signed)
        self.b_del = QPushButton("Borrar")
        self.b_del.setObjectName("soft")
        self.b_del.setToolTip("Borrar la nota o marca elegida (Supr)")
        self.b_del.clicked.connect(viewer.delete_annot)
        lay.addWidget(self.b_del)
        done = QPushButton("Listo")
        done.setObjectName("link")
        done.setToolTip("Salir de la edición (Esc)")
        done.clicked.connect(lambda: viewer.tab.main.set_edit_mode(False))
        lay.addWidget(done)
        self.botones["mano"].setChecked(True)

    def set_color(self, hexa):
        self.color = hexa
        pm = QPixmap(18, 18)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        if hexa:
            p.setBrush(QColor(hexa))
            p.setPen(QPen(QColor(INK), 1))
        else:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(MUTED), 1.4))
        p.drawEllipse(2, 2, 14, 14)
        if not hexa:
            p.drawLine(4, 14, 14, 4)
        p.end()
        self.color_btn.setIcon(QIcon(pm))
        self.color_btn.setText("Color")

    def update_state(self):
        t = self.viewer.tab
        n = herramientas.tachados_pendientes(t.doc)
        self.b_apply.setVisible(n > 0)
        self.b_apply.setText(f"Aplicar {n} tachado{'s' if n != 1 else ''}")
        npend = len(t.firmas_pendientes)
        self.b_signed.setVisible(npend > 0)
        self.b_signed.setText(f"✍ Guardar firmado ({npend})")
        self.b_del.setVisible(self.viewer.sel_annot is not None or getattr(self.viewer, "sel_pend", None) is not None)
        k = self.viewer.tool
        for clave, _, texto, ayuda in HERRAMIENTAS_EDICION:
            if clave == k:
                self.hint.setText(ayuda)

    def refresh_icons(self):
        for b in self.botones.values():
            b.setIcon(make_icon(b.property("icon_name")))
        self.set_color(self.color)


class PageCanvas(QLabel):
    """La página en grande. En modo edición convierte clics y arrastres en coordenadas del PDF."""
    def __init__(self, viewer):
        super().__init__()
        self.viewer = viewer
        self.setObjectName("pageLabel")
        self.setAlignment(Qt.AlignCenter)
        self.setMouseTracking(True)
        self._a = None
        self._b = None
        self._trazo = []

    def _pm_rect(self):
        pm = self.pixmap()
        if pm is None or pm.isNull():
            return None
        dpr = pm.devicePixelRatio() or 1
        w, h = pm.width() / dpr, pm.height() / dpr
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def _page(self):
        v = self.viewer
        if v.row < 0 or v.row >= v.tab.doc.page_count:
            return None
        return v.tab.doc[v.row]

    def to_pdf(self, pos):
        r, page = self._pm_rect(), self._page()
        if r is None or page is None:
            return None
        z = r.width() / max(page.rect.width, 1)
        return pymupdf.Point((pos.x() - r.x()) / z, (pos.y() - r.y()) / z) * page.derotation_matrix

    def to_screen(self, rect):
        r, page = self._pm_rect(), self._page()
        if r is None or page is None:
            return QRectF()
        z = r.width() / max(page.rect.width, 1)
        v = herramientas.a_pantalla(page, rect)
        return QRectF(r.x() + v.x0 * z, r.y() + v.y0 * z, v.width * z, v.height * z)

    def mousePressEvent(self, e):
        if not self.viewer.editing or e.button() != Qt.LeftButton:
            return super().mousePressEvent(e)
        self._a = self._b = e.position()
        self._trazo = [e.position()]
        self.update()

    def mouseMoveEvent(self, e):
        if self.viewer.editing:
            self.setCursor(Qt.CrossCursor if self.viewer.tool not in ("mano",) else Qt.ArrowCursor)
        if self._a is not None:
            self._b = e.position()
            if self.viewer.tool == "dibujar":
                self._trazo.append(e.position())
            self.update()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._a is None:
            return super().mouseReleaseEvent(e)
        a, b = self._a, e.position()
        trazo = self._trazo + [b]
        self._a = self._b = None
        self._trazo = []
        self.update()
        clic = (abs(a.x() - b.x()) + abs(a.y() - b.y())) < 6
        pa, pb = self.to_pdf(a), self.to_pdf(b)
        if pa is None:
            return
        pts = [self.to_pdf(q) for q in trazo]
        self.viewer.tool_action(pa, pb, pts, clic)

    def mouseDoubleClickEvent(self, e):
        if self.viewer.editing and self.viewer.tool == "mano":
            p = self.to_pdf(e.position())
            if p is not None:
                self.viewer.edit_annot_text(p)
            return
        super().mouseDoubleClickEvent(e)

    def paintEvent(self, e):
        super().paintEvent(e)
        if not self.viewer.editing:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        col = QColor(self.viewer.edit_bar.color or PINK)
        if self._a is not None and self._b is not None:
            if self.viewer.tool == "dibujar" and len(self._trazo) > 1:
                p.setPen(QPen(col, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPolyline(QPolygonF([QPointF(q) for q in self._trazo]))
            else:
                c2 = QColor(col)
                c2.setAlpha(40)
                p.setBrush(c2 if self.viewer.tool != "redactar" else QColor(0, 0, 0, 90))
                p.setPen(QPen(col, 1.4, Qt.DashLine))
                p.drawRect(QRectF(self._a, self._b).normalized())
        for k, (pr, rr, fid) in enumerate(self.viewer.tab.firmas_pendientes):
            if pr != self.viewer.row:
                continue
            pm = self.viewer.tab.main.signature_pixmap(fid)
            q = self.to_screen(rr)
            if pm is not None and not pm.isNull():
                img_q = QRectF(q.x(), q.y(), q.width(), q.height() * 0.78)
                sc = min(img_q.width() / pm.width(), img_q.height() / pm.height())
                tw, th = pm.width() * sc, pm.height() * sc
                p.setOpacity(0.92)
                p.drawPixmap(QRectF(img_q.x(), img_q.y() + (img_q.height() - th) / 2, tw, th), pm, QRectF(pm.rect()))
                p.setOpacity(1.0)
            elegido = getattr(self.viewer, "sel_pend", None) == k
            p.setPen(QPen(QColor(GOLD), 2.2 if elegido else 1.2, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(q)
            f = QFont()
            f.setPixelSize(10)
            p.setFont(f)
            p.setPen(QColor(GOLD))
            p.drawText(QRectF(q.x(), q.bottom() - 14, q.width(), 14), Qt.AlignLeft | Qt.AlignVCenter, " por firmar")
        sel = self.viewer.sel_annot_rect()
        if sel is not None:
            p.setPen(QPen(QColor(GOLD), 2, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(self.to_screen(sel).adjusted(-3, -3, 3, 3))
        p.end()


class TextoDialog(FadeDialog):
    def __init__(self, parent, titulo, texto="", con_tam=False, tam=11, multi=True, ayuda=""):
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.setMinimumWidth(440)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon(titulo))
        if ayuda:
            lay.addWidget(_nota(ayuda))
        if multi:
            self.edit = QTextEdit()
            self.edit.setPlainText(texto)
            self.edit.setMinimumHeight(110)
        else:
            self.edit = QLineEdit(texto)
            self.edit.selectAll()
        lay.addWidget(self.edit)
        self.tam = None
        if con_tam:
            h = QHBoxLayout()
            h.addWidget(QLabel("Tamaño"))
            self.tam = QDoubleSpinBox()
            self.tam.setRange(5, 72)
            self.tam.setValue(tam)
            self.tam.setSuffix(" pt")
            h.addWidget(self.tam)
            h.addStretch()
            lay.addLayout(h)
        _botones(self, lay, "Aceptar")
        self.edit.setFocus()

    def texto(self):
        return self.edit.toPlainText() if isinstance(self.edit, QTextEdit) else self.edit.text()


class FormularioDialog(FadeDialog):
    """Llenar los campos de un formulario PDF."""
    def __init__(self, tab, solo_xref=None):
        super().__init__(tab.main)
        self.tab = tab
        self.setWindowTitle("Llenar formulario")
        self.resize(560, 560 if solo_xref is None else 220)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Llenar formulario"))
        campos = herramientas.campos(tab.doc)
        if solo_xref is not None:
            c0 = next((c for c in campos if c["xref"] == solo_xref), None)
            campos = [c for c in campos if c0 and c["nombre"] == c0["nombre"]]
        self.editores = []
        if not campos:
            lay.addWidget(QLabel("Este documento no tiene campos para llenar."))
            _botones(self, lay, "Cerrar", cancel=None)
            return
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        g = QGridLayout(inner)
        g.setColumnStretch(1, 1)
        fila = 0
        vistos = set()
        for c in campos:
            if c["tipo"] == "opción":
                if c["nombre"] in vistos:
                    continue
                vistos.add(c["nombre"])
                grupo = [x for x in campos if x["nombre"] == c["nombre"] and x["tipo"] == "opción"]
                ed = QComboBox()
                ed.addItem("(ninguna)", None)
                actual = 0
                for k, x in enumerate(grupo):
                    ed.addItem(x["opciones"][0] if x["opciones"] else f"Opción {k + 1}", k)
                    if x["valor"] not in (None, "", "Off", False):
                        actual = k + 1
                ed.setCurrentIndex(actual)
                self.editores.append(("opción", grupo, ed))
            elif c["tipo"] == "casilla":
                ed = QCheckBox()
                ed.setChecked(c["valor"] not in (None, "", "Off", False))
                self.editores.append(("casilla", c, ed))
            elif c["tipo"] == "lista":
                ed = QComboBox()
                ed.setEditable(False)
                ed.addItems([""] + c["opciones"])
                if c["valor"] in c["opciones"]:
                    ed.setCurrentText(c["valor"])
                self.editores.append(("lista", c, ed))
            elif c["tipo"] == "firma":
                continue
            else:
                ed = QLineEdit(str(c["valor"] or ""))
                self.editores.append(("texto", c, ed))
            ed.setEnabled(not c["solo_lectura"])
            etiqueta = c["etiqueta"] or c["nombre"]
            lb = QLabel(f"<span style='color:{MUTED}'>p.{c['pagina'] + 1}</span>  {etiqueta}")
            lb.setToolTip(c["nombre"])
            g.addWidget(lb, fila, 0)
            g.addWidget(ed, fila, 1)
            fila += 1
        g.setRowStretch(fila, 1)
        sc.setWidget(inner)
        lay.addWidget(sc, 1)
        self.aplanar = QCheckBox("Dejar el formulario fijo (ya no se podrá cambiar)")
        lay.addWidget(self.aplanar)
        _botones(self, lay, "Llenar")

    def aplicar(self):
        doc = self.tab.doc
        n = 0
        for tipo, c, ed in self.editores:
            if not ed.isEnabled():
                continue
            if tipo == "opción":
                k = ed.currentData()
                if k is None:
                    for x in c:
                        herramientas.poner_valor(doc, x["pagina"], x["xref"], False)
                else:
                    herramientas.poner_valor(doc, c[k]["pagina"], c[k]["xref"], True)
                n += 1
            elif tipo == "casilla":
                herramientas.poner_valor(doc, c["pagina"], c["xref"], ed.isChecked())
                n += 1
            elif tipo == "lista":
                herramientas.poner_valor(doc, c["pagina"], c["xref"], ed.currentText())
                n += 1
            else:
                if ed.text() != str(c["valor"] or ""):
                    herramientas.poner_valor(doc, c["pagina"], c["xref"], ed.text())
                    n += 1
        if getattr(self, "aplanar", None) is not None and self.aplanar.isChecked():
            herramientas.aplanar_formulario(doc)
        return n


class FirmaPad(QWidget):
    """Recuadro para firmar con el mouse o el lápiz."""
    def __init__(self):
        super().__init__()
        self.setMinimumSize(460, 170)
        self.trazos = []
        self.color = QColor("#1C2A6B")
        self.setCursor(Qt.CrossCursor)

    def limpiar(self):
        self.trazos = []
        self.update()

    def mousePressEvent(self, e):
        self.trazos.append([e.position()])

    def mouseMoveEvent(self, e):
        if self.trazos:
            self.trazos[-1].append(e.position())
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#FFFFFF"))
        p.setPen(QPen(QColor("#D3C8BB"), 1, Qt.DashLine))
        y = self.height() * 0.72
        p.drawLine(QPointF(20, y), QPointF(self.width() - 20, y))
        self._pintar(p)
        p.end()

    def _pintar(self, p, off=QPointF(0, 0), esc=1.0):
        p.setPen(QPen(self.color, 2.6 * esc, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for t in self.trazos:
            if len(t) == 1:
                p.drawPoint((t[0] - off) * esc)
                continue
            path = QPainterPath((t[0] - off) * esc)
            for k in range(1, len(t)):
                a, b = (t[k - 1] - off) * esc, (t[k] - off) * esc
                path.quadTo(a, (a + b) / 2)
            path.lineTo((t[-1] - off) * esc)
            p.drawPath(path)

    def png(self):
        pts = [q for t in self.trazos for q in t]
        if not pts:
            return None
        x0, y0 = min(q.x() for q in pts) - 6, min(q.y() for q in pts) - 6
        x1, y1 = max(q.x() for q in pts) + 6, max(q.y() for q in pts) + 6
        esc = 3.0
        img = QImage(int((x1 - x0) * esc), int((y1 - y0) * esc), QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        self._pintar(p, QPointF(x0, y0), esc)
        p.end()
        ba = QByteArray()
        from PySide6.QtCore import QBuffer
        buf = QBuffer(ba)
        buf.open(QBuffer.WriteOnly)
        img.save(buf, "PNG")
        return bytes(ba)


class FirmaDialog(FadeDialog):
    def __init__(self, main):
        super().__init__(main)
        self.setWindowTitle("Mi firma")
        self.setMinimumWidth(560)
        self.data = None
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Mi firma"))
        self.tabs = QTabWidget()
        # dibujada
        w1 = QWidget()
        l1 = QVBoxLayout(w1)
        l1.addWidget(_nota("Firma aquí con el mouse, el lápiz o el dedo."))
        self.pad = FirmaPad()
        l1.addWidget(self.pad)
        h = QHBoxLayout()
        b = QPushButton("Borrar y volver a firmar")
        b.setObjectName("link")
        b.clicked.connect(self.pad.limpiar)
        h.addWidget(b)
        h.addStretch()
        self.tinta = QComboBox()
        self.tinta.addItem("Tinta azul", "#1C2A6B")
        self.tinta.addItem("Tinta negra", "#1C191A")
        self.tinta.currentIndexChanged.connect(lambda _: (setattr(self.pad, "color", QColor(self.tinta.currentData())),
                                                          self.pad.update(), self._prev_escrita()))
        h.addWidget(self.tinta)
        l1.addLayout(h)
        self.tabs.addTab(w1, "Dibujada")
        # escrita
        w2 = QWidget()
        l2 = QVBoxLayout(w2)
        self.nombre = QLineEdit()
        self.nombre.setPlaceholderText("Escribe tu nombre")
        self.estilo = QComboBox()
        self.estilo.addItem("Manuscrita elegante", "manuscrita")
        self.estilo.addItem("Manuscrita suelta", "manuscrita2")
        self.prev_esc = QLabel()
        self.prev_esc.setMinimumHeight(120)
        self.prev_esc.setAlignment(Qt.AlignCenter)
        self.prev_esc.setStyleSheet("background: #FFFFFF; border: 1px solid #E1D8CC; border-radius: 6px;")
        l2.addWidget(self.nombre)
        l2.addWidget(self.estilo)
        l2.addWidget(self.prev_esc)
        self.nombre.textChanged.connect(lambda _: self._prev_escrita())
        self.estilo.currentIndexChanged.connect(lambda _: self._prev_escrita())
        self.tabs.addTab(w2, "Escrita")
        # imagen
        w3 = QWidget()
        l3 = QVBoxLayout(w3)
        b3 = QPushButton(make_icon("open"), " Elegir imagen de la firma…")
        b3.clicked.connect(self._elegir_imagen)
        self.limpiar_fondo = QCheckBox("Quitar el fondo blanco del papel")
        self.limpiar_fondo.setChecked(True)
        self.limpiar_fondo.toggled.connect(lambda _: self._prev_imagen())
        self.prev_img = QLabel("PNG o JPG; una foto o un escaneo de tu firma.")
        self.prev_img.setMinimumHeight(120)
        self.prev_img.setAlignment(Qt.AlignCenter)
        self.prev_img.setStyleSheet("background: #FFFFFF; border: 1px solid #E1D8CC; border-radius: 6px; color: #776E68;")
        l3.addWidget(b3)
        l3.addWidget(self.limpiar_fondo)
        l3.addWidget(self.prev_img)
        self.img_raw = None
        self.tabs.addTab(w3, "Imagen")
        lay.addWidget(self.tabs)
        hn = QHBoxLayout()
        hn.addWidget(QLabel("Nombre de esta firma"))
        self.nombre_f = QLineEdit()
        self.nombre_f.setPlaceholderText("Ej.: Firma completa, Iniciales, Visto bueno")
        hn.addWidget(self.nombre_f, 1)
        lay.addLayout(hn)
        lay.addWidget(_nota("Se guarda protegida con tu PIN, solo en tu sesión de Windows."))
        self.tipo = ""
        bb = QDialogButtonBox()
        ok = bb.addButton("Guardar firma", QDialogButtonBox.AcceptRole)
        ok.setObjectName("primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self._aceptar)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _px(self, data, h=110):
        pm = QPixmap()
        pm.loadFromData(data)
        return pm.scaledToHeight(h, Qt.SmoothTransformation) if not pm.isNull() else pm

    def _prev_escrita(self):
        if not self.nombre.text().strip():
            self.prev_esc.setPixmap(QPixmap())
            return
        self.prev_esc.setPixmap(self._px(herramientas.firma_escrita_png(
            self.nombre.text().strip(), self.estilo.currentData(), self.tinta.currentData())))

    def _elegir_imagen(self):
        p, _ = QFileDialog.getOpenFileName(self, "Imagen de la firma", "", "Imágenes (*.png *.jpg *.jpeg *.bmp)")
        if p:
            with open(p, "rb") as f:
                self.img_raw = f.read()
            self._prev_imagen()

    def _prev_imagen(self):
        if not self.img_raw:
            return
        self.prev_img.setPixmap(self._px(self._imagen()))

    def _imagen(self):
        if not self.img_raw:
            return None
        if self.limpiar_fondo.isChecked():
            return herramientas.limpiar_fondo_firma(self.img_raw)
        return self.img_raw

    def _aceptar(self):
        k = self.tabs.currentIndex()
        if k == 0:
            data = self.pad.png()
        elif k == 1:
            data = (herramientas.firma_escrita_png(self.nombre.text().strip(), self.estilo.currentData(),
                                                   self.tinta.currentData()) if self.nombre.text().strip() else None)
        else:
            data = self._imagen()
        if not data:
            QMessageBox.information(self, "Falta la firma", "Primero firma, escribe tu nombre o elige una imagen.")
            return
        self.data = data
        self.tipo = ("dibujada", "escrita", "imagen")[k]
        self.accept()

    def nombre_firma(self):
        n = self.nombre_f.text().strip()
        if n:
            return n
        return {"dibujada": "Firma dibujada", "escrita": "Firma escrita", "imagen": "Firma (imagen)"}.get(self.tipo, "Firma")


def _firma_guardada():
    from PySide6.QtCore import QSettings
    v = QSettings("the empire", "Olivia").value("firma")
    try:
        return bytes(QByteArray.fromBase64(QByteArray(v.encode() if isinstance(v, str) else v))) if v else None
    except Exception:
        return None


def _guardar_firma(data):
    from PySide6.QtCore import QSettings
    QSettings("the empire", "Olivia").setValue("firma", bytes(QByteArray(data).toBase64()).decode())


# ------------------------------------------------------------------ 5. seguridad
class SeguridadDialog(FadeDialog):
    def __init__(self, tab):
        super().__init__(tab.main)
        self.tab = tab
        self.quitar = False
        self.setWindowTitle("Contraseña y permisos")
        self.setMinimumWidth(500)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Contraseña y permisos"))
        seg = tab.seguridad or {}
        estado = ("Este documento <b>tiene protección</b>. Se aplicará al guardar." if seg else
                  "Este documento no tiene contraseña.")
        lay.addWidget(QLabel(estado))
        lay.addWidget(_nota("La protección se aplica cuando guardas (cifrado AES de 256 bits). "
                            "Olivia no guarda tus contraseñas: si las olvidas, no hay forma de recuperarlas."))
        g = QGridLayout()
        self.pw1 = QLineEdit(seg.get("abrir", ""))
        self.pw2 = QLineEdit(seg.get("abrir", ""))
        for e in (self.pw1, self.pw2):
            e.setEchoMode(QLineEdit.Password)
        self.pw1.setPlaceholderText("Vacía = se abre sin contraseña")
        g.addWidget(QLabel("<b>Contraseña para abrir</b>"), 0, 0, 1, 2)
        g.addWidget(QLabel("Contraseña"), 1, 0)
        g.addWidget(self.pw1, 1, 1)
        g.addWidget(QLabel("Repítela"), 2, 0)
        g.addWidget(self.pw2, 2, 1)
        lay.addLayout(g)
        lay.addSpacing(6)
        lay.addWidget(QLabel("<b>Qué se permite a quien lo abra</b>"))
        perm = seg.get("permisos") or {k: True for k in herramientas.PERMISOS}
        self.chk = {}
        for k, txt in (("imprimir", "Imprimir"), ("copiar", "Copiar texto e imágenes"),
                       ("modificar", "Cambiar el documento (páginas y contenido)"),
                       ("anotar", "Agregar comentarios y llenar formularios")):
            c = QCheckBox(txt)
            c.setChecked(perm.get(k, True))
            self.chk[k] = c
            lay.addWidget(c)
        g2 = QGridLayout()
        self.own = QLineEdit(seg.get("duenio", "") if seg.get("duenio") != seg.get("abrir") else "")
        self.own.setEchoMode(QLineEdit.Password)
        self.own.setPlaceholderText("Para quitar los límites después (opcional)")
        g2.addWidget(QLabel("Contraseña de permisos"), 0, 0)
        g2.addWidget(self.own, 0, 1)
        lay.addLayout(g2)
        lay.addWidget(_nota("Si limitas permisos y no pones contraseña de permisos, Olivia crea una al azar: "
                            "los límites quedan fijos para siempre en ese archivo (puedes guardar otra copia sin ellos "
                            "desde aquí mismo)."))
        bb = QDialogButtonBox()
        ok = bb.addButton("Proteger al guardar", QDialogButtonBox.AcceptRole)
        ok.setObjectName("primary")
        if seg:
            b_q = bb.addButton("Quitar la protección", QDialogButtonBox.DestructiveRole)
            b_q.clicked.connect(self._quitar)
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _quitar(self):
        self.quitar = True
        self.accept()

    def _ok(self):
        if self.pw1.text() != self.pw2.text():
            QMessageBox.warning(self, "No coinciden", "Las dos contraseñas para abrir no son iguales.")
            return
        perms = {k: c.isChecked() for k, c in self.chk.items()}
        limita = not all(perms.values())
        if not self.pw1.text() and not limita:
            QMessageBox.information(self, "Nada que proteger",
                                    "Escribe una contraseña para abrir o quita algún permiso.")
            return
        import secrets
        duenio = self.own.text() or self.pw1.text()
        if limita and (not self.own.text()):
            duenio = secrets.token_urlsafe(18) if not self.pw1.text() else self.pw1.text() + "·" + secrets.token_urlsafe(8)
        self.result = {"abrir": self.pw1.text(), "duenio": duenio, "permisos": perms}
        self.accept()


class MetadatosDialog(FadeDialog):
    def __init__(self, tab):
        super().__init__(tab.main)
        self.setWindowTitle("Quitar metadatos")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Quitar metadatos"))
        lay.addWidget(_nota("Los metadatos son datos escondidos del archivo: quién lo hizo, con qué programa, "
                            "cuándo, el título… Esto es lo que tiene ahora:"))
        m = tab.doc.metadata or {}
        nombres = {"title": "Título", "author": "Autor", "subject": "Asunto", "keywords": "Palabras clave",
                   "creator": "Programa que lo creó", "producer": "Programa que generó el PDF",
                   "creationDate": "Creado", "modDate": "Modificado"}
        def fecha(v):
            mt = re.match(r"D:(\d{4})(\d{2})(\d{2})(\d{2})?(\d{2})?", v or "")
            return f"{mt.group(3)}/{mt.group(2)}/{mt.group(1)} {mt.group(4) or '00'}:{mt.group(5) or '00'}" if mt else v
        filas = [f"<tr><td style='color:{MUTED}'>{v}</td><td>{(fecha(m.get(k)) if 'Date' in k else (m.get(k) or '—'))[:80] or '—'}</td></tr>"
                 for k, v in nombres.items()]
        xmp = tab.doc.get_xml_metadata()
        extra = []
        if xmp:
            extra.append("metadatos XMP")
        if tab.doc.embfile_count():
            extra.append(f"{tab.doc.embfile_count()} archivo(s) adjunto(s)")
        autores = {a.info.get("title") for p in tab.doc for a in p.annots() if a.info.get("title")}
        if autores:
            extra.append("autor de comentarios: " + ", ".join(sorted(autores))[:60])
        tabla = QLabel("<table cellpadding='3'>" + "".join(filas) + "</table>"
                       + (f"<p>También: {'; '.join(extra)}.</p>" if extra else ""))
        tabla.setTextFormat(Qt.RichText)
        tabla.setWordWrap(True)
        lay.addWidget(tabla)
        self.c_autor = QCheckBox("Quitar también el nombre del autor de comentarios y notas")
        self.c_autor.setChecked(True)
        self.c_adj = QCheckBox("Quitar archivos adjuntos")
        self.c_adj.setChecked(True)
        self.c_js = QCheckBox("Quitar JavaScript (código que algunos PDF traen)")
        self.c_js.setChecked(True)
        for c in (self.c_autor, self.c_adj, self.c_js):
            lay.addWidget(c)
        _botones(self, lay, "Quitar metadatos")


class TacharDialog(FadeDialog):
    """Buscar datos sensibles y marcarlos para borrarlos de verdad."""
    def __init__(self, tab):
        super().__init__(tab.main)
        self.tab = tab
        self.setWindowTitle("Tachar datos sensibles")
        self.resize(600, 600)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Tachar datos sensibles"))
        lay.addWidget(_nota("Lo que se tacha aquí se borra del archivo: no queda debajo del cuadro negro, "
                            "ni se puede copiar, buscar o recuperar. También puedes tachar zonas a mano con la "
                            "herramienta «Tachar datos» del modo Editar."))
        self.terminos = QLineEdit()
        self.terminos.setPlaceholderText("Palabras o frases a tachar, separadas por coma. Ej.: Juan Pérez, Calle 45")
        lay.addWidget(self.terminos)
        h = QHBoxLayout()
        self.pat = {}
        for k, (_, nombre) in herramientas.PATRONES.items():
            c = QCheckBox(nombre)
            self.pat[k] = c
            h.addWidget(c)
        h.addStretch()
        lay.addLayout(h)
        b = QPushButton(make_icon("select"), " Buscar")
        b.clicked.connect(self.buscar)
        lay.addWidget(b, 0, Qt.AlignLeft)
        self.lista = QListWidget()
        self.lista.setObjectName("results")
        lay.addWidget(self.lista, 1)
        self.info = _nota("")
        lay.addWidget(self.info)
        self.aplicar_ya = QCheckBox("Aplicar enseguida (si no, quedan marcadas para revisar y se aplican con «Aplicar»)")
        self.aplicar_ya.setChecked(True)
        lay.addWidget(self.aplicar_ya)
        self.ok = _botones(self, lay, "Tachar lo marcado")
        self.ok.setEnabled(False)
        self.encontrados = []

    def buscar(self):
        ters = [t.strip() for t in self.terminos.text().split(",") if t.strip()]
        pats = [k for k, c in self.pat.items() if c.isChecked()]
        if not ters and not pats:
            self.info.setText("Escribe algo para buscar o marca un tipo de dato.")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.encontrados = herramientas.buscar_sensibles(self.tab.doc, ters, pats)
        finally:
            QApplication.restoreOverrideCursor()
        self.lista.clear()
        for k, (i, r, txt, motivo) in enumerate(self.encontrados):
            it = QListWidgetItem(f"Pág. {i + 1}  ·  {txt}   ({motivo})")
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked)
            it.setData(Qt.UserRole, k)
            self.lista.addItem(it)
        n = len(self.encontrados)
        self.info.setText(f"Encontré {n} coincidencia{'s' if n != 1 else ''}. Quita la marca a lo que no quieras tachar."
                          if n else "No encontré nada con eso.")
        self.ok.setEnabled(n > 0)

    def elegidos(self):
        return [self.encontrados[self.lista.item(k).data(Qt.UserRole)] for k in range(self.lista.count())
                if self.lista.item(k).checkState() == Qt.Checked]


class PdfaInforme(FadeDialog):
    def __init__(self, main, path, informe, avisos):
        super().__init__(main)
        self.setWindowTitle("Guardado como PDF/A")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("PDF/A · archivo"))
        head = QHBoxLayout()
        cat = QLabel()
        cat.setPixmap(asset_pixmap("olivia_head", 54))
        head.addWidget(cat)
        hl = QLabel(f"<b>{os.path.basename(path)}</b><br>Guardado como PDF/A-2b, el formato para "
                    "conservar documentos a largo plazo.")
        hl.setWordWrap(True)
        head.addWidget(hl, 1)
        lay.addLayout(head)
        txt = "".join(f"<li>{x}</li>" for x in informe)
        if avisos:
            txt += f"</ul><p style='color:{PINK_DARK}'><b>Ojo:</b></p><ul>" + "".join(f"<li>{x}</li>" for x in avisos)
        lb = QLabel("<ul>" + txt + "</ul>")
        lb.setWordWrap(True)
        lb.setTextFormat(Qt.RichText)
        lay.addWidget(lb)
        lay.addWidget(_nota("Revisión hecha por Olivia en los puntos clave de PDF/A-2b (fuentes, color, metadatos, "
                            "sin cifrado, sin JavaScript ni adjuntos). Si una entidad te exige un certificado de "
                            "validación, pásalo además por su validador oficial."))
        _botones(self, lay, "Listo", cancel=None)


# ------------------------------------------------------------------ comportamiento de la vista, la pestaña y la ventana
class Viewer21:
    editing = False
    tool = "mano"
    sel_annot = None
    sel_pend = None

    def set_editing(self, on):
        self.editing = on
        self.edit_bar.setVisible(on)
        self.sel_annot = None
        if on:
            self.set_tool("mano")
            fade_in(self.edit_bar, 220)
        self.label.setCursor(Qt.ArrowCursor)
        self.label.update()

    def set_tool(self, k):
        t = self.tab
        if k == "firma" and (not t.main.firma_elegida or t.main.sesion_firma is None):
            self.edit_bar.botones[self.tool].setChecked(True)
            QTimer.singleShot(0, t.main.start_signing)
            return
        if k == "campo" and not any(True for p in t.doc for _ in p.widgets()):
            t.main.flash("Este documento no tiene campos de formulario.", error=True)
            k = "mano"
        self.tool = k
        self.edit_bar.botones[k].setChecked(True)
        self.sel_annot = None
        self.edit_bar.update_state()
        self.label.update()

    def _annot(self):
        """(página, anotación) elegida. La página se devuelve también: PyMuPDF necesita que siga viva."""
        if self.sel_annot is None or self.row < 0 or self.row >= self.tab.doc.page_count:
            return None, None
        page = self.tab.doc[self.row]
        for a in page.annots():
            if a.xref == self.sel_annot:
                return page, a
        return page, None

    def sel_annot_rect(self):
        page, a = self._annot()
        return pymupdf.Rect(a.rect) if a is not None else None

    def delete_annot(self):
        if getattr(self, "sel_pend", None) is not None:
            if 0 <= self.sel_pend < len(self.tab.firmas_pendientes):
                self.tab.firmas_pendientes.pop(self.sel_pend)
            self.sel_pend = None
            self.label.update()
            self.edit_bar.update_state()
            self.tab.changed.emit()
            return
        page, a = self._annot()
        if a is None:
            return
        xref = a.xref
        self.tab._push_undo("Borrar anotación")
        page = self.tab.doc[self.row]
        for a in page.annots():
            if a.xref == xref:
                page.delete_annot(a)
                break
        self.sel_annot = None
        self.tab.page_changed(self.row)

    def edit_annot_text(self, p):
        page = self.tab.doc[self.row]
        a = herramientas.anotacion_en(page, p)
        if a is None:
            return
        if a.type[0] not in (pymupdf.PDF_ANNOT_TEXT, pymupdf.PDF_ANNOT_FREE_TEXT, pymupdf.PDF_ANNOT_HIGHLIGHT,
                             pymupdf.PDF_ANNOT_UNDERLINE, pymupdf.PDF_ANNOT_STRIKE_OUT, pymupdf.PDF_ANNOT_SQUARE,
                             pymupdf.PDF_ANNOT_INK):
            return
        d = TextoDialog(self.tab.main, "Texto de la nota", a.info.get("content", ""),
                        ayuda="Lo que escribas aparece al pasar el mouse por la marca en cualquier lector de PDF.")
        if d.exec() != QDialog.Accepted:
            return
        self.tab._push_undo("Cambiar texto de la nota")
        page = self.tab.doc[self.row]
        a = herramientas.anotacion_en(page, p)
        info = a.info
        info["content"] = d.texto()
        a.set_info(info)
        if a.type[0] == pymupdf.PDF_ANNOT_FREE_TEXT:
            a.update(text_color=None)
            try:
                a.set_info(content=d.texto())
                a.update()
            except Exception:
                pass
        else:
            a.update()
        self.tab.page_changed(self.row)

    def tool_action(self, pa, pb, pts, clic):
        self.tab.edit_action(self.row, self.tool, pa, pb, pts, clic)
        self.edit_bar.update_state()


class DocTab21:
    seguridad = None

    def page_changed(self, row, select=True):
        self.modified = True
        self.render_all([row])
        self.viewer.show_row(row, animate=False)
        if self.search_term:
            self._rerun_search()
        self.viewer.edit_bar.update_state()
        self.changed.emit()

    def escape(self):
        v = self.viewer
        if v.editing:
            if v.tool != "mano":
                v.set_tool("mano")
            else:
                self.main.set_edit_mode(False)
            return
        if self.search_panel.isVisible():
            self.clear_search()

    def delete_key(self):
        if self.viewer.editing and (self.viewer.sel_annot is not None or getattr(self.viewer, "sel_pend", None) is not None):
            self.viewer.delete_annot()
        else:
            self.delete_selected()

    def _color(self, defecto):
        return self.viewer.edit_bar.color or defecto

    def edit_action(self, row, tool, pa, pb, pts, clic):
        page = self.doc[row]
        r = pymupdf.Rect(pa, pb)
        r.normalize()
        main = self.main
        if tool == "mano":
            self.viewer.sel_pend = None
            for k, (pr, rr, _) in enumerate(self.firmas_pendientes):
                if pr == row and pymupdf.Rect(rr).contains(pa):
                    self.viewer.sel_pend = k
                    self.viewer.sel_annot = None
                    self.viewer.label.update()
                    self.viewer.edit_bar.update_state()
                    return
            a = herramientas.anotacion_en(page, pa)
            self.viewer.sel_annot = a.xref if a is not None else None
            self.viewer.label.update()
            return
        if tool in ("resaltar", "subrayar", "tachar"):
            if clic:
                r = pymupdf.Rect(pa.x - 2, pa.y - 2, pa.x + 2, pa.y + 2)
                ws = [pymupdf.Rect(w[:4]) for w in page.get_text("words") if pymupdf.Rect(w[:4]).contains(pa)]
                if not ws:
                    main.flash("Arrastra sobre el texto que quieres marcar.", error=True)
                    return
                r = ws[0]
            self._push_undo({"resaltar": "Resaltar", "subrayar": "Subrayar", "tachar": "Tachar"}[tool])
            col = self.viewer.edit_bar.color
            herramientas.marcar_texto(page, r, tool, herramientas._rgb(col) if col else None)
        elif tool == "nota":
            d = TextoDialog(main, "Nota", ayuda="Queda como una nota adhesiva; se lee al pasar el mouse o con doble clic.")
            if d.exec() != QDialog.Accepted or not d.texto().strip():
                return
            self._push_undo("Agregar nota")
            herramientas.agregar_nota(self.doc[row], pa, d.texto())
        elif tool == "comentario":
            if clic or r.width < 30 or r.height < 14:
                r = pymupdf.Rect(pa.x, pa.y, pa.x + 200, pa.y + 64)
            d = TextoDialog(main, "Comentario", con_tam=True, tam=11)
            if d.exec() != QDialog.Accepted or not d.texto().strip():
                return
            self._push_undo("Agregar comentario")
            herramientas.agregar_comentario(self.doc[row], r, d.texto(), tam=d.tam.value())
        elif tool == "dibujar":
            pts = [p for p in pts if p is not None]
            if len(pts) < 2:
                return
            self._push_undo("Dibujar")
            herramientas.agregar_trazo(page, [pts], color=self._color("#9E2A3A"))
        elif tool == "recuadro":
            if clic or r.width < 4 or r.height < 4:
                return
            self._push_undo("Recuadro")
            herramientas.agregar_recuadro(page, r, color=self._color("#9E2A3A"))
        elif tool == "texto":
            if clic or r.width < 30 or r.height < 12:
                r = pymupdf.Rect(pa.x, pa.y, min(pa.x + 260, page.mediabox.width + 2000), pa.y + 60)
            d = TextoDialog(main, "Texto nuevo", con_tam=True, tam=11,
                            ayuda="Este texto queda escrito en la página (no es una nota).")
            if d.exec() != QDialog.Accepted or not d.texto().strip():
                return
            self._push_undo("Texto nuevo")
            ok = herramientas.agregar_texto(self.doc[row], r, d.texto(), tam=d.tam.value(),
                                            color=self._color("#1C191A"))
            if not ok:
                main.flash("El texto no cupo en el cuadro; arrastra un cuadro más grande.", error=True)
        elif tool == "editar":
            sp = herramientas.tramo_en(page, pa)
            if sp is None:
                main.flash("Ahí no hay texto que se pueda editar (si es un escaneado, usa primero «Reconocer texto»).",
                           error=True)
                return
            d = TextoDialog(main, "Editar texto", sp["text"], multi=False,
                            ayuda="Corrige esta línea. Olivia borra la original y escribe la nueva en el mismo lugar, "
                                  "con una letra parecida. Para cambios largos es mejor editar el archivo original.")
            if d.exec() != QDialog.Accepted or d.texto() == sp["text"]:
                return
            self._push_undo("Editar texto")
            herramientas.editar_tramo(self.doc[row], sp, d.texto())
        elif tool == "campo":
            x = herramientas.campo_en(page, pa)
            if x is None:
                main.flash("Haz clic dentro de un campo del formulario.", error=True)
                return
            self.fill_form(solo_xref=x)
            return
        elif tool == "firma":
            fid = main.firma_elegida
            pm = main.signature_pixmap(fid) if fid else None
            if not fid or pm is None or pm.isNull():
                return
            ratio = pm.height() / max(pm.width(), 1)
            rv = herramientas.a_pantalla(page, r)
            if clic or rv.width < 20:
                w = 160
                c = herramientas.a_pantalla(page, pymupdf.Rect(pa, pa)).tl
                rv = pymupdf.Rect(c.x - w / 2, c.y - w * ratio / 2, c.x + w / 2, c.y + w * ratio / 2)
            else:
                rv = pymupdf.Rect(rv.x0, rv.y0, rv.x1, rv.y0 + rv.width * ratio)
            # espacio para la leyenda «Firmado digitalmente por…»
            rv = pymupdf.Rect(rv.x0, rv.y0, rv.x1, rv.y1 + max(12, min(18, rv.height * 0.3)))
            self.firmas_pendientes.append((row, herramientas.a_pagina(page, rv), fid))
            self.viewer.sel_pend = None
            self.viewer.label.update()
            self.viewer.edit_bar.update_state()
            self.changed.emit()
            main.flash("Firma puesta. Puedes poner más, o «Guardar firmado» para firmar el documento.")
            return
        elif tool == "redactar":
            if clic or r.width < 3 or r.height < 3:
                ws = [pymupdf.Rect(w[:4]) for w in page.get_text("words") if pymupdf.Rect(w[:4]).contains(pa)]
                if not ws:
                    return
                r = ws[0]
            self._push_undo("Marcar para tachar")
            herramientas.marcar_tachado(page, r)
            main.flash("Marcado. Se borra de verdad cuando pulses «Aplicar tachados» (o al guardar).")
        self.page_changed(row)

    def apply_redactions(self, preguntar=True):
        n = herramientas.tachados_pendientes(self.doc)
        if not n:
            return 0
        if preguntar:
            ans = QMessageBox.question(self.main, "Tachar de verdad",
                                       f"Se borrará para siempre lo que está debajo de {n} marca{'s' if n != 1 else ''} "
                                       "(texto, partes de imágenes y dibujos).\n\nPuedes deshacerlo mientras no cierres "
                                       "el documento. ¿Aplicar?", QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if ans != QMessageBox.Yes:
                return 0
        self._push_undo("Tachar datos")
        rows = [i for i, p in enumerate(self.doc) if any(a.type[0] == pymupdf.PDF_ANNOT_REDACT for a in p.annots())]
        n, quedan = herramientas.aplicar_tachados(self.doc)
        self._after_change(self.selected_rows(), rerender=rows)
        if quedan:
            QMessageBox.warning(self.main, "Revisa", f"En {quedan} zona(s) todavía se lee texto. Revísalas.")
        else:
            self.main.flash(f"✦ {n} tachado{'s' if n != 1 else ''} aplicado{'s' if n != 1 else ''}: "
                            "lo de debajo ya no existe en el archivo.")
        return n

    # --- páginas
    def crop_dialog(self):
        d = RecortarDialog(self)
        if d.exec() != QDialog.Accepted:
            return
        rows = d.filas()
        self._push_undo("Recortar márgenes")
        try:
            n = herramientas.recortar(self.doc, rows, **d.opciones())
        except ValueError as ex:
            self.undo_stack.pop()
            QMessageBox.warning(self.main, "No se pudo recortar", str(ex))
            return
        self._after_change(self.selected_rows(), rerender=rows)
        self.main.flash(f"✦ Recortada{'s' if n != 1 else ''} {n} página{'s' if n != 1 else ''}.")

    def stamp_dialog(self, modo):
        d = EstamparDialog(self, modo)
        if d.exec() != QDialog.Accepted:
            return
        o = d.opciones()
        if not o["textos"]:
            self.main.flash("No escribiste nada para poner.", error=True)
            return
        rows = d.filas()
        self._push_undo("Numerar páginas" if modo == "numerar" else "Encabezado y pie")
        n = herramientas.estampar(self.doc, rows, **o)
        self._after_change(self.selected_rows(), rerender=rows)
        self.main.flash(f"✦ Listo en {n} página{'s' if n != 1 else ''}.")

    # --- conversión
    def replace_with_bytes(self, data, label):
        self._push_undo(label)
        self.doc = pymupdf.open(stream=data, filetype="pdf")
        self.pixmaps = [None] * self.doc.page_count
        self._after_change(self.selected_rows(), rerender=list(range(self.doc.page_count)))

    def ocr_dialog(self):
        d = OcrDialog(self)
        if d.exec() != QDialog.Accepted:
            return
        rows, idioma, dpi, solo = d.filas(), d.idioma.currentData(), d.dpi.currentData(), d.solo.isChecked()
        data = self.doc.tobytes()

        def trabajo(prog):
            doc = pymupdf.open(stream=data, filetype="pdf")
            res = herramientas.ocr(doc, rows, idioma, dpi, solo,
                                   progreso=lambda k, n: prog(f"Leyendo la página {k + 1} de {n}…"))
            return res, doc.tobytes(garbage=3, deflate=True)

        def listo(res):
            (hechas, palabras), out = res
            if not hechas:
                self.main.flash("No había páginas para leer (todas ya tienen texto).")
                return
            self.replace_with_bytes(out, "Reconocer texto")
            self.main.flash(f"✦ Texto reconocido en {hechas} página{'s' if hechas != 1 else ''} "
                            f"({palabras} palabras). Ya puedes buscar y copiar.")
        run_task(self.main, "Olivia está leyendo las páginas…", trabajo, listo)

    def images_dialog(self):
        d = ImagenesDialog(self)
        if d.exec() != QDialog.Accepted:
            return
        carpeta = QFileDialog.getExistingDirectory(self.main, "¿En qué carpeta guardo las imágenes?",
                                                   os.path.dirname(self.path) if self.path else self.main.last_dir)
        if not carpeta:
            return
        rows, fmt, dpi, cal = d.filas(), d.fmt.currentData(), d.dpi.currentData(), d.cal.value()
        data, base = self.doc.tobytes(), safe_filename(self.base_name())

        def trabajo(prog):
            doc = pymupdf.open(stream=data, filetype="pdf")
            return herramientas.exportar_imagenes(doc, rows, carpeta, base, fmt, dpi, cal,
                                                  progreso=lambda k, n: prog(f"Imagen {k + 1} de {n}…"))

        def listo(rutas):
            self.main.last_dir = carpeta
            self.main.notify_saved(rutas[0], None, folder=True,
                                   extra=f"{len(rutas)} imagen{'es' if len(rutas) != 1 else ''} {fmt.upper()} · {dpi} ppp")
        run_task(self.main, "Guardando las imágenes…", trabajo, listo)

    # --- edición
    def fill_form(self, solo_xref=None):
        d = FormularioDialog(self, solo_xref)
        if d.exec() != QDialog.Accepted or not d.editores:
            return
        self._push_undo("Llenar formulario")
        n = d.aplicar()
        rows = sorted({c["pagina"] for c in herramientas.campos(self.doc)} | set(range(self.doc.page_count))
                      ) if d.aplanar.isChecked() else sorted({c[1]["pagina"] if isinstance(c[1], dict) else c[1][0]["pagina"]
                                                              for c in d.editores})
        self._after_change(self.selected_rows(), rerender=rows)
        self.main.flash(f"✦ Formulario actualizado ({n} campo{'s' if n != 1 else ''}).")

    # --- seguridad
    def security_dialog(self):
        d = SeguridadDialog(self)
        if d.exec() != QDialog.Accepted:
            return
        if d.quitar:
            self.seguridad = None
            self.main.flash("Se quitará la protección cuando guardes.")
        else:
            self.seguridad = d.result
            self.main.flash("🔒 Protegido: la contraseña y los permisos se aplican al guardar.")
        self.modified = True
        self.changed.emit()

    def metadata_dialog(self):
        d = MetadatosDialog(self)
        if d.exec() != QDialog.Accepted:
            return
        self._push_undo("Quitar metadatos")
        herramientas.quitar_metadatos(self.doc, d.c_autor.isChecked(), d.c_adj.isChecked(), d.c_js.isChecked())
        self._after_change(self.selected_rows(), rerender=[])
        self.main.flash("✦ Metadatos quitados. Se nota al guardar el archivo.")

    def redact_dialog(self):
        d = TacharDialog(self)
        if d.exec() != QDialog.Accepted:
            return
        el = d.elegidos()
        if not el:
            return
        self._push_undo("Marcar para tachar")
        for i, r, *_ in el:
            herramientas.marcar_tachado(self.doc[i], r)
        rows = sorted({i for i, *_ in el})
        self._after_change(self.selected_rows(), rerender=rows)
        if d.aplicar_ya.isChecked():
            self.undo_stack.pop()          # un solo paso de deshacer para todo
            self.apply_redactions(preguntar=False)
        else:
            self.main.flash(f"{len(el)} marca(s) listas. Revísalas y pulsa «Aplicar tachados» en el modo Editar.")


class Main21:

    def _build_tools21(self, tb, c):
        def mk(text, icon, slot, tip, shortcut=None, need=True):
            a = QAction(make_icon(icon) if icon else QIcon(), text, self)
            if icon:
                a.setProperty("icon_name", icon)
            a.triggered.connect(slot)
            a.setToolTip(tip)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
                self.addAction(a)
            a.setProperty("need_doc", need)
            return a
        self.a_scan = mk("Escanear", "scan", lambda: self.scan_dialog(),
                         "Escanear documentos o fotos con tu impresora (Ctrl+Mayús+D)", "Ctrl+Shift+D", need=False)
        self.a_scan_new = mk("Escanear a un documento nuevo…", "scan", lambda: self.scan_dialog("nuevo"),
                             "Lo escaneado se abre en una pestaña nueva", need=False)
        self.a_scan_add = mk("Escanear y agregar al documento abierto…", "scan", lambda: self.scan_dialog(None),
                             "Lo escaneado entra al documento abierto (después de la página seleccionada o al final)")
        self.a_crop = mk("Recortar márgenes…", "crop", c(lambda t: t.crop_dialog()), "Quitar bordes de las páginas")
        self.a_number = mk("Numerar páginas…", "number", c(lambda t: t.stamp_dialog("numerar")), "Poner el número de página")
        self.a_header = mk("Encabezado y pie de página…", "header", c(lambda t: t.stamp_dialog("encabezado")),
                           "Texto arriba y abajo de cada página")
        self.a_merge = mk("Unir una carpeta en un solo PDF…", "merge", self.merge_folder_dialog,
                          "Todos los PDF (y Word / Excel) de una carpeta en un solo documento", need=False)
        self.a_compare = mk("Comparar dos versiones…", "compare", self.compare_dialog,
                            "Ver lado a lado qué cambió entre dos versiones de un PDF", need=False)
        self.a_compress = mk("Comprimir un PDF…", "compress", self.compress_pdf,
                             "Hacer más liviano un PDF, viendo antes cuánto pesa cada opción", need=False)
        self.a_images = mk("PDF a imágenes (PNG / JPG)…", "image", c(lambda t: t.images_dialog()),
                           "Guardar cada página como una imagen")
        self.a_ocr = mk("Reconocer texto (OCR)…", "ocr", c(lambda t: t.ocr_dialog()),
                        "Hacer buscable un PDF escaneado")
        self.a_edit = mk("Editar", "pen", lambda: self.set_edit_mode(not (self.cur and self.cur.viewer.editing)),
                         "Anotar, resaltar, notas, editar texto, formularios y firma (Ctrl+Mayús+E)", "Ctrl+Shift+E")
        self.a_edit.setCheckable(True)
        self.a_form = mk("Llenar todo el formulario…", "form", c(lambda t: t.fill_form()), "Ver y llenar todos los campos")
        self.a_sign = mk("Firmar…", "sign", self.start_signing,
                         "Poner tu firma y firmar digitalmente el documento (pide tu PIN)")
        self.a_mis_firmas = mk("Mis firmas…", "sign", self.manage_signatures,
                               "Agregar, cambiar o borrar tus firmas y tu PIN", need=False)
        self.a_ver_firmas = mk("Ver firmas del documento…", "sign", self.verify_signatures,
                               "Revisar quién firmó y si el documento cambió después")
        self.a_save_signed = mk("Guardar firmado…", "sign", self.save_signed,
                                "Firmar digitalmente y guardar (cuando ya pusiste tu firma)")
        self.a_sec = mk("Contraseña y permisos…", "lock", c(lambda t: t.security_dialog()),
                        "Poner o quitar contraseña; permitir o no imprimir y copiar")
        self.a_meta = mk("Quitar metadatos…", "meta", c(lambda t: t.metadata_dialog()),
                         "Borrar autor, programa, fechas y otros datos escondidos")
        self.a_redact = mk("Tachar datos sensibles…", "redact", c(lambda t: t.redact_dialog()),
                           "Buscar y borrar de verdad nombres, cédulas, correos, teléfonos…")
        self.a_pdfa = mk("Guardar como PDF/A (archivo)…", "archive", self.save_pdfa,
                         "Versión para conservar a largo plazo (PDF/A-2b)")
        self.a_revista = mk("Exportar como revista web…", "magazine", self.export_magazine,
                            "Una revista que se pasa página por página, para tu sitio web o para compartir "
                            "(versiones para computador, celular y conexión lenta)")

    def _add_tool_buttons21(self, tb):
        def boton(text, icon, acciones, tip, default=None):
            b = QToolButton()
            a = default or QAction(make_icon(icon), text, self)
            if default is None:
                a.setProperty("icon_name", icon)
                a.setToolTip(tip)
                a.triggered.connect(lambda: b.showMenu())
            b.setDefaultAction(a)
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            m = QMenu(b)
            for x in acciones:
                if x is None:
                    m.addSeparator()
                else:
                    m.addAction(x)
            b.setMenu(m)
            b.setPopupMode(QToolButton.MenuButtonPopup if default is not None else QToolButton.InstantPopup)
            tb.addWidget(b)
            return b, a
        tb.addSeparator()
        self.b_pages, self.a_pages_menu = boton("Páginas", "crop", [self.a_crop, self.a_number, self.a_header],
                                                "Recortar márgenes, numerar, encabezado y pie")
        self.b_edit, _ = boton("Editar", "pen", [self.a_edit, None, self.a_form, self.a_sign, self.a_mis_firmas],
                               "", default=self.a_edit)
        self.b_sec, self.a_sec_menu = boton("Proteger", "lock", [self.a_sec, self.a_meta, self.a_redact, None,
                                                                  self.a_ver_firmas],
                                            "Contraseña, permisos, metadatos y tachar datos sensibles")

    def set_edit_mode(self, on):
        t = self.cur
        if t is None:
            self.a_edit.setChecked(False)
            return
        t.viewer.set_editing(on)
        self.a_edit.setChecked(on)
        if on:
            self.flash("Modo Editar: elige una herramienta en la barra de arriba de la página. Esc para salir.")
        self.update_ui()

    def update_ui21(self, t, sel):
        has = t is not None
        for a in (self.a_crop, self.a_number, self.a_header, self.a_images, self.a_ocr, self.a_edit, self.a_form,
                  self.a_sign, self.a_sec, self.a_meta, self.a_redact, self.a_pdfa, self.a_pages_menu, self.a_sec_menu,
                  self.a_ver_firmas, self.a_scan_add, self.a_revista):
            a.setEnabled(has)
        self.a_save_signed.setEnabled(bool(has and t.firmas_pendientes))
        self.a_edit.setChecked(bool(has and t.viewer.editing))

    def antes_de_guardar(self, t, firmando=False):
        if not firmando and t.firmas_pendientes:
            ans = QMessageBox.question(
                self, "Firmas sin aplicar",
                f"Pusiste {len(t.firmas_pendientes)} firma(s) que todavía no se han firmado. Para firmar, usa "
                "«Guardar firmado».\n\n¿Guardar ahora sin las firmas?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if ans != QMessageBox.Yes:
                return False
        if not firmando and t.firmado and t.modified:
            ans = QMessageBox.question(
                self, "Documento firmado",
                "Este documento tiene firmas digitales. Si guardas los cambios, las firmas dejan de valer: los "
                "lectores avisarán que el documento cambió después de firmarlo.\n\n¿Guardar igual?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if ans != QMessageBox.Yes:
                return False
        n = herramientas.tachados_pendientes(t.doc)
        if n:
            ans = QMessageBox.question(self, "Tachados sin aplicar",
                                       f"Hay {n} marca{'s' if n != 1 else ''} de «tachar datos» sin aplicar. "
                                       "Si guardas así, lo de debajo sigue en el archivo.\n\n¿Aplicarlas antes de guardar?",
                                       QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel, QMessageBox.Yes)
            if ans == QMessageBox.Cancel:
                return False
            if ans == QMessageBox.Yes:
                t.apply_redactions(preguntar=False)
        return True

    # --- entre documentos
    def merge_folder_dialog(self):
        carpeta = QFileDialog.getExistingDirectory(self, "Elegir la carpeta que quieres unir en un solo PDF", self.last_dir)
        if not carpeta:
            return
        d = UnirDialog(self, carpeta)
        if d.exec() != QDialog.Accepted:
            return
        rutas = d.rutas()
        marc = d.marc.isChecked()
        office = [p for p in rutas if is_convertible(p)]
        nombre = os.path.basename(os.path.normpath(carpeta)) + " (unido).pdf"

        def unir(finales):
            busy = BusyOverlay(self, f"Uniendo {len(finales)} archivos…")
            QApplication.processEvents()
            try:
                titulos = {v: os.path.splitext(os.path.relpath(k, carpeta))[0] for k, v in mapping.items()}
                doc, problemas = herramientas.unir(finales, raiz=carpeta, marcadores=marc,
                                                   abrir=lambda p: open_pdf_file(p, self), titulos=titulos)
            finally:
                busy.close_soft()
            if doc.page_count == 0:
                QMessageBox.warning(self, "Nada que unir", "No se pudo leer ningún archivo.")
                return
            t = self.add_tab(doc, None, nombre)
            t.modified = True
            self.update_ui()
            self.flash(f"✦ {len(finales) - len(problemas)} archivos unidos en {doc.page_count} páginas. "
                       "Guarda (Ctrl+S) para elegir dónde.")
            if problemas:
                self._report_errors(problemas)

        if not office:
            mapping = {}
            unir(rutas)
            return
        os.makedirs(TEMP_DIR, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix="olivia_unir_", dir=TEMP_DIR)
        mapping = {p: os.path.join(tmp, os.path.splitext(os.path.relpath(p, carpeta))[0].replace(os.sep, " - ")
                                   + ".pdf") for p in office}

        def done(results):
            failed = {r[0]: r[3] for r in results if r[3]}
            finales = [mapping.get(p, p) for p in rutas if p not in failed]
            self._report_errors(list(failed.items()))
            if finales:
                unir(finales)
        self.run_conversion(list(mapping.items()), done, nivel="equilibrado")

    def compare_dialog(self):
        a_doc, a_name = None, None
        if self.cur is not None:
            box = QMessageBox(self)
            box.setWindowTitle("Comparar versiones")
            box.setText(f"¿Comparo «{self.cur.name}» (tal como está ahora) con otra versión?")
            b_yes = box.addButton("Sí, elegir la otra versión…", QMessageBox.AcceptRole)
            b_two = box.addButton("Elegir dos archivos…", QMessageBox.ActionRole)
            box.addButton("Cancelar", QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is b_yes:
                a_doc = pymupdf.open(stream=self.cur.doc.tobytes(), filetype="pdf")
                a_name = self.cur.name
            elif box.clickedButton() is not b_two:
                return
        if a_doc is None:
            p, _ = QFileDialog.getOpenFileName(self, "Versión A (la anterior)", self.last_dir, "Documentos PDF (*.pdf)")
            if not p:
                return
            a_doc = open_pdf_file(p, self)
            a_name = os.path.basename(p)
            if a_doc is None:
                return
        p, _ = QFileDialog.getOpenFileName(self, "Versión B (la nueva)", self.last_dir, "Documentos PDF (*.pdf)")
        if not p:
            return
        b_doc = open_pdf_file(p, self)
        if b_doc is None:
            return
        b_name = os.path.basename(p)
        da, db = a_doc.tobytes(), b_doc.tobytes()

        def trabajo(prog):
            A = pymupdf.open(stream=da, filetype="pdf")
            B = pymupdf.open(stream=db, filetype="pdf")
            return herramientas.comparar(A, B, progreso=lambda k, n: prog(f"Comparando la página {k + 1} de {n}…"))

        def listo(res):
            A = pymupdf.open(stream=da, filetype="pdf")
            B = pymupdf.open(stream=db, filetype="pdf")
            self._compare_win = CompareWindow(self, A, B, a_name, b_name, res)
            self._compare_win.exec()
        run_task(self, "Comparando las dos versiones…", trabajo, listo)

    # --- conversión
    def compress_pdf(self):
        if self.cur is None:
            p, _ = QFileDialog.getOpenFileName(self, "Elegir el PDF que quieres comprimir", self.last_dir,
                                               "Documentos PDF (*.pdf)")
            if not p:
                return
            self.open_paths([p])
            if self.cur is None:
                return
        self.reduce_current()

    # --- salida
    def save_pdfa(self):
        t = self.cur
        if t is None:
            return
        if not self.antes_de_guardar(t):
            return
        if t.seguridad:
            QMessageBox.information(self, "PDF/A sin contraseña",
                                    "El formato PDF/A no admite contraseña: esta copia se guarda sin protección. "
                                    "Tu documento abierto conserva la protección para cuando lo guardes normal.")
        start = os.path.dirname(t.path) if t.path else self.last_dir
        sug = os.path.join(start, safe_filename(t.base_name() + " (PDF-A)")[:150] + ".pdf")
        path, _ = QFileDialog.getSaveFileName(self, "Guardar como PDF/A", sug, "Documento PDF/A (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        data = t.doc.tobytes()
        meta = t.doc.metadata or {}
        titulo = meta.get("title") or t.base_name()

        def trabajo(prog):
            return herramientas.a_pdfa(data, titulo=titulo, progreso=prog)

        def listo(res):
            out, informe, avisos = res
            try:
                with open(path + ".tmp", "wb") as f:
                    f.write(out)
                os.replace(path + ".tmp", path)
            except Exception as ex:
                QMessageBox.critical(self, "No se pudo guardar", str(ex))
                return
            self.last_dir = os.path.dirname(path)
            self.notify_saved(path, None, extra=f"PDF/A-2b · {human_size(len(out))}")
            PdfaInforme(self, path, informe, avisos).exec()
        run_task(self, "Preparando la versión de archivo (PDF/A)…", trabajo, listo)


# ---------------------------------------------------------------------------
# Olivia 2.2 — Mis firmas: administrar firmas, PIN, firmar digitalmente y verificar
# ---------------------------------------------------------------------------
def _png_a_pixmap(data, alto=None):
    pm = QPixmap()
    pm.loadFromData(data)
    if alto and not pm.isNull():
        pm = pm.scaledToHeight(alto, Qt.SmoothTransformation)
    return pm


def _almacen():
    return firmas.Almacen()


class ConfigurarFirmaDialog(FadeDialog):
    """Primera vez: datos para el certificado y PIN personal."""
    def __init__(self, main):
        super().__init__(main)
        self.setWindowTitle("Configurar mis firmas")
        self.setMinimumWidth(540)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Configurar mis firmas"))
        head = QHBoxLayout()
        cat = QLabel()
        cat.setPixmap(asset_pixmap("olivia_head", 58))
        head.addWidget(cat)
        head.addWidget(_nota(
            "Olivia va a crear tu certificado de firma (queda solo en este equipo, en tu sesión de Windows) "
            "y a guardar tus firmas protegidas con un PIN. Con eso, los PDF que firmes se ven como firmados "
            "por ti en cualquier lector, y si alguien los cambia después, se nota."), 1)
        lay.addLayout(head)
        g = QGridLayout()
        self.nombre = QLineEdit()
        self.nombre.setPlaceholderText("Como quieres que aparezca en la firma")
        self.correo = QLineEdit()
        self.correo.setPlaceholderText("Opcional")
        self.cargo = QLineEdit()
        self.cargo.setPlaceholderText("Opcional: empresa, entidad o cargo")
        self.pin1, self.pin2 = QLineEdit(), QLineEdit()
        for e in (self.pin1, self.pin2):
            e.setEchoMode(QLineEdit.Password)
            e.setMaxLength(8)
            e.setPlaceholderText("4 a 8 números")
        g.addWidget(QLabel("Nombre completo"), 0, 0)
        g.addWidget(self.nombre, 0, 1)
        g.addWidget(QLabel("Correo"), 1, 0)
        g.addWidget(self.correo, 1, 1)
        g.addWidget(QLabel("Entidad o cargo"), 2, 0)
        g.addWidget(self.cargo, 2, 1)
        g.addWidget(QLabel("PIN"), 3, 0)
        g.addWidget(self.pin1, 3, 1)
        g.addWidget(QLabel("Repite el PIN"), 4, 0)
        g.addWidget(self.pin2, 4, 1)
        lay.addLayout(g)
        self.entiendo = QCheckBox("Entiendo que si olvido el PIN no se puede recuperar (tendría que empezar de nuevo)")
        lay.addWidget(self.entiendo)
        self.error = QLabel()
        self.error.setStyleSheet(f"color: {VERMILION};")
        lay.addWidget(self.error)
        bb = QDialogButtonBox()
        ok = bb.addButton("Crear mi certificado", QDialogButtonBox.AcceptRole)
        ok.setObjectName("primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.sesion = None

    def _ok(self):
        if not self.nombre.text().strip():
            self.error.setText("Escribe tu nombre completo.")
            return
        if not firmas.pin_valido(self.pin1.text()):
            self.error.setText("El PIN debe tener entre 4 y 8 números.")
            return
        if self.pin1.text() != self.pin2.text():
            self.error.setText("Los dos PIN no son iguales.")
            return
        if not self.entiendo.isChecked():
            self.error.setText("Marca la casilla de que entiendes lo del PIN.")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.sesion = _almacen().crear(self.nombre.text(), self.pin1.text(), self.correo.text(), self.cargo.text())
            vieja = _firma_guardada()
            if vieja:            # la firma «recordada» de la 2.1 pasa al almacén protegido
                self.sesion.agregar("Firma anterior", vieja, "imagen")
                from PySide6.QtCore import QSettings
                QSettings("the empire", "Olivia").remove("firma")
        except Exception as ex:
            QApplication.restoreOverrideCursor()
            self.error.setText(f"No se pudo crear: {ex}")
            return
        QApplication.restoreOverrideCursor()
        self.accept()


class PinDialog(FadeDialog):
    def __init__(self, main, motivo="Escribe tu PIN para usar tus firmas."):
        super().__init__(main)
        self.main = main
        self.setWindowTitle("PIN")
        self.setMinimumWidth(400)
        self.sesion = None
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Tu PIN"))
        p = _almacen().perfil() or {}
        lay.addWidget(QLabel(f"<b>{p.get('nombre', '')}</b>"))
        lay.addWidget(_nota(motivo))
        self.pin = QLineEdit()
        self.pin.setEchoMode(QLineEdit.Password)
        self.pin.setMaxLength(8)
        self.pin.setPlaceholderText("PIN")
        self.pin.returnPressed.connect(self._ok)
        lay.addWidget(self.pin)
        self.error = QLabel()
        self.error.setStyleSheet(f"color: {VERMILION};")
        lay.addWidget(self.error)
        olv = QPushButton("¿Olvidaste tu PIN?")
        olv.setObjectName("link")
        olv.clicked.connect(self._olvido)
        lay.addWidget(olv, 0, Qt.AlignLeft)
        bb = QDialogButtonBox()
        ok = bb.addButton("Continuar", QDialogButtonBox.AcceptRole)
        ok.setObjectName("primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.pin.setFocus()

    def _ok(self):
        try:
            self.sesion = _almacen().abrir(self.pin.text())
        except firmas.Bloqueado as ex:
            self.error.setText(str(ex))
            return
        except firmas.PinIncorrecto as ex:
            self.error.setText(str(ex))
            self.pin.selectAll()
            return
        self.accept()

    def _olvido(self):
        ans = QMessageBox.question(
            self, "Empezar de nuevo",
            "El PIN no se puede recuperar: es lo que protege tus firmas.\n\n"
            "Puedes empezar de nuevo: se borran tus firmas guardadas y tu certificado, y creas unos nuevos. "
            "Los PDF que ya firmaste siguen firmados.\n\n¿Empezar de nuevo?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if ans == QMessageBox.Yes:
            _almacen().borrar_todo()
            self.main.sesion_firma = None
            self.reject()
            QTimer.singleShot(0, self.main.manage_signatures)


# ᓚᘏᗢ  tus firmas, bajo llave · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
class MisFirmasDialog(FadeDialog):
    """Administrador de firmas. En modo «elegir» devuelve la firma con la que se va a firmar."""
    def __init__(self, main, sesion, elegir=False):
        super().__init__(main)
        self.main, self.s, self.elegir = main, sesion, elegir
        self.elegida = None
        self.setWindowTitle("Mis firmas")
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Mis firmas"))
        p = sesion.perfil()
        info, _ = sesion.certificado()
        head = QLabel(f"<b>{p['nombre']}</b>" + (f" · {p['correo']}" if p.get('correo') else "")
                      + (f" · {p['cargo']}" if p.get('cargo') else "")
                      + f"<br><span style='color:{MUTED}'>Certificado de firma vigente hasta "
                        f"{info['hasta']:%d/%m/%Y} · huella {info['huella'][:23]}</span>")
        head.setWordWrap(True)
        lay.addWidget(head)
        self.lista = QListWidget()
        self.lista.setObjectName("results")
        self.lista.setIconSize(QSize(220, 70))
        self.lista.itemDoubleClicked.connect(lambda _: self._usar() if elegir else self._renombrar())
        lay.addWidget(self.lista, 1)
        acc = QHBoxLayout()
        for texto, fn in (("+ Agregar firma", self._agregar), ("Renombrar", self._renombrar),
                          ("Usar por defecto", self._predeterminar), ("Borrar", self._borrar)):
            b = QPushButton(texto)
            b.clicked.connect(fn)
            acc.addWidget(b)
        acc.addStretch()
        lay.addLayout(acc)
        mas = QHBoxLayout()
        for texto, fn in (("Cambiar PIN", self._cambiar_pin), ("Exportar mi certificado…", self._exportar),
                          ("Empezar de nuevo…", self._reiniciar)):
            b = QPushButton(texto)
            b.setObjectName("link")
            b.clicked.connect(fn)
            mas.addWidget(b)
        mas.addStretch()
        lay.addLayout(mas)
        bb = QDialogButtonBox()
        if elegir:
            self.ok = bb.addButton("Firmar con esta", QDialogButtonBox.AcceptRole)
            self.ok.setObjectName("primary")
            bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
            bb.accepted.connect(self._usar)
        else:
            c = bb.addButton("Cerrar", QDialogButtonBox.AcceptRole)
            c.setObjectName("primary")
            bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.llenar()

    def llenar(self, elegir_id=None):
        self.lista.clear()
        pred = self.s.predeterminada()
        for f in self.s.firmas():
            try:
                pm = _png_a_pixmap(self.s.imagen(f["id"]), 70)
            except Exception:
                pm = QPixmap()
            it = QListWidgetItem(QIcon(pm), f"{f['nombre']}" + ("   ★ por defecto" if f["id"] == pred else ""))
            it.setData(Qt.UserRole, f["id"])
            self.lista.addItem(it)
            if f["id"] == (elegir_id or pred):
                self.lista.setCurrentItem(it)
        if not self.lista.count():
            it = QListWidgetItem("Todavía no tienes firmas. Pulsa «+ Agregar firma».")
            it.setFlags(Qt.NoItemFlags)
            self.lista.addItem(it)
        if self.elegir:
            self.ok.setEnabled(bool(self.s.firmas()))

    def _actual(self):
        it = self.lista.currentItem()
        return it.data(Qt.UserRole) if it is not None else None

    def _agregar(self):
        d = FirmaDialog(self.main)
        if d.exec() != QDialog.Accepted or not d.data:
            return
        fid = self.s.agregar(d.nombre_firma(), d.data, d.tipo)
        self.llenar(fid)

    def _renombrar(self):
        fid = self._actual()
        if not fid:
            return
        actual = next((f["nombre"] for f in self.s.firmas() if f["id"] == fid), "")
        n, ok = QInputDialog.getText(self, "Renombrar", "Nombre de esta firma:", QLineEdit.Normal, actual)
        if ok and n.strip():
            self.s.renombrar(fid, n)
            self.llenar(fid)

    def _predeterminar(self):
        fid = self._actual()
        if fid:
            self.s.predeterminar(fid)
            self.llenar(fid)

    def _borrar(self):
        fid = self._actual()
        if not fid:
            return
        if QMessageBox.question(self, "Borrar firma", "¿Borrar esta firma de tu equipo? Los PDF que ya firmaste "
                                "con ella no cambian.", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.s.borrar(fid)
            self.llenar()

    def _cambiar_pin(self):
        n1, ok = QInputDialog.getText(self, "Cambiar PIN", "PIN nuevo (4 a 8 números):", QLineEdit.Password)
        if not ok:
            return
        n2, ok = QInputDialog.getText(self, "Cambiar PIN", "Repite el PIN nuevo:", QLineEdit.Password)
        if not ok:
            return
        if n1 != n2 or not firmas.pin_valido(n1):
            QMessageBox.warning(self, "Cambiar PIN", "Los PIN no coinciden o no tienen entre 4 y 8 números.")
            return
        self.s.cambiar_pin(n1)
        self.main.flash("✦ PIN cambiado.")

    def _exportar(self):
        ca = _almacen().autoridad()
        if not ca:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar mi certificado", os.path.join(
            self.main.last_dir, safe_filename("Certificado de firma - " + self.s.perfil()["nombre"]) + ".cer"),
            "Certificado (*.cer)")
        if not path:
            return
        with open(path, "wb") as f:
            f.write(ca)
        QMessageBox.information(
            self, "Certificado exportado",
            "Este archivo es público: no permite firmar, solo reconocer tus firmas.\n\n"
            "Si se lo das a alguien (o lo usas en otro equipo), en Adobe Acrobat se agrega una vez en "
            "Preferencias > Firmas > Identidades y certificados de confianza > Importar, marcando "
            "«Usar este certificado como raíz de confianza». Desde ahí, tus firmas se ven en verde.")

    def _reiniciar(self):
        if QMessageBox.question(self, "Empezar de nuevo",
                                "Se borran todas tus firmas guardadas y tu certificado. Los PDF ya firmados siguen "
                                "firmados, pero el certificado nuevo será otro.\n\n¿Seguro?",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        _almacen().borrar_todo()
        self.main.sesion_firma = None
        self.reject()

    def _usar(self):
        fid = self._actual() or self.s.predeterminada()
        if not fid:
            return
        self.elegida = fid
        self.accept()


class ConfirmarFirmaDialog(FadeDialog):
    def __init__(self, main, tab, nombre, n, paginas, ya_firmado=False):
        super().__init__(main)
        self.setWindowTitle("Firmar el documento")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Firmar el documento"))
        pags = ", ".join(str(p + 1) for p in paginas)
        txt = (f"Vas a firmar <b>{tab.name}</b> como <b>{nombre}</b>.<br>"
               f"{n} firma{'s' if n != 1 else ''} en la{'s' if len(paginas) != 1 else ''} "
               f"página{'s' if len(paginas) != 1 else ''} {pags}.")
        lb = QLabel(txt)
        lb.setWordWrap(True)
        lay.addWidget(lb)
        if ya_firmado:
            lay.addWidget(_nota("Este documento ya tenía firmas: la tuya se agrega sin tocar las anteriores."))
        from PySide6.QtCore import QSettings
        st = QSettings("the empire", "Olivia")
        g = QGridLayout()
        self.motivo = QLineEdit(st.value("firma_motivo", "Firma del documento"))
        self.lugar = QLineEdit(st.value("firma_lugar", ""))
        self.lugar.setPlaceholderText("Ciudad (opcional)")
        g.addWidget(QLabel("Motivo"), 0, 0)
        g.addWidget(self.motivo, 0, 1)
        g.addWidget(QLabel("Lugar"), 1, 0)
        g.addWidget(self.lugar, 1, 1)
        lay.addLayout(g)
        lay.addWidget(_nota("Se guarda una copia nueva («… (firmado).pdf»). Después de firmar, cualquier cambio "
                            "al archivo hace que los lectores avisen que ya no es el mismo que firmaste."))
        bb = QDialogButtonBox()
        ok = bb.addButton("Firmar y guardar…", QDialogButtonBox.AcceptRole)
        ok.setObjectName("primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _ok(self):
        from PySide6.QtCore import QSettings
        st = QSettings("the empire", "Olivia")
        st.setValue("firma_motivo", self.motivo.text())
        st.setValue("firma_lugar", self.lugar.text())
        self.accept()


class VerFirmasDialog(FadeDialog):
    def __init__(self, main, nombre, resultado, nota=""):
        super().__init__(main)
        self.setWindowTitle("Firmas del documento")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Firmas del documento"))
        lay.addWidget(QLabel(f"<b>{nombre}</b>"))
        if nota:
            lay.addWidget(_nota(nota))
        if not resultado:
            lay.addWidget(QLabel("Este documento no tiene firmas digitales."))
        for r in resultado:
            ok = r["intacta"]
            color = "#2E7D4F" if ok else VERMILION
            estado = ("✓ Íntegra: el documento no ha cambiado desde esta firma." if ok else
                      "✗ El documento cambió después de esta firma (o la firma está dañada).")
            quien = ("Firmada con tu certificado." if r["tuya"] else
                     "Certificado de otra persona: Olivia confirma que no cambió, pero no puede confirmar quién es "
                     "(para eso hay que confiar en su certificado).")
            fecha = r["fecha"].strftime("%d/%m/%Y %H:%M") if r["fecha"] else "—"
            extra = " · ".join(x for x in (r["motivo"], r["lugar"]) if x)
            card = QLabel(f"<b>{r['firmante'] or 'Firmante desconocido'}</b> · {fecha}"
                          + (f"<br><span style='color:{MUTED}'>{extra}</span>" if extra else "")
                          + f"<br><span style='color:{color}'><b>{estado}</b></span><br>{quien}"
                          + (f"<br><span style='color:{MUTED}'>{r['detalle']}</span>" if r['detalle'] else ""))
            card.setWordWrap(True)
            card.setObjectName("sizeOption")
            card.setMargin(10)
            lay.addWidget(card)
        _botones(self, lay, "Cerrar", cancel=None)


class Firmas22:
    """Comportamiento de firmas en la ventana principal."""
    sesion_firma = None
    sesion_hora = 0.0
    firma_elegida = None
    _pm_cache = None

    def _sesion(self, motivo="Escribe tu PIN para usar tus firmas."):
        alm = _almacen()
        if not alm.existe():
            d = ConfigurarFirmaDialog(self)
            if d.exec() != QDialog.Accepted or d.sesion is None:
                return None
            self.sesion_firma, self.sesion_hora = d.sesion, time.time()
            return d.sesion
        if self.sesion_firma is not None and time.time() - self.sesion_hora < 300:
            self.sesion_hora = time.time()
            return self.sesion_firma
        d = PinDialog(self, motivo)
        if d.exec() != QDialog.Accepted or d.sesion is None:
            return None
        self.sesion_firma, self.sesion_hora = d.sesion, time.time()
        return d.sesion

    def manage_signatures(self):
        s = self._sesion("Escribe tu PIN para ver y administrar tus firmas.")
        if s is None:
            return
        MisFirmasDialog(self, s).exec()

    def signature_pixmap(self, fid):
        if self._pm_cache is None:
            self._pm_cache = {}
        if fid not in self._pm_cache and self.sesion_firma is not None:
            try:
                self._pm_cache[fid] = _png_a_pixmap(self.sesion_firma.imagen(fid))
            except Exception:
                self._pm_cache[fid] = QPixmap()
        return self._pm_cache.get(fid)

    def start_signing(self):
        t = self.cur
        if t is None:
            return
        s = self._sesion("Escribe tu PIN para firmar.")
        if s is None:
            return
        if not s.firmas():
            d = FirmaDialog(self)
            if d.exec() != QDialog.Accepted or not d.data:
                return
            s.agregar(d.nombre_firma(), d.data, d.tipo)
        d = MisFirmasDialog(self, s, elegir=True)
        if d.exec() != QDialog.Accepted or not d.elegida:
            return
        self.firma_elegida = d.elegida
        self._pm_cache = {}
        self.set_edit_mode(True)
        t.viewer.set_tool("firma")
        self.flash("Haz clic (o arrastra un recuadro) donde va la firma. Luego «Guardar firmado».")

    def verify_signatures(self):
        t = self.cur
        if t is None:
            return
        nota = ""
        if t.path and os.path.exists(t.path):
            with open(t.path, "rb") as f:
                data = f.read()
            if t.modified:
                nota = "Se revisa el archivo tal como está guardado (los cambios sin guardar no cuentan)."
        else:
            data = t.doc.tobytes()
        pw = (t.seguridad or {}).get("abrir") or (t.seguridad or {}).get("duenio")
        try:
            res = firmas.verificar(data, _almacen().autoridad(), password=pw)
        except Exception as ex:
            QMessageBox.warning(self, "No se pudieron revisar las firmas", str(ex))
            return
        VerFirmasDialog(self, t.name, res, nota).exec()

    def save_signed(self):
        t = self.cur
        if t is None or not t.firmas_pendientes:
            self.flash("Primero pon tu firma en la página (Editar > Firmar).", error=True)
            return
        if not self.antes_de_guardar(t, firmando=True):
            return
        s = self._sesion("Escribe tu PIN para firmar.")
        if s is None:
            return
        ya_firmado = bool(t.firmado)
        data = None
        if ya_firmado and t.path and os.path.exists(t.path) and not t.modified:
            with open(t.path, "rb") as f:
                data = f.read()          # se firma encima del archivo original: las firmas anteriores siguen
        elif ya_firmado:
            if QMessageBox.question(
                    self, "El documento cambió",
                    "Este documento ya tenía firmas y le hiciste cambios. Si lo firmas así, las firmas anteriores "
                    "dejarán de valer (los lectores dirán que el documento cambió después de firmarlo).\n\n¿Seguir?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
            ya_firmado = False
        paginas = sorted({p for p, _, _ in t.firmas_pendientes})
        d = ConfirmarFirmaDialog(self, t, s.perfil()["nombre"], len(t.firmas_pendientes), paginas, ya_firmado)
        if d.exec() != QDialog.Accepted:
            return
        motivo, lugar = d.motivo.text().strip(), d.lugar.text().strip()
        start = os.path.dirname(t.path) if t.path else self.last_dir
        base = t.base_name()
        if not base.endswith("(firmado)"):
            base += " (firmado)"
        path, _ = QFileDialog.getSaveFileName(self, "Guardar el documento firmado",
                                              os.path.join(start, safe_filename(base)[:150] + ".pdf"),
                                              "Documento PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        if data is None:
            data = t.doc.tobytes(garbage=3, deflate=True)
        colocaciones = list(t.firmas_pendientes)
        seg = dict(t.seguridad) if t.seguridad else None

        def trabajo(prog):
            return s.firmar_pdf(data, colocaciones, motivo=motivo, lugar=lugar, cifrado=seg, progreso=prog)

        def listo(out):
            try:
                with open(path + ".tmp", "wb") as f:
                    f.write(out)
                os.replace(path + ".tmp", path)
            except Exception as ex:
                QMessageBox.critical(self, "No se pudo guardar", str(ex))
                return
            doc = pymupdf.open(stream=out, filetype="pdf")
            if doc.needs_pass and seg:
                doc.authenticate(seg.get("duenio") or seg.get("abrir") or "")
            t.doc = pymupdf.open(stream=doc.tobytes(), filetype="pdf")
            t.pixmaps = [None] * t.doc.page_count
            t.path, t.name = path, os.path.basename(path)
            t.firmas_pendientes = []
            t.firmado = True
            t.undo_stack.clear()
            t.redo_stack.clear()
            t.rebuild_items()
            t.render_all()
            t.modified = False
            t.viewer.edit_bar.update_state()
            self.set_edit_mode(False)
            self.update_ui()
            self.last_dir = os.path.dirname(path)
            self.notify_saved(path, None, extra=f"Firmado digitalmente por {s.perfil()['nombre']}")
        run_task(self, "Olivia está firmando el documento…", trabajo, listo,
                 on_fail=lambda m: QMessageBox.warning(self, "No se pudo firmar", m))


# ---------------------------------------------------------------------------
# Olivia 2.3 — Escanear (WIA de Windows: sirve con los controladores de Canon y de casi cualquier escáner)
# ---------------------------------------------------------------------------
def _pil_a_pixmap(img, max_lado=None):
    im = img
    if max_lado and max(im.width, im.height) > max_lado:
        f = max_lado / max(im.width, im.height)
        im = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))))
    if im.mode == "1":
        im = im.convert("L")
    if im.mode == "L":
        data = im.tobytes()
        q = QImage(data, im.width, im.height, im.width, QImage.Format_Grayscale8).copy()
    else:
        im = im.convert("RGB")
        data = im.tobytes()
        q = QImage(data, im.width, im.height, im.width * 3, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(q)


class VistaPrevia(QLabel):
    """La vista previa del vidrio. Arrastrando se marca el área a escanear."""
    areaCambiada = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("miniPreview")
        self.setMinimumSize(300, 400)
        self.setAlignment(Qt.AlignCenter)
        self.setMouseTracking(True)
        self.vidrio_mm = escaner.VIDRIO_CARTA_MM
        self.img = None            # vista previa (PIL) del vidrio completo
        self.area = None           # (x, y, w, h) en mm, o None = todo
        self._a = None
        self._b = None
        self.setText("Pulsa «Vista previa» para ver lo que hay sobre el vidrio.\n\n"
                     "Después puedes arrastrar aquí para escanear solo una parte.")
        self.setWordWrap(True)

    def poner(self, img):
        self.img = img
        self.setText("")
        self.update()

    def _marco(self):
        """Rectángulo (en pantalla) que ocupa el vidrio."""
        vw, vh = self.vidrio_mm
        m = 12
        z = min((self.width() - 2 * m) / vw, (self.height() - 2 * m) / vh)
        w, h = vw * z, vh * z
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h), z

    def _a_mm(self, pos):
        r, z = self._marco()
        x = min(max(pos.x(), r.left()), r.right())
        y = min(max(pos.y(), r.top()), r.bottom())
        return (x - r.left()) / z, (y - r.top()) / z

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._a = self._b = self._a_mm(e.position())
            self.update()

    def mouseMoveEvent(self, e):
        r, _ = self._marco()
        self.setCursor(Qt.CrossCursor if r.contains(e.position()) else Qt.ArrowCursor)
        if self._a is not None:
            self._b = self._a_mm(e.position())
            self.update()

    def mouseReleaseEvent(self, e):
        if self._a is None:
            return
        (x0, y0), (x1, y1) = self._a, self._b
        self._a = self._b = None
        if abs(x1 - x0) > 8 and abs(y1 - y0) > 8:
            self.area = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            self.areaCambiada.emit()
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.text():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r, z = self._marco()
        p.fillRect(r, QColor("#FFFFFF"))
        if self.img is not None:
            p.drawPixmap(r, _pil_a_pixmap(self.img, 1400), QRectF(0, 0, *(lambda pm: (pm.width(), pm.height()))(
                _pil_a_pixmap(self.img, 1400))))
        p.setPen(QPen(QColor(LINE), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(r)
        area = self.area
        if self._a is not None and self._b is not None:
            (x0, y0), (x1, y1) = self._a, self._b
            area = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
        if area:
            x, y, w, h = area
            q = QRectF(r.left() + x * z, r.top() + y * z, w * z, h * z)
            sombra = QColor(0, 0, 0, 70)
            for s in (QRectF(r.left(), r.top(), r.width(), q.top() - r.top()),
                      QRectF(r.left(), q.bottom(), r.width(), r.bottom() - q.bottom()),
                      QRectF(r.left(), q.top(), q.left() - r.left(), q.height()),
                      QRectF(q.right(), q.top(), r.right() - q.right(), q.height())):
                p.fillRect(s, sombra)
            p.setPen(QPen(QColor(GOLD), 2, Qt.DashLine))
            p.drawRect(q)
            f = QFont()
            f.setPixelSize(11)
            p.setFont(f)
            p.setPen(QColor(GOLD))
            p.drawText(QRectF(q.left(), q.bottom() + 2, 260, 16), Qt.AlignLeft,
                       f"{w / 10:.1f} × {h / 10:.1f} cm")
        p.end()


# ᓚᘏᗢ  lo que trae el escáner · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
class EscanerDialog(FadeDialog):
    """Escanear: ajustes, vista previa, varias páginas y a dónde va el resultado."""
    DESTINOS = [("nuevo", "Abrir en Olivia como documento nuevo"),
                ("fin", "Agregar al documento abierto, al final"),
                ("despues", "Agregar al documento abierto, después de la página seleccionada"),
                ("inicio", "Agregar al documento abierto, al inicio")]

    def __init__(self, main, destino="nuevo"):
        super().__init__(main)
        self.main = main
        self.setWindowTitle("Escanear")
        scr = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1240, int(scr.width() * 0.92)), min(820, int(scr.height() * 0.9)))
        self.paginas = []          # [(imagen PIL, dpi)]
        self.resultado = None
        self._hilo = None
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Escanear"))
        cuerpo = QHBoxLayout()
        lay.addLayout(cuerpo, 1)

        # --- ajustes
        aj = QVBoxLayout()
        aj.setSpacing(6)
        fila = QHBoxLayout()
        self.cb_esc = QComboBox()
        self.cb_esc.setMinimumWidth(220)
        b_buscar = QPushButton("Buscar")
        b_buscar.setToolTip("Volver a buscar escáneres conectados")
        b_buscar.clicked.connect(self.buscar)
        fila.addWidget(self.cb_esc, 1)
        fila.addWidget(b_buscar)
        aj.addWidget(QLabel("<b>Escáner</b>"))
        aj.addLayout(fila)
        g = QGridLayout()
        self.cb_modo = QComboBox()
        for t, k in escaner.MODOS:
            self.cb_modo.addItem(t, k)
        self.cb_dpi = QComboBox()
        for d in escaner.RESOLUCIONES:
            self.cb_dpi.addItem(f"{d} ppp" + {150: " · pantalla", 300: " · documentos", 600: " · fotos"}.get(d, ""), d)
        self.cb_dpi.setCurrentIndex(escaner.RESOLUCIONES.index(300))
        self.cb_tam = QComboBox()
        for t, v in escaner.TAMANOS:
            self.cb_tam.addItem(t, v)
        self.cb_tam.addItem("Lo que marque en la vista previa", "marcado")
        self.cb_tam.setCurrentIndex(1)
        g.addWidget(QLabel("Color"), 0, 0)
        g.addWidget(self.cb_modo, 0, 1)
        g.addWidget(QLabel("Resolución"), 1, 0)
        g.addWidget(self.cb_dpi, 1, 1)
        g.addWidget(QLabel("Tamaño"), 2, 0)
        g.addWidget(self.cb_tam, 2, 1)
        self.sl_brillo = QSlider(Qt.Horizontal)
        self.sl_contraste = QSlider(Qt.Horizontal)
        for s in (self.sl_brillo, self.sl_contraste):
            s.setRange(-100, 100)
            s.setValue(0)
        g.addWidget(QLabel("Brillo"), 3, 0)
        g.addWidget(self.sl_brillo, 3, 1)
        g.addWidget(QLabel("Contraste"), 4, 0)
        g.addWidget(self.sl_contraste, 4, 1)
        aj.addLayout(g)
        self.ck_mejorar = QCheckBox("Mejorar documento (fondo más blanco)")
        self.ck_mejorar.setChecked(True)
        self.ck_recorte = QCheckBox("Quitar el borde vacío alrededor")
        aj.addWidget(self.ck_mejorar)
        aj.addWidget(self.ck_recorte)
        aj.addSpacing(6)
        self.b_previa = QPushButton(make_icon("fit"), " Vista previa")
        self.b_previa.clicked.connect(self.vista_previa)
        self.b_escanear = QPushButton(make_icon("scan", "#FFFFFF"), " Escanear página")
        self.b_escanear.setObjectName("primary")
        self.b_escanear.clicked.connect(self.escanear)
        aj.addWidget(self.b_previa)
        aj.addWidget(self.b_escanear)
        b_win = QPushButton("Usar el cuadro de escaneo de Windows…")
        b_win.setObjectName("link")
        b_win.setToolTip("Plan B: el cuadro propio de Windows, por si el escáner no acepta algún ajuste")
        b_win.clicked.connect(self.dialogo_windows)
        aj.addWidget(b_win, 0, Qt.AlignLeft)
        b_img = QPushButton("Agregar una imagen ya escaneada…")
        b_img.setObjectName("link")
        b_img.clicked.connect(self.agregar_imagen)
        aj.addWidget(b_img, 0, Qt.AlignLeft)
        self.estado = _nota("")
        aj.addWidget(self.estado)
        aj.addStretch()
        izq = QWidget()
        izq.setLayout(aj)
        izq.setFixedWidth(300)
        cuerpo.addWidget(izq)

        # --- vista previa
        self.previa = VistaPrevia()
        self.previa.areaCambiada.connect(lambda: self.cb_tam.setCurrentIndex(self.cb_tam.count() - 1))
        self.cb_tam.currentIndexChanged.connect(self._tam_cambiado)
        cuerpo.addWidget(self.previa, 1)

        # --- páginas escaneadas
        der = QVBoxLayout()
        self.lb_pags = QLabel("<b>Páginas escaneadas</b>")
        der.addWidget(self.lb_pags)
        self.lista = QListWidget()
        self.lista.setObjectName("results")
        self.lista.setViewMode(QListWidget.IconMode)
        self.lista.setIconSize(QSize(110, 140))
        self.lista.setGridSize(QSize(130, 172))
        self.lista.setMovement(QListWidget.Snap)
        self.lista.setDragDropMode(QAbstractItemView.InternalMove)
        self.lista.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.lista.setResizeMode(QListWidget.Adjust)
        self.lista.setWordWrap(True)
        self.lista.model().rowsMoved.connect(lambda *a: QTimer.singleShot(0, self._reordenado))
        self.lista.itemDoubleClicked.connect(self._ver_pagina)
        der.addWidget(self.lista, 1)
        acc = QHBoxLayout()
        for icono, tip, fn in (("rotate_left", "Girar a la izquierda", lambda: self._girar(-90)),
                               ("rotate", "Girar a la derecha", lambda: self._girar(90)),
                               ("delete", "Quitar la página", self._quitar)):
            b = QToolButton()
            if icono == "rotate_left":
                from PySide6.QtGui import QTransform
                b.setIcon(QIcon(make_icon("rotate").pixmap(22, 22).transformed(QTransform().scale(-1, 1))))
            else:
                b.setIcon(make_icon(icono))
            b.setToolTip(tip)
            b.setIconSize(QSize(20, 20))
            b.clicked.connect(fn)
            acc.addWidget(b)
        acc.addStretch()
        der.addLayout(acc)
        dw = QWidget()
        dw.setLayout(der)
        dw.setFixedWidth(300)
        cuerpo.addWidget(dw)

        # --- a dónde va
        pie = QFrame()
        pie.setObjectName("sizeOption")
        pl = QGridLayout(pie)
        self.r_pdf = QRadioButton("PDF")
        self.r_img = QRadioButton("Imagen")
        self.r_pdf.setChecked(True)
        grp = QButtonGroup(self)
        grp.addButton(self.r_pdf)
        grp.addButton(self.r_img)
        pl.addWidget(QLabel("<b>Guardar como</b>"), 0, 0)
        pl.addWidget(self.r_pdf, 0, 1)
        pl.addWidget(self.r_img, 0, 2)
        self.cb_dest = QComboBox()
        t = main.cur
        for k, txt in self.DESTINOS:
            if k != "nuevo" and t is None:
                continue
            if k == "despues":
                sel = t.selected_rows()
                if not sel:
                    continue
                txt = f"Agregar al documento abierto, después de la página {sel[-1] + 1}"
            self.cb_dest.addItem(txt, k)
        i = self.cb_dest.findData(destino)
        self.cb_dest.setCurrentIndex(i if i >= 0 else 0)
        self.cb_cal = QComboBox()
        for txt, k in (("Equilibrado (recomendado)", "equilibrado"), ("Alta calidad", "alta"), ("Más liviano", "liviano")):
            self.cb_cal.addItem(txt, k)
        self.ck_ocr = QCheckBox("Reconocer el texto (OCR) para poder buscar y copiar")
        self.cb_fmt = QComboBox()
        for txt, k in escaner.FORMATOS_IMAGEN:
            self.cb_fmt.addItem(txt, k)
        self.sp_cal = QSpinBox()
        self.sp_cal.setRange(40, 100)
        self.sp_cal.setValue(90)
        self.sp_cal.setSuffix(" % calidad JPG")
        self.ck_tiff = QCheckBox("Todas las páginas en un solo TIFF")
        self.ck_tiff.setChecked(True)
        self.peso = _nota("")
        pl.addWidget(self.cb_dest, 1, 0, 1, 3)
        pl.addWidget(self.cb_cal, 1, 3)
        pl.addWidget(self.ck_ocr, 2, 0, 1, 3)
        pl.addWidget(self.cb_fmt, 1, 0)
        pl.addWidget(self.sp_cal, 1, 1)
        pl.addWidget(self.ck_tiff, 1, 2)
        pl.addWidget(self.peso, 2, 3)
        pl.setColumnStretch(4, 1)
        lay.addWidget(pie)
        bb = QHBoxLayout()
        bb.addStretch()
        self.b_listo = QPushButton("Abrir en Olivia")
        self.b_listo.setObjectName("primary")
        self.b_listo.setMinimumWidth(200)
        self.b_listo.clicked.connect(self.terminar)
        b_cancel = QPushButton("Cancelar")
        b_cancel.clicked.connect(self.reject)
        bb.addWidget(b_cancel)
        bb.addWidget(self.b_listo)
        lay.addLayout(bb)
        for w in (self.r_pdf, self.r_img):
            w.toggled.connect(lambda _: self._destino_cambiado())
        self.cb_cal.currentIndexChanged.connect(lambda _: self._calcular_peso())
        self.cb_fmt.currentIndexChanged.connect(lambda _: self._destino_cambiado())
        self._destino_cambiado()
        self._actualizar_lista()
        QTimer.singleShot(50, self.buscar)

    # --- escáneres
    def _en_hilo(self, texto, fn, listo):
        if self._hilo is not None:
            return
        self.estado.setText(texto)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        for b in (self.b_previa, self.b_escanear, self.b_listo):
            b.setEnabled(False)
        w = TareaWorker(lambda prog: fn(), self)
        self._hilo = w

        def fin(res):
            w.wait()
            self._hilo = None
            QApplication.restoreOverrideCursor()
            self._habilitar()
            self.estado.setText("")
            listo(res)

        def mal(msg):
            w.wait()
            self._hilo = None
            QApplication.restoreOverrideCursor()
            self._habilitar()
            self.estado.setText("")
            QMessageBox.warning(self, "Escáner", msg)
        w.done.connect(fin)
        w.failed.connect(mal)
        w.start()

    def _habilitar(self):
        hay = self.cb_esc.count() > 0 and self.cb_esc.currentData() is not None
        self.b_previa.setEnabled(hay)
        self.b_escanear.setEnabled(hay)
        self.b_listo.setEnabled(bool(self.paginas))

    def buscar(self):
        def listo(lista):
            self.cb_esc.clear()
            for e in lista:
                self.cb_esc.addItem(e.nombre, e.id)
            canon = next((k for k, e in enumerate(lista) if "canon" in (e.nombre + e.fabricante).lower()), 0)
            if lista:
                self.cb_esc.setCurrentIndex(canon)
                self.estado.setText(f"Listo: {lista[canon].nombre}.")
            else:
                self.cb_esc.addItem("No encontré escáneres", None)
                self.estado.setText("No encontré escáneres. Revisa que la impresora esté prendida y conectada "
                                    "(USB o la misma red Wi-Fi), y pulsa «Buscar». También puedes usar el cuadro "
                                    "de Windows o agregar una imagen ya escaneada.")
            self._habilitar()
        if not escaner.disponible():
            self.cb_esc.clear()
            self.cb_esc.addItem("Escanear necesita Windows", None)
            self._habilitar()
            return
        self._en_hilo("Buscando escáneres…", escaner.listar, listo)

    # --- área
    def _tam_cambiado(self):
        v = self.cb_tam.currentData()
        if v == "marcado":
            return
        self.previa.area = None if v is None else (0.0, 0.0, min(v[0], self.previa.vidrio_mm[0]),
                                                   min(v[1], self.previa.vidrio_mm[1]))
        self.previa.update()

    def _area(self):
        return self.previa.area

    # --- escanear
    def vista_previa(self):
        eid = self.cb_esc.currentData()
        modo = self.cb_modo.currentData()
        modo = "gris" if modo == "bn" else modo

        def fn():
            return escaner.escanear(eid, 75, modo, None, self.sl_brillo.value(), self.sl_contraste.value(),
                                    progreso_windows=False)

        def listo(res):
            img, info = res
            vb = info.get("vidrio_milesimas")
            if vb and vb[0] > 0 and vb[1] > 0:
                self.previa.vidrio_mm = (vb[0] * 25.4 / 1000, vb[1] * 25.4 / 1000)
            else:
                self.previa.vidrio_mm = (img.width / 75 * 25.4, img.height / 75 * 25.4)
            self.previa.poner(img)
            self._tam_cambiado()
        self._en_hilo("Haciendo la vista previa…", fn, listo)

    def escanear(self):
        eid = self.cb_esc.currentData()
        dpi, modo, area = self.cb_dpi.currentData(), self.cb_modo.currentData(), self._area()
        mejorar, recorte = self.ck_mejorar.isChecked(), self.ck_recorte.isChecked()
        br, co = self.sl_brillo.value(), self.sl_contraste.value()

        def fn():
            img, info = escaner.escanear(eid, dpi, "gris" if modo == "bn" else modo, area, br, co)
            return self._tratar(img, modo, mejorar, recorte), dpi

        def listo(res):
            self.paginas.append(res)
            self._actualizar_lista(nueva=True)
            n = len(self.paginas)
            self.estado.setText(f"✦ Página {n} lista. Pon la siguiente hoja y pulsa «Escanear página», o termina abajo.")
        self._en_hilo(f"Escaneando la página {len(self.paginas) + 1}… (no levantes la tapa)", fn, listo)

    def _tratar(self, img, modo, mejorar, recorte):
        if recorte:
            img = escaner.recorte_automatico(img)
        if mejorar and modo != "color":
            img = escaner.mejorar_documento(img)
        elif mejorar:
            img = escaner.mejorar_documento(img)
        if modo == "bn":
            img = escaner.aplicar_modo(img, "bn")
        return img

    def dialogo_windows(self):
        modo = self.cb_modo.currentData()
        mejorar, recorte = self.ck_mejorar.isChecked(), self.ck_recorte.isChecked()

        def fn():
            img, info = escaner.dialogo_windows()
            if img is None:
                return None
            return self._tratar(img, modo if modo == "bn" else "color", mejorar, recorte), info.get("dpi", 200)

        def listo(res):
            if res is not None:
                self.paginas.append(res)
                self._actualizar_lista(nueva=True)
        self._en_hilo("Usando el cuadro de escaneo de Windows…", fn, listo)

    def agregar_imagen(self):
        rutas, _ = QFileDialog.getOpenFileNames(self, "Imágenes escaneadas", self.main.last_dir,
                                                "Imágenes (*.jpg *.jpeg *.png *.tif *.tiff *.bmp)")
        from PIL import Image
        for r in rutas:
            try:
                with Image.open(r) as im:
                    n = getattr(im, "n_frames", 1)
                    for k in range(n):
                        im.seek(k)
                        dpi = im.info.get("dpi", (200, 200))[0] or 200
                        self.paginas.append((im.convert("RGB") if im.mode not in ("RGB", "L", "1") else im.copy(),
                                             int(round(dpi))))
            except Exception as ex:
                QMessageBox.warning(self, "No se pudo leer", f"{os.path.basename(r)}: {ex}")
        if rutas:
            self._actualizar_lista(nueva=True)

    # --- páginas
    def _actualizar_lista(self, nueva=False):
        self.lista.clear()
        for k, (img, dpi) in enumerate(self.paginas):
            it = QListWidgetItem(QIcon(_pil_a_pixmap(img, 260)), f"{k + 1}")
            it.setData(Qt.UserRole, k)
            it.setToolTip(f"{img.width} × {img.height} px · {dpi} ppp · {img.width / dpi * 2.54:.1f} × "
                          f"{img.height / dpi * 2.54:.1f} cm")
            self.lista.addItem(it)
        if nueva and self.lista.count():
            self.lista.setCurrentRow(self.lista.count() - 1)
            self.lista.scrollToBottom()
        n = len(self.paginas)
        self.lb_pags.setText(f"<b>Páginas escaneadas</b> ({n})" if n else "<b>Páginas escaneadas</b>")
        self._habilitar()
        self._calcular_peso()

    def _reordenado(self):
        orden = [self.lista.item(i).data(Qt.UserRole) for i in range(self.lista.count())]
        if sorted(orden) == list(range(len(self.paginas))):
            self.paginas = [self.paginas[k] for k in orden]
        self._actualizar_lista()

    def _seleccion(self):
        return sorted({self.lista.row(it) for it in self.lista.selectedItems()})

    def _girar(self, grados):
        for k in self._seleccion():
            img, dpi = self.paginas[k]
            self.paginas[k] = (escaner.girar(img, grados), dpi)
        sel = self._seleccion()
        self._actualizar_lista()
        for k in sel:
            self.lista.item(k).setSelected(True)

    def _quitar(self):
        for k in reversed(self._seleccion()):
            self.paginas.pop(k)
        self._actualizar_lista()

    def _ver_pagina(self, it):
        img, _ = self.paginas[it.data(Qt.UserRole)]
        d = FadeDialog(self)
        d.setWindowTitle(f"Página {it.data(Qt.UserRole) + 1}")
        l = QVBoxLayout(d)
        lb = QLabel()
        lb.setPixmap(_pil_a_pixmap(img, 900))
        l.addWidget(lb)
        d.exec()

    # --- destino
    def _destino_cambiado(self):
        pdf = self.r_pdf.isChecked()
        for w in (self.cb_dest, self.cb_cal, self.ck_ocr):
            w.setVisible(pdf)
        self.cb_fmt.setVisible(not pdf)
        self.sp_cal.setVisible(not pdf and self.cb_fmt.currentData() == "jpg")
        self.ck_tiff.setVisible(not pdf and self.cb_fmt.currentData() == "tif")
        self.b_listo.setText("Abrir en Olivia" if pdf else "Guardar imágenes…")
        self._calcular_peso()

    def _calcular_peso(self):
        if not self.paginas or not self.r_pdf.isChecked():
            self.peso.setText("")
            return
        try:
            n = len(escaner.a_pdf(self.paginas[:1], self.cb_cal.currentData()))
            self.peso.setText(f"≈ {human_size(n * len(self.paginas))}")
        except Exception:
            self.peso.setText("")

    def terminar(self):
        if not self.paginas:
            return
        if self.r_pdf.isChecked():
            self.resultado = ("pdf", escaner.a_pdf(self.paginas, self.cb_cal.currentData()),
                              self.cb_dest.currentData(), self.ck_ocr.isChecked())
            self.accept()
            return
        fmt = self.cb_fmt.currentData()
        nombre = f"Escaneo {datetime.datetime.now():%Y-%m-%d %H%M}.{fmt}"
        filtro = {"jpg": "Imagen JPG (*.jpg)", "png": "Imagen PNG (*.png)", "tif": "Imagen TIFF (*.tif)",
                  "bmp": "Imagen BMP (*.bmp)"}[fmt]
        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar lo escaneado", os.path.join(self.main.last_dir, nombre),
                                              filtro)
        if not ruta:
            return
        try:
            rutas = escaner.guardar_imagenes(self.paginas, ruta, fmt, self.sp_cal.value(), self.ck_tiff.isChecked())
        except Exception as ex:
            QMessageBox.critical(self, "No se pudo guardar", str(ex))
            return
        self.main.last_dir = os.path.dirname(ruta)
        self.resultado = ("imagenes", rutas)
        self.accept()

    def reject(self):
        if self._hilo is not None:
            return
        if self.paginas and self.resultado is None:
            if QMessageBox.question(self, "Escanear", f"Tienes {len(self.paginas)} página(s) escaneadas sin guardar. "
                                    "¿Salir y descartarlas?", QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.No) != QMessageBox.Yes:
                return
        super().reject()


class Escaneo23:
    """Escanear desde la ventana principal."""
    def scan_dialog(self, destino=None):
        t = self.cur
        if destino is None:
            destino = "nuevo"
            if t is not None:
                destino = "despues" if t.selected_rows() else "fin"
        d = EscanerDialog(self, destino)
        if d.exec() != QDialog.Accepted or not d.resultado:
            return
        if d.resultado[0] == "imagenes":
            rutas = d.resultado[1]
            self.notify_saved(rutas[0], None, folder=len(rutas) > 1,
                              extra=f"{len(rutas)} imagen{'es' if len(rutas) != 1 else ''} escaneada"
                                    f"{'s' if len(rutas) != 1 else ''}")
            return
        _, data, dest, ocr = d.resultado
        if ocr:
            def trabajo(prog):
                doc = pymupdf.open(stream=data, filetype="pdf")
                herramientas.ocr(doc, range(doc.page_count),
                                 progreso=lambda k, n: prog(f"Leyendo la página {k + 1} de {n}…"))
                return doc.tobytes(garbage=3, deflate=True)
            run_task(self, "Olivia está leyendo lo escaneado…", trabajo, lambda out: self._cargar_escaneo(out, dest))
        else:
            self._cargar_escaneo(data, dest)

    def _cargar_escaneo(self, data, dest):
        doc = pymupdf.open(stream=data, filetype="pdf")
        t = self.cur
        if dest == "nuevo" or t is None:
            nombre = f"Escaneo {datetime.datetime.now():%Y-%m-%d %H%M}.pdf"
            nt = self.add_tab(doc, None, nombre)
            nt.modified = True
            self.update_ui()
            self.flash(f"✦ {doc.page_count} página{'s' if doc.page_count != 1 else ''} escaneada"
                       f"{'s' if doc.page_count != 1 else ''}. Sigue editando y guarda con Ctrl+S.")
            return
        sel = t.selected_rows()
        at = {"inicio": 0, "fin": t.doc.page_count,
              "despues": (sel[-1] + 1) if sel else t.doc.page_count}.get(dest, t.doc.page_count)
        t._push_undo("Insertar lo escaneado")
        t.doc.insert_pdf(doc, start_at=at)
        t.pixmaps[at:at] = [None] * doc.page_count
        nuevas = list(range(at, at + doc.page_count))
        t._after_change(nuevas, rerender=nuevas)
        self.flash(f"✦ Se agregaron {doc.page_count} página(s) escaneada(s) desde la posición {at + 1}. "
                   "Quedaron seleccionadas.")


# ---------------------------------------------------------------------------
# Olivia 2.4 — exportar como revista web (escritorio, celular y versión ligera)
# ---------------------------------------------------------------------------
# ᓚᘏᗢ  la revista que se pasa con el dedo · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
class _EstimarRevista(QThread):
    listo = Signal(int, object)

    def __init__(self, n, data, opc, pdf, parent=None):
        super().__init__(parent)
        self.n, self.data, self.opc, self.pdf = n, data, opc, pdf

    def run(self):
        try:
            self.listo.emit(self.n, revista.estimar(self.data, self.opc, pdf_descarga=self.pdf))
        except Exception:  # la estimación es solo una ayuda
            self.listo.emit(self.n, None)


class RevistaDialog(FadeDialog):
    """Opciones para exportar el documento como revista web."""

    def __init__(self, main, tab, data, pdf_descarga):
        super().__init__(main)
        self.tab, self.data, self.pdf_descarga = tab, data, pdf_descarga
        self.setWindowTitle("Exportar como revista web")
        self.setMinimumWidth(860)
        self.logo = None
        self._hilos, self._n_est = [], 0
        st = QSettings("the empire", "Olivia")
        prev = st.value("revista/opciones")
        try:
            prev = json.loads(prev) if prev else {}
        except Exception:
            prev = {}
        meta = tab.doc.metadata or {}
        base = revista.opciones_base(meta.get("title") or tab.base_name().replace("_", " "))
        for k in ("tema", "acento", "portada_sola", "calidad", "versiones", "botones", "redes", "salida", "credito",
                  "texto", "autor", "url_publica"):
            if k in prev:
                base[k] = prev[k]
        if not base.get("autor"):
            base["autor"] = meta.get("author") or ""
        self.opc = base

        lay = QVBoxLayout(self)
        lay.setSpacing(8)
        lay.addWidget(ribbon("Exportar como revista web"))
        lay.addWidget(_nota("Olivia arma una revista que se pasa página por página: en computador se ve abierta "
                            "como una revista de verdad y en celular, una página a la vez para pasar con el dedo. "
                            "Trae una versión para cada pantalla y una ligera para conexiones lentas, y elige sola "
                            "cuál mostrar."))
        cols = QHBoxLayout()
        cols.setSpacing(18)
        izq, der = QVBoxLayout(), QVBoxLayout()
        cols.addLayout(izq, 1)
        cols.addLayout(der, 1)
        lay.addLayout(cols)

        # --- contenido
        izq.addWidget(self._subtitulo("Contenido"))
        g = QGridLayout()
        self.titulo = QLineEdit(base["titulo"])
        self.autor = QLineEdit(base["autor"])
        self.autor.setPlaceholderText("Opcional: quién la publica")
        self.descripcion = QLineEdit(base.get("descripcion", ""))
        self.descripcion.setPlaceholderText("Opcional: una línea para cuando se comparta el enlace")
        self.url = QLineEdit(base.get("url_publica", ""))
        self.url.setPlaceholderText("Opcional: https://tusitio.com/revista/")
        g.addWidget(QLabel("Título"), 0, 0)
        g.addWidget(self.titulo, 0, 1)
        g.addWidget(QLabel("Autor"), 1, 0)
        g.addWidget(self.autor, 1, 1)
        g.addWidget(QLabel("Descripción"), 2, 0)
        g.addWidget(self.descripcion, 2, 1)
        g.addWidget(QLabel("Dirección"), 3, 0)
        g.addWidget(self.url, 3, 1)
        izq.addLayout(g)
        izq.addWidget(_nota("La dirección es dónde va a quedar publicada. Con ella, al compartir en WhatsApp o redes "
                            "sale la portada como vista previa."))

        izq.addWidget(self._subtitulo("Apariencia"))
        g2 = QGridLayout()
        self.tema = QComboBox()
        for k, v in (("auto", "Automático (según el equipo de quien la ve)"), ("claro", "Claro (papel washi)"),
                     ("oscuro", "Oscuro (tinta sumi)")):
            self.tema.addItem(v, k)
        self.tema.setCurrentIndex(max(0, self.tema.findData(base["tema"])))
        self.btn_color = QPushButton()
        self.btn_color.clicked.connect(self._elegir_color)
        self._poner_color(base["acento"])
        self.btn_logo = QPushButton("Elegir logo…")
        self.btn_logo.clicked.connect(self._elegir_logo)
        self.lb_logo = QLabel("Sin logo")
        self.lb_logo.setObjectName("muted")
        fila_logo = QHBoxLayout()
        fila_logo.addWidget(self.btn_logo)
        fila_logo.addWidget(self.lb_logo, 1)
        g2.addWidget(QLabel("Tema"), 0, 0)
        g2.addWidget(self.tema, 0, 1)
        g2.addWidget(QLabel("Color"), 1, 0)
        g2.addWidget(self.btn_color, 1, 1)
        g2.addWidget(QLabel("Logo"), 2, 0)
        g2.addLayout(fila_logo, 2, 1)
        izq.addLayout(g2)
        self.portada = QCheckBox("La portada va sola, como una revista cerrada")
        self.portada.setChecked(bool(base["portada_sola"]))
        self.credito = QCheckBox("Mostrar «Hecha con Olivia» abajo")
        self.credito.setChecked(bool(base["credito"]))
        self.texto = QCheckBox("Texto buscable y copiable (también ayuda en Google)")
        self.texto.setChecked(bool(base.get("texto", True)))
        for w in (self.portada, self.credito, self.texto):
            izq.addWidget(w)
        izq.addStretch()

        # --- versiones
        der.addWidget(self._subtitulo("Versiones"))
        self.chk_v = {}
        fila_v = QHBoxLayout()
        for k, txt in (("escritorio", "Escritorio"), ("movil", "Celular"), ("ligera", "Ligera")):
            c = QCheckBox(txt)
            c.setChecked(bool(base["versiones"].get(k, True)))
            c.toggled.connect(self._estimar_pronto)
            self.chk_v[k] = c
            fila_v.addWidget(c)
        fila_v.addStretch()
        der.addLayout(fila_v)
        fila_c = QHBoxLayout()
        fila_c.addWidget(QLabel("Calidad"))
        self.calidad = QComboBox()
        for k in ("alta", "equilibrada", "liviana"):
            self.calidad.addItem(revista.NOMBRES_CALIDAD[k], k)
        self.calidad.setCurrentIndex(max(0, self.calidad.findData(base["calidad"])))
        self.calidad.currentIndexChanged.connect(self._estimar_pronto)
        fila_c.addWidget(self.calidad, 1)
        der.addLayout(fila_c)
        self.lb_peso = QLabel("Calculando el peso…")
        self.lb_peso.setObjectName("muted")
        self.lb_peso.setWordWrap(True)
        self.lb_peso.setTextFormat(Qt.RichText)
        self.lb_peso.setMinimumHeight(48)
        der.addWidget(self.lb_peso)

        der.addWidget(self._subtitulo("Botones que verá la gente"))
        gb = QGridLayout()
        self.chk_b = {}
        etiquetas = (("compartir", "Compartir"), ("descargar", "Descargar el PDF"), ("imprimir", "Imprimir"),
                     ("buscar", "Buscar"), ("indice", "Índice"), ("miniaturas", "Ver todas las páginas"),
                     ("pantalla_completa", "Pantalla completa"))
        for i, (k, txt) in enumerate(etiquetas):
            c = QCheckBox(txt)
            c.setChecked(bool(base["botones"].get(k, True)))
            self.chk_b[k] = c
            gb.addWidget(c, i // 2, i % 2)
        if not tab.doc.get_toc():
            self.chk_b["indice"].setToolTip("Este documento no trae índice (marcadores); el botón no aparecerá.")
        self.chk_b["descargar"].toggled.connect(self._estimar_pronto)
        der.addLayout(gb)
        der.addWidget(QLabel("Compartir en"))
        gr = QGridLayout()
        self.chk_r = {}
        nombres_r = {"whatsapp": "WhatsApp", "facebook": "Facebook", "x": "X", "linkedin": "LinkedIn",
                     "telegram": "Telegram", "correo": "Correo", "copiar": "Copiar enlace"}
        for i, k in enumerate(revista.REDES):
            c = QCheckBox(nombres_r[k])
            c.setChecked(k in base["redes"])
            self.chk_r[k] = c
            gr.addWidget(c, i // 4, i % 4)
        der.addLayout(gr)
        self.chk_b["compartir"].toggled.connect(lambda on: [c.setEnabled(on) for c in self.chk_r.values()])
        for c in self.chk_r.values():
            c.setEnabled(self.chk_b["compartir"].isChecked())

        der.addWidget(self._subtitulo("Cómo entregarla"))
        self.r_carpeta = QRadioButton("Carpeta para subir a un servidor (recomendada)")
        self.r_archivo = QRadioButton("Un solo archivo .html (para mandar o abrir sin internet)")
        self.r_ambas = QRadioButton("Las dos")
        self._grupo_salida = QButtonGroup(self)
        for r in (self.r_carpeta, self.r_archivo, self.r_ambas):
            self._grupo_salida.addButton(r)
            der.addWidget(r)
        {"carpeta": self.r_carpeta, "archivo": self.r_archivo, "ambas": self.r_ambas}.get(
            base["salida"], self.r_carpeta).setChecked(True)
        der.addStretch()

        self.ok = _botones(self, lay, "Elegir dónde guardar y exportar…")
        self._t_est = QTimer(self)
        self._t_est.setSingleShot(True)
        self._t_est.setInterval(350)
        self._t_est.timeout.connect(self._estimar)
        self._estimar_pronto()

    # ---- ayudas
    def _subtitulo(self, t):
        lb = QLabel(t)
        lb.setStyleSheet(f"font-weight:600; color:{PINK_DARK}; margin-top:6px;")
        return lb

    def _poner_color(self, c):
        self.acento = c
        self.btn_color.setText(f"  {c.upper()}  ·  cambiar…")
        self.btn_color.setStyleSheet(f"QPushButton {{ border-left: 18px solid {c}; text-align:left; padding-left:8px; }}")

    def _elegir_color(self):
        from PySide6.QtWidgets import QColorDialog
        c = QColorDialog.getColor(QColor(self.acento), self, "Color de la revista")
        if c.isValid():
            self._poner_color(c.name())

    def _elegir_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Elegir el logo", self.parent().last_dir,
                                              "Imágenes (*.png *.jpg *.jpeg *.svg *.webp)")
        if path:
            self.logo = path
            self.lb_logo.setText(os.path.basename(path))
            self.btn_logo.setText("Cambiar logo…")

    def _estimar_pronto(self, *_):
        if not any(c.isChecked() for c in self.chk_v.values()):
            self.lb_peso.setText("Elige al menos una versión.")
            self.ok.setEnabled(False)
            return
        self.ok.setEnabled(True)
        self.lb_peso.setText("Calculando el peso…")
        self._t_est.start()

    def _estimar(self):
        self._n_est += 1
        h = _EstimarRevista(self._n_est, self.data, self.opciones(), self.pdf_descarga, self)
        h.listo.connect(self._mostrar_peso)
        h.finished.connect(lambda h=h: self._hilos.remove(h) if h in self._hilos else None)
        self._hilos.append(h)
        h.start()

    def _mostrar_peso(self, n, est):
        if n != self._n_est:
            return
        if not est:
            self.lb_peso.setText("")
            return
        partes = [f"{revista.NOMBRES_VERSION[v].split(' (')[0]}: {human_size(est[v])}"
                  for v in revista.VERSIONES if v in est]
        total = sum(est[v] for v in revista.VERSIONES if v in est) + est["otros"]
        self.lb_peso.setText("Peso aproximado · " + " · ".join(partes) +
                             f"<br>En total, la carpeta pesa unos <b>{human_size(total)}</b>. "
                             "Cada persona descarga solo la versión que le toca.")
        self.lb_peso.setTextFormat(Qt.RichText)

    def opciones(self):
        o = dict(self.opc)
        o.update({
            "titulo": self.titulo.text().strip() or self.tab.base_name(),
            "autor": self.autor.text().strip(),
            "descripcion": self.descripcion.text().strip(),
            "url_publica": self.url.text().strip(),
            "tema": self.tema.currentData(),
            "acento": self.acento,
            "portada_sola": self.portada.isChecked(),
            "credito": self.credito.isChecked(),
            "texto": self.texto.isChecked(),
            "calidad": self.calidad.currentData(),
            "versiones": {k: c.isChecked() for k, c in self.chk_v.items()},
            "botones": {k: c.isChecked() for k, c in self.chk_b.items()},
            "redes": [k for k, c in self.chk_r.items() if c.isChecked()],
            "salida": "archivo" if self.r_archivo.isChecked() else "ambas" if self.r_ambas.isChecked() else "carpeta",
        })
        return o

    def guardar_preferencias(self):
        o = self.opciones()
        guardar = {k: o[k] for k in ("tema", "acento", "portada_sola", "calidad", "versiones", "botones", "redes",
                                     "salida", "credito", "texto", "autor")}
        QSettings("the empire", "Olivia").setValue("revista/opciones", json.dumps(guardar, ensure_ascii=False))

    def done(self, r):
        for h in list(self._hilos):
            h.wait(3000)
        super().done(r)


class RevistaLista(FadeDialog):
    """Resumen cuando la revista quedó lista."""

    def __init__(self, main, res, cfg):
        super().__init__(main)
        self.res = res
        self.setWindowTitle("Revista lista")
        self.setMinimumWidth(700)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Tu revista está lista ✦"))
        fila = QHBoxLayout()
        gata = QLabel()
        gata.setPixmap(asset_pixmap("olivia_head.png", 74))
        fila.addWidget(gata, 0, Qt.AlignTop)
        pesos = "<br>".join(f"· {revista.NOMBRES_VERSION[v]}: <b>{human_size(res['pesos'][v])}</b>"
                            for v in res["versiones"])
        donde = res["carpeta"] or os.path.dirname(res["unico"])
        txt = QLabel(f"<b>{html_escape(cfg['titulo'])}</b> · {res['paginas']} páginas<br>{pesos}<br><br>"
                     f"<span style='color:{MUTED}'>Quedó en {html_escape(donde)}</span>")
        txt.setWordWrap(True)
        txt.setTextFormat(Qt.RichText)
        fila.addWidget(txt, 1)
        lay.addLayout(fila)
        if res["carpeta"]:
            lay.addWidget(_nota("Para publicarla, sube la carpeta completa a tu servidor. En ella hay un LEEME con los "
                                "pasos, y «configuracion.js» para cambiar colores o botones sin volver a exportar."))
        for a in res.get("avisos", []):
            lay.addWidget(_nota("⚠ " + a))
        bb = QHBoxLayout()
        b1 = QPushButton("Ver en el navegador")
        b1.setObjectName("primary")
        b1.clicked.connect(lambda: open_in_system(res["index"] or res["unico"]))
        bb.addWidget(b1)
        if res["carpeta"]:
            b2 = QPushButton("Abrir la carpeta")
            b2.clicked.connect(lambda: open_in_system(res["carpeta"]))
            bb.addWidget(b2)
            b3 = QPushButton("Copiar código para insertar")
            b3.setToolTip("El código <iframe> para meter la revista dentro de otra página web")

            def copiar():
                QApplication.clipboard().setText(revista.codigo_insertar(cfg))
                b3.setText("¡Copiado! ✦")
            b3.clicked.connect(copiar)
            bb.addWidget(b3)
        bb.addStretch()
        b4 = QPushButton("Cerrar")
        b4.clicked.connect(self.accept)
        bb.addWidget(b4)
        lay.addLayout(bb)


def html_escape(t):
    import html as _h
    return _h.escape(str(t))


class Revista24:
    """Exportar como revista web desde la ventana principal."""

    def export_magazine(self):
        t = self.cur
        if t is None:
            return
        if not self.antes_de_guardar(t):
            return
        if t.seguridad:
            ans = QMessageBox.question(
                self, "Documento con contraseña",
                "Este documento tiene contraseña, pero la revista web muestra las páginas a cualquiera que tenga "
                "el enlace. El PDF para descargar sí conserva la contraseña.\n\n¿Seguir?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if ans != QMessageBox.Yes:
                return
        data = t.doc.tobytes(garbage=3, deflate=True)
        cif = herramientas.opciones_cifrado(t.seguridad)
        pdf_descarga = t.doc.tobytes(garbage=4, deflate=True, use_objstms=1, **cif) if cif else data
        d = RevistaDialog(self, t, data, pdf_descarga)
        if d.exec() != QDialog.Accepted:
            return
        opc = d.opciones()
        d.guardar_preferencias()
        start = os.path.dirname(t.path) if t.path else self.last_dir
        carpeta = QFileDialog.getExistingDirectory(self, "¿Dónde guardo la revista?", start)
        if not carpeta:
            return
        slug = revista.nombre_carpeta(opc["titulo"])
        destino = os.path.join(carpeta, slug)
        if opc["salida"] in ("carpeta", "ambas") and os.path.exists(os.path.join(destino, "index.html")):
            ans = QMessageBox.question(self, "Ya existe", f"Ya hay una revista en «{slug}». ¿Reemplazarla?",
                                       QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if ans != QMessageBox.Yes:
                return
        logo = d.logo
        nombre_pdf = t.base_name()

        def trabajo(prog):
            return revista.exportar(data, carpeta, opc["titulo"], opc, progreso=prog, pdf_descarga=pdf_descarga,
                                    nombre_pdf=nombre_pdf, logo=logo, version_olivia=APP_VERSION)

        def listo(res):
            self.last_dir = carpeta
            cfg = revista.configuracion_publica(opc, None, None)
            RevistaLista(self, res, cfg).exec()
        run_task(self, "Olivia está armando tu revista…", trabajo, listo)


class PageViewer(Viewer21, QFrame):
    def _boton_historia(self, rehacer):
        b = QToolButton()
        b.setObjectName("historyBtn")
        b.setCursor(Qt.PointingHandCursor)
        b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        b.setIcon(make_icon("redo" if rehacer else "undo"))
        b.setIconSize(QSize(18, 18))
        b.setText(" Rehacer" if rehacer else " Deshacer")
        b.setToolTip("Volver a aplicar lo deshecho (Ctrl+Y)" if rehacer else "Deshacer el último cambio (Ctrl+Z)")
        b.clicked.connect(lambda: self.tab.redo() if rehacer else self.tab.undo())
        m = QMenu(b)
        m.aboutToShow.connect(lambda: self._llenar_historia(m, rehacer))
        b.setMenu(m)
        b.setPopupMode(QToolButton.MenuButtonPopup)
        b.setEnabled(False)
        return b

    def _llenar_historia(self, menu, rehacer):
        menu.clear()
        t = self.tab
        pila = t.redo_stack if rehacer else t.undo_stack
        titulo = menu.addAction("Rehacer hasta…" if rehacer else "Deshacer hasta…  (lo más reciente arriba)")
        titulo.setEnabled(False)
        for i, (label, _) in enumerate(reversed(pila)):
            a = menu.addAction(f"{i + 1}.  {label}")

            def hacer(_=False, n=i + 1):
                for _k in range(n):
                    t.redo() if rehacer else t.undo()
            a.triggered.connect(hacer)

    def actualizar_historia(self):
        t = self.tab
        self.undo_btn.setEnabled(bool(t.undo_stack))
        self.redo_btn.setEnabled(bool(t.redo_stack))
        self.undo_btn.setToolTip(f"Deshacer: {t.undo_stack[-1][0]} (Ctrl+Z)" if t.undo_stack else "Nada para deshacer")
        self.redo_btn.setToolTip(f"Rehacer: {t.redo_stack[-1][0]} (Ctrl+Y)" if t.redo_stack else "Nada para rehacer")

    def __init__(self, tab):
        super().__init__()
        self.tab = tab
        self.row = -1
        self.fit_page = True
        self.setObjectName("viewer")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        bar = QHBoxLayout()
        bar.setContentsMargins(14, 8, 14, 8)
        self.prev_btn = QToolButton()
        self.prev_btn.setText("‹")
        self.next_btn = QToolButton()
        self.next_btn.setText("›")
        for b, d, tip in ((self.prev_btn, -1, "Página anterior"), (self.next_btn, 1, "Página siguiente")):
            b.setObjectName("navBtn")
            b.setToolTip(tip)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, d=d: self.go(d))
        self.info = QLabel()
        self.info.setObjectName("viewerInfo")
        self.fit_btn = QPushButton(make_icon("fit"), " Ajustar al ancho")
        self.fit_btn.setObjectName("link")
        self.fit_btn.setCursor(Qt.PointingHandCursor)
        self.fit_btn.clicked.connect(self.toggle_fit)
        self.sel_btn = QPushButton()
        self.sel_btn.setObjectName("soft")
        self.sel_btn.setCursor(Qt.PointingHandCursor)
        self.sel_btn.clicked.connect(self.toggle_select)
        bar.addWidget(self.prev_btn)
        bar.addWidget(self.info)
        bar.addWidget(self.next_btn)
        # ᓚᘏᗢ  me equivoqué / no, estaba bien · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
        bar.addSpacing(18)
        self.undo_btn = self._boton_historia(rehacer=False)
        self.redo_btn = self._boton_historia(rehacer=True)
        bar.addWidget(self.undo_btn)
        bar.addWidget(self.redo_btn)
        bar.addStretch()
        bar.addWidget(self.fit_btn)
        bar.addSpacing(8)
        bar.addWidget(self.sel_btn)
        lay.addLayout(bar)
        self.scroll = QScrollArea()
        self.scroll.setObjectName("viewerScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.label = PageCanvas(self)
        self.scroll.setWidget(self.label)
        self.edit_bar = EditBar(self)
        self.edit_bar.hide()
        lay.addWidget(self.edit_bar)
        lay.addWidget(self.scroll, 1)
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(lambda: self.show_row(self.row, animate=False))

    def go(self, d):
        n = self.row + d
        if 0 <= n < self.tab.doc.page_count:
            self.tab.list.setCurrentRow(n, QItemSelectionModel.NoUpdate)
            self.tab.list.scrollToItem(self.tab.list.item(n))

    def toggle_fit(self):
        self.fit_page = not self.fit_page
        self.show_row(self.row, animate=False)

    def toggle_select(self):
        it = self.tab.list.item(self.row)
        if it is not None:
            it.setSelected(not it.isSelected())
            self.update_header()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._resize_timer.start(120)

    def update_header(self):
        n = self.tab.doc.page_count
        if self.row < 0 or self.row >= n:
            return
        hits = len(self.tab.hits.get(self.row, []))
        extra = f"  ·  {hits} coincidencia{'s' if hits != 1 else ''}" if hits else ""
        self.info.setText(f"Página <b>{self.row + 1}</b> de {n}{extra}")
        self.prev_btn.setEnabled(self.row > 0)
        self.next_btn.setEnabled(self.row < n - 1)
        sel = self.tab.list.item(self.row).isSelected()
        self.sel_btn.setText("✓ Seleccionada" if sel else "Seleccionar esta página")
        self.sel_btn.setProperty("on", sel)
        self.sel_btn.style().unpolish(self.sel_btn)
        self.sel_btn.style().polish(self.sel_btn)
        self.fit_btn.setText(" Ajustar al ancho" if self.fit_page else " Ver página completa")

    def show_row(self, row, animate=True):
        if row < 0 or row >= self.tab.doc.page_count:
            return
        changed = row != self.row
        self.row = row
        page = self.tab.doc[row]
        vw = max(200, self.scroll.viewport().width() - 40)
        vh = max(200, self.scroll.viewport().height() - 40)
        pr = page.rect * page.rotation_matrix
        pw, ph = abs(pr.width), abs(pr.height)
        w = vw if not self.fit_page else min(vw, vh * pw / max(ph, 1))
        dpr = self.devicePixelRatioF()
        pm = render_page(page, int(w * dpr), self.tab.hits.get(row))
        pm.setDevicePixelRatio(dpr)
        self.label.setPixmap(pm)
        self.update_header()
        if changed and animate:
            fade_in(self.label, 200)


class HoverPreview(QLabel):
    """Vista previa flotante al dejar el mouse quieto sobre una miniatura."""
    def __init__(self):
        super().__init__(None, Qt.ToolTip | Qt.FramelessWindowHint)
        self.setObjectName("hoverPreview")
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMargin(6)

    def show_for(self, page, global_pos, hits=None):
        dpr = self.devicePixelRatioF()
        pm = render_page(page, int(340 * dpr), hits)
        pm.setDevicePixelRatio(dpr)
        self.setPixmap(pm)
        self.adjustSize()
        scr = QApplication.screenAt(global_pos) or QApplication.primaryScreen()
        g = scr.availableGeometry()
        x = global_pos.x() + 22
        y = global_pos.y() - self.height() // 3
        if x + self.width() > g.right():
            x = global_pos.x() - self.width() - 22
        y = max(g.top() + 4, min(y, g.bottom() - self.height() - 4))
        self.move(x, y)
        fade_window(self, 160)
        self.show()

# ---------------------------------------------------------------------------
# Vista previa grande
# ---------------------------------------------------------------------------
class PreviewDialog(FadeDialog):
    def __init__(self, tab, row):
        super().__init__(tab)
        self.tab, self.row = tab, row
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(900, int(screen.width() * 0.6)), int(screen.height() * 0.88))
        lay = QVBoxLayout(self)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.label = QLabel()
        self.label.setAlignment(Qt.AlignCenter)
        self.scroll.setWidget(self.label)
        lay.addWidget(self.scroll, 1)
        bar = QHBoxLayout()
        self.prev_btn = QPushButton("‹ Anterior")
        self.next_btn = QPushButton("Siguiente ›")
        self.sel_btn = QPushButton("Seleccionar esta página")
        self.sel_btn.setObjectName("soft")
        self.info = QLabel()
        self.info.setAlignment(Qt.AlignCenter)
        close = QPushButton("Cerrar")
        self.prev_btn.clicked.connect(lambda: self.go(-1))
        self.next_btn.clicked.connect(lambda: self.go(1))
        self.sel_btn.clicked.connect(self.toggle_select)
        close.clicked.connect(self.accept)
        bar.addWidget(self.prev_btn)
        bar.addWidget(self.info, 1)
        bar.addWidget(self.sel_btn)
        bar.addWidget(self.next_btn)
        bar.addSpacing(16)
        bar.addWidget(close)
        lay.addLayout(bar)
        QShortcut(QKeySequence(Qt.Key_Left), self, lambda: self.go(-1))
        QShortcut(QKeySequence(Qt.Key_Right), self, lambda: self.go(1))
        QShortcut(QKeySequence(Qt.Key_Space), self, self.toggle_select)
        QTimer.singleShot(0, self.show_page)

    def go(self, d):
        n = self.row + d
        if 0 <= n < self.tab.doc.page_count:
            self.row = n
            self.show_page()

    def toggle_select(self):
        it = self.tab.list.item(self.row)
        it.setSelected(not it.isSelected())
        self.show_page()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "_shown"):
            self.show_page()

    def show_page(self):
        self._shown = True
        page = self.tab.doc[self.row]
        w = max(400, self.scroll.viewport().width() - 30)
        self.label.setPixmap(render_page(page, w, self.tab.hits.get(self.row)))
        n = self.tab.doc.page_count
        hits = len(self.tab.hits.get(self.row, []))
        extra = f" · {hits} coincidencia{'s' if hits != 1 else ''}" if hits else ""
        self.info.setText(f"Página {self.row + 1} de {n}{extra}")
        self.setWindowTitle(f"Página {self.row + 1} — {self.tab.name}")
        self.prev_btn.setEnabled(self.row > 0)
        self.next_btn.setEnabled(self.row < n - 1)
        sel = self.tab.list.item(self.row).isSelected()
        self.sel_btn.setText("✓ Seleccionada" if sel else "Seleccionar esta página")
        self.tab.list.scrollToItem(self.tab.list.item(self.row))


# ---------------------------------------------------------------------------
# Diálogo: dividir en partes
# ---------------------------------------------------------------------------
class SplitDialog(FadeDialog):
    def __init__(self, parent, page_count):
        super().__init__(parent)
        self.page_count = page_count
        self.setWindowTitle("Dividir en varios PDF")
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        lay.addWidget(ribbon("Dividir en varios PDF"))
        lay.setSpacing(8)
        lay.addWidget(QLabel(f"El documento tiene <b>{page_count}</b> páginas. ¿Cómo quieres dividirlo?"))
        self.group = QButtonGroup(self)
        self.r_each = QRadioButton("Cada cierto número de páginas")
        self.r_ranges = QRadioButton("Por partes que yo escribo")
        self.r_single = QRadioButton("Una página por archivo")
        for i, r in enumerate((self.r_each, self.r_ranges, self.r_single)):
            self.group.addButton(r, i)
        self.r_each.setChecked(True)
        lay.addWidget(self.r_each)
        row = QHBoxLayout()
        row.addSpacing(26)
        self.spin = QSpinBox()
        self.spin.setRange(1, max(1, page_count))
        self.spin.setValue(min(10, max(1, page_count)))
        self.spin.setSuffix(" páginas por archivo")
        row.addWidget(self.spin)
        row.addStretch()
        lay.addLayout(row)
        lay.addWidget(self.r_ranges)
        self.ranges = QLineEdit()
        self.ranges.setPlaceholderText("Ejemplo: 1-3; 4-10; 11-")
        hint = QLabel("Separa cada parte con punto y coma ( ; ). Cada parte será un archivo.")
        hint.setObjectName("muted")
        w = QWidget()
        wl = QVBoxLayout(w)
        wl.setContentsMargins(26, 0, 0, 0)
        wl.addWidget(self.ranges)
        wl.addWidget(hint)
        lay.addWidget(w)
        lay.addWidget(self.r_single)
        self.preview = QLabel()
        self.preview.setObjectName("muted")
        lay.addSpacing(6)
        lay.addWidget(self.preview)
        bb = QDialogButtonBox()
        self.ok = bb.addButton("Elegir carpeta y dividir…", QDialogButtonBox.AcceptRole)
        self.ok.setObjectName("primary")
        bb.addButton("Cancelar", QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.try_accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.spin.valueChanged.connect(lambda: (self.r_each.setChecked(True), self.update_preview()))
        self.ranges.textEdited.connect(lambda: (self.r_ranges.setChecked(True), self.update_preview()))
        self.group.idClicked.connect(lambda _: self.update_preview())
        self.update_preview()

    def parts(self):
        n = self.page_count
        if self.r_single.isChecked():
            return [[i] for i in range(n)]
        if self.r_each.isChecked():
            k = self.spin.value()
            return [list(range(i, min(i + k, n))) for i in range(0, n, k)]
        chunks = [c for c in self.ranges.text().split(";") if c.strip()]
        if not chunks:
            raise ValueError("Escribe al menos una parte, por ejemplo: 1-3; 4-10")
        return [parse_ranges(c, n) for c in chunks]

    def update_preview(self):
        try:
            parts = self.parts()
            self.preview.setText(f"Se crearán <b>{len(parts)}</b> archivo{'s' if len(parts) != 1 else ''}.")
            self.ok.setEnabled(True)
        except ValueError as ex:
            self.preview.setText(f"<span style='color:#B4235A'>{ex}</span>")
            self.ok.setEnabled(False)

    def try_accept(self):
        try:
            self.result_parts = self.parts()
        except ValueError as ex:
            QMessageBox.warning(self, "Revisa las partes", str(ex))
            return
        self.accept()


# ---------------------------------------------------------------------------
# Pestaña de documento
# ---------------------------------------------------------------------------
class DocTab(DocTab21, QWidget):
    changed = Signal()

    def __init__(self, main, doc, path=None, name=None):
        super().__init__()
        self.main = main
        self.doc = doc
        self.path = path
        self.name = name or (os.path.basename(path) if path else "Documento nuevo.pdf")
        self.modified = path is None
        self.pixmaps = [None] * doc.page_count
        self.undo_stack, self.redo_stack = [], []
        self.hits = {}
        self.firmas_pendientes = []      # [(página, rect, id de firma)] por firmar al guardar
        self.firmado = False
        self.search_term = ""
        self._render_queue = []
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._render_some)

        # --- barra lateral: selección
        side = QFrame()
        side.setObjectName("sidebar")
        side.setMinimumWidth(190)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)
        selbox = QVBoxLayout()
        selbox.setContentsMargins(12, 10, 12, 6)
        selbox.setSpacing(4)
        self.sel_edit = QLineEdit()
        self.sel_edit.setPlaceholderText("Seleccionar páginas: ej. 1-3, 7, 120-140")
        self.sel_edit.setToolTip("Escribe números o rangos y pulsa Enter")
        self.sel_edit.returnPressed.connect(self.select_from_text)
        links = QHBoxLayout()
        links.setSpacing(0)
        b_all = QPushButton("Todas")
        b_none = QPushButton("Ninguna")
        b_inv = QPushButton("Invertir")
        for b in (b_all, b_none, b_inv):
            b.setObjectName("link")
            b.setCursor(Qt.PointingHandCursor)
            links.addWidget(b)
        links.addStretch()
        b_all.clicked.connect(lambda: self.list.selectAll())
        b_none.clicked.connect(lambda: self.list.clearSelection())
        b_inv.clicked.connect(self.invert_selection)
        self.count_label = QLabel()
        self.count_label.setObjectName("muted")
        selbox.addWidget(self.sel_edit)
        selbox.addLayout(links)
        selbox.addWidget(self.count_label)
        sl.addLayout(selbox)

        # --- miniaturas
        self.list = ThumbList(self)
        self.list.itemSelectionChanged.connect(self._on_selection)
        self.list.currentRowChanged.connect(lambda r: self._view_timer.start(40))
        self.list.itemDoubleClicked.connect(lambda it: self.preview(self.list.row(it)))
        self.list.moveRequested.connect(self.move_pages)
        self.list.filesDropped.connect(self._files_dropped)
        self.list.customContextMenuRequested.connect(self._context_menu)
        for k in (Qt.Key_Return, Qt.Key_Enter):
            sc = QShortcut(QKeySequence(k), self.list, self._preview_current)
            sc.setContext(Qt.WidgetShortcut)
        sl.addWidget(self.list, 1)

        self.export_zone = QPushButton(make_icon("export", "#FFFFFF"), "  Guardar selección como PDF aparte…")
        self.export_zone.setObjectName("sideExport")
        self.export_zone.setIconSize(QSize(26, 26))
        self.export_zone.setCursor(Qt.PointingHandCursor)
        self.export_zone.setToolTip("Guarda solo las páginas seleccionadas en un PDF nuevo, con el nombre y la carpeta que elijas (Ctrl+E)")
        self.export_zone.clicked.connect(self.export_selection)
        zw = QHBoxLayout()
        zw.setContentsMargins(10, 8, 10, 10)
        zw.addWidget(self.export_zone)
        sl.addLayout(zw)

        # --- página en grande
        self.viewer = PageViewer(self)
        self._view_timer = QTimer(self)
        self._view_timer.setSingleShot(True)
        self._view_timer.timeout.connect(self.refresh_viewer)

        self.search_panel = self._build_search_panel()
        self.search_panel.hide()

        self.split = QSplitter(Qt.Horizontal)
        self.split.setHandleWidth(6)
        self.split.addWidget(side)
        self.split.addWidget(self.viewer)
        self.split.addWidget(self.search_panel)
        self.split.setStretchFactor(0, 0)
        self.split.setStretchFactor(1, 1)
        self.split.setCollapsible(0, False)
        self.split.setCollapsible(1, False)
        self.split.setSizes([360, 900, 0])
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.split)

        self.set_thumb_size(main.thumb_size)
        self.rebuild_items()
        self.render_all()
        self.list.setCurrentRow(0)
        self.list.clearSelection()
        self._view_timer.start(0)

    def refresh_viewer(self):
        r = self.list.currentRow()
        if r < 0 and self.doc.page_count:
            r = 0
        if r >= 0:
            self.viewer.show_row(r)

    # ---------------------------------------------------------------- general
    def base_name(self):
        return os.path.splitext(self.name)[0]

    def tab_title(self):
        return ("🔒 " if self.seguridad else "") + ("✍ " if self.firmado else "") + ("● " if self.modified else "") + self.name

    def selected_rows(self):
        return sorted(self.list.row(i) for i in self.list.selectedItems())

    def set_thumb_size(self, w):
        self.list.setIconSize(QSize(w, int(w * 1.3)))
        self.list.setGridSize(QSize(w + 28, int(w * 1.3) + 42))

    def rebuild_items(self, select_rows=None):
        self.list.blockSignals(True)
        self.list.clear()
        for i in range(self.doc.page_count):
            it = QListWidgetItem(self._icon_for(i), str(i + 1))
            it.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)
            self.list.addItem(it)
        if select_rows:
            for r in select_rows:
                if 0 <= r < self.list.count():
                    self.list.item(r).setSelected(True)
            self.list.setCurrentRow(min(select_rows), QItemSelectionModel.NoUpdate)
            self.list.scrollToItem(self.list.item(min(select_rows)))
        self.list.blockSignals(False)
        self._on_selection()
        self._view_timer.start(0)

    def _icon_for(self, i):
        pm = self.pixmaps[i] if i < len(self.pixmaps) else None
        if pm is None:
            page = self.doc[i]
            h = int(RENDER_W * page.rect.height / max(page.rect.width, 1))
            pm = QPixmap(RENDER_W, max(h, 10))
            pm.fill(QColor(SURFACE))
        hits = self.hits.get(i)
        if hits:
            pm = QPixmap(pm)
            p = QPainter(pm)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(LAVENDER), 9))
            p.setBrush(Qt.NoBrush)
            p.drawRect(pm.rect().adjusted(4, 4, -4, -4))
            txt = str(len(hits))
            f = QFont()
            f.setPixelSize(30)
            f.setBold(True)
            p.setFont(f)
            bw = max(50, 24 + 18 * len(txt))
            r = QRectF(pm.width() - bw - 12, 12, bw, 46)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(LAVENDER))
            p.drawRoundedRect(r, 23, 23)
            p.setPen(QColor("white"))
            p.drawText(r, Qt.AlignCenter, txt)
            p.end()
        return QIcon(pm)

    def refresh_icon(self, i):
        if 0 <= i < self.list.count():
            self.list.item(i).setIcon(self._icon_for(i))

    def render_all(self, rows=None):
        rows = list(range(self.doc.page_count)) if rows is None else rows
        for r in rows:
            if 0 <= r < len(self.pixmaps):
                self.pixmaps[r] = None
        pending = [r for r in range(len(self.pixmaps)) if self.pixmaps[r] is None and r not in rows]
        self._render_queue = [r for r in rows if 0 <= r < len(self.pixmaps)] + pending
        self._view_timer.start(0)
        if not self._timer.isActive():
            self._timer.start(0)

    def _render_some(self):
        if not self._render_queue:
            self._timer.stop()
            return
        vis = self.list.viewport().rect()
        visible = [r for r in self._render_queue
                   if r < self.list.count() and self.list.visualItemRect(self.list.item(r)).intersects(vis)]
        batch = (visible or self._render_queue)[:6]
        for r in batch:
            self._render_queue.remove(r)
            if r < self.doc.page_count:
                try:
                    self.pixmaps[r] = render_page(self.doc[r], RENDER_W)
                except Exception:
                    pm = QPixmap(RENDER_W, int(RENDER_W * 1.3))
                    pm.fill(QColor("#FDE2E2"))
                    self.pixmaps[r] = pm
                self.refresh_icon(r)

    def _on_selection(self):
        n, s = self.doc.page_count, len(self.list.selectedItems())
        txt = f"{n} página{'s' if n != 1 else ''}"
        if s:
            txt += f"  ·  <b style='color:{PINK_DARK}'>{s} seleccionada{'s' if s != 1 else ''}</b>"
        self.count_label.setText(txt)
        if hasattr(self, "export_zone"):
            self.export_zone.setEnabled(s > 0)
            self.export_zone.setText(f"  Guardar {s} página{'s' if s != 1 else ''} como PDF aparte…" if s
                                     else "  Selecciona páginas para guardarlas aparte")
        if hasattr(self, "viewer"):
            self.viewer.update_header()
        self.changed.emit()

    def select_rows(self, rows):
        self.list.blockSignals(True)
        self.list.clearSelection()
        for r in rows:
            self.list.item(r).setSelected(True)
        self.list.blockSignals(False)
        if rows:
            self.list.scrollToItem(self.list.item(rows[0]))
        self._on_selection()

    def select_from_text(self):
        try:
            rows = parse_ranges(self.sel_edit.text(), self.doc.page_count)
        except ValueError as ex:
            self.main.flash(str(ex), error=True)
            return
        self.select_rows(rows)
        self.list.setFocus()
        self.main.flash(f"{len(rows)} página{'s' if len(rows) != 1 else ''} seleccionada{'s' if len(rows) != 1 else ''}. "
                        "Ahora puedes exportarlas, girarlas o eliminarlas.")

    def invert_selection(self):
        sel = set(self.selected_rows())
        self.select_rows([i for i in range(self.doc.page_count) if i not in sel])

    def _preview_current(self):
        r = self.list.currentRow()
        if r >= 0:
            self.preview(r)

    def preview(self, row):
        PreviewDialog(self, row).exec()

    def _context_menu(self, pos):
        item = self.list.itemAt(pos)
        m = QMenu(self)
        if item is None:
            m.addAction(make_icon("insert"), "Insertar páginas de otro archivo al final…",
                        lambda: self.insert_from_dialog(self.doc.page_count))
            pa = m.addAction(make_icon("paste"), "Pegar páginas aquí (Ctrl+V)", self.paste_pages)
            pa.setEnabled(bool(self.main.page_clipboard))
            m.exec(self.list.viewport().mapToGlobal(pos))
            return
        if not item.isSelected():
            self.select_rows([self.list.row(item)])
        row = self.list.row(item)
        m.addAction(make_icon("fit"), "Ver detalle en pantalla grande", lambda: self.preview(row))
        m.addAction(make_icon("export"), "Guardar como PDF aparte…", self.export_selection)
        m.addAction(make_icon("print"), "Imprimir estas páginas…", lambda: self.main.print_current(only_selection=True))
        m.addSeparator()
        m.addAction(make_icon("copy"), "Copiar páginas (Ctrl+C)", self.copy_pages)
        m.addAction(make_icon("cut"), "Cortar páginas (Ctrl+X)", lambda: self.copy_pages(cut=True))
        pa = m.addAction(make_icon("paste"), "Pegar después de esta (Ctrl+V)", self.paste_pages)
        pa.setEnabled(bool(self.main.page_clipboard))
        sm = m.addMenu(make_icon("send"), "Enviar a otro documento")
        self.send_menu(sm)
        m.addAction("Mover a la posición…", self.move_to_position)
        m.addSeparator()
        m.addAction(make_icon("rotate"), "Girar a la derecha", lambda: self.rotate(90))
        m.addAction("Girar a la izquierda", lambda: self.rotate(-90))
        m.addAction(make_icon("insert"), "Insertar páginas de otro archivo antes de esta…", lambda: self.insert_from_dialog(row))
        m.addAction("Insertar páginas de otro archivo después de esta…", lambda: self.insert_from_dialog(row + 1))
        m.addSeparator()
        m.addAction(make_icon("delete"), "Eliminar", self.delete_selected)
        m.exec(self.list.viewport().mapToGlobal(pos))

    # ---------------------------------------------------------------- deshacer
    def _snapshot(self):
        return (self.doc.tobytes(), list(self.pixmaps), self.modified)

    def _push_undo(self, label):
        self.undo_stack.append((label, self._snapshot()))
        while len(self.undo_stack) > UNDO_LIMIT or (
                len(self.undo_stack) > 1 and sum(len(s[1][0]) for s in self.undo_stack) > UNDO_MAX_BYTES):
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def _restore(self, snap):
        data, pixmaps, modified = snap
        self.doc = pymupdf.open(stream=data, filetype="pdf")
        self.pixmaps = list(pixmaps)
        self.modified = modified
        self.rebuild_items()
        self.render_all([])
        self._rerun_search()

    def undo(self):
        if not self.undo_stack:
            return
        label, snap = self.undo_stack.pop()
        self.redo_stack.append((label, self._snapshot()))
        self._restore(snap)
        self.changed.emit()
        self.main.flash(f"Deshecho: {label}")

    def redo(self):
        if not self.redo_stack:
            return
        label, snap = self.redo_stack.pop()
        self.undo_stack.append((label, self._snapshot()))
        self._restore(snap)
        self.modified = True
        self.changed.emit()
        self.main.flash(f"Rehecho: {label}")

    def _after_change(self, select_rows=None, rerender=None):
        self.modified = True
        self.rebuild_items(select_rows)
        self.render_all(rerender or [])
        self._rerun_search()
        self.changed.emit()

    # ---------------------------------------------------------------- operaciones
    def delete_rows(self, rows, label="Eliminar páginas"):
        rows = sorted(set(rows))
        if not rows:
            return False
        if len(rows) >= self.doc.page_count:
            QMessageBox.information(self, "No se puede eliminar todo",
                                    "Un PDF necesita al menos una página.\n"
                                    "Deja sin seleccionar las páginas que quieras conservar.")
            return False
        self._push_undo(label)
        self.doc.delete_pages(rows)
        for r in reversed(rows):
            del self.pixmaps[r]
        nxt = min(rows[0], self.doc.page_count - 1)
        self._after_change([nxt])
        self.main.flash(f"Se eliminaron {len(rows)} página{'s' if len(rows) != 1 else ''}. "
                        "Puedes deshacer con Ctrl+Z.")
        return True

    def delete_selected(self):
        return self.delete_rows(self.selected_rows())

    def rotate(self, deg=90):
        rows = self.selected_rows()
        if not rows:
            return
        self._push_undo("Girar")
        for r in rows:
            page = self.doc[r]
            page.set_rotation((page.rotation + deg) % 360)
        self._after_change(rows, rerender=rows)

    def move_pages(self, rows, target):
        n = self.doc.page_count
        rows = sorted(rows)
        rest = [i for i in range(n) if i not in rows]
        insert_at = target - sum(1 for r in rows if r < target)
        order = rest[:insert_at] + rows + rest[insert_at:]
        if order == list(range(n)):
            return
        self._push_undo("Mover páginas")
        self.doc.select(order)
        self.pixmaps = [self.pixmaps[i] for i in order]
        self._after_change(list(range(insert_at, insert_at + len(rows))))

    def insert_doc_at(self, src_doc, at, label="Pegar páginas"):
        n = src_doc.page_count
        if n == 0:
            return
        self._push_undo(label)
        self.doc.insert_pdf(src_doc, start_at=at)
        self.pixmaps[at:at] = [None] * n
        rows = list(range(at, at + n))
        self._after_change(rows, rerender=rows)

    def insert_point(self):
        sel = self.selected_rows()
        return (sel[-1] + 1) if sel else self.doc.page_count

    def copy_pages(self, cut=False):
        rows = self.selected_rows()
        if not rows:
            self.main.flash("Primero selecciona las páginas que quieres copiar.", error=True)
            return
        self.main.page_clipboard = (subset_doc(self.doc, rows).tobytes(), len(rows), self.name)
        if cut:
            if len(rows) >= self.doc.page_count:
                self.main.flash("Se copiaron todas las páginas; no se cortan porque un PDF necesita al menos una.")
                return
            self.delete_rows(rows, "Cortar páginas")
            self.main.flash(f"✂ {len(rows)} página{'s' if len(rows) != 1 else ''} cortada{'s' if len(rows) != 1 else ''}. "
                            "Ve al lugar o documento donde las quieras y pulsa Ctrl+V.")
        else:
            self.main.flash(f"{len(rows)} página{'s' if len(rows) != 1 else ''} copiada{'s' if len(rows) != 1 else ''}. "
                            "Ve al lugar o documento donde las quieras y pulsa Ctrl+V.")
        self.changed.emit()

    def paste_pages(self):
        clip = self.main.page_clipboard
        if not clip:
            return
        data, n, origin = clip
        at = self.insert_point()
        self.insert_doc_at(pymupdf.open(stream=data, filetype="pdf"), at)
        self.main.flash(f"Se pegaron {n} página{'s' if n != 1 else ''} de «{origin}» en la posición {at + 1}.")

    def send_to(self, target, move=False):
        rows = self.selected_rows()
        if not rows or target is self:
            return
        sub = subset_doc(self.doc, rows)
        target.insert_doc_at(sub, target.doc.page_count, "Recibir páginas")
        verb = "movieron" if move else "copiaron"
        if move:
            if len(rows) >= self.doc.page_count:
                verb = "copiaron"
            else:
                self.delete_rows(rows, "Mover páginas a otro documento")
        self.main.flash(f"Se {verb} {len(rows)} página{'s' if len(rows) != 1 else ''} al final de «{target.name}».")
        self.main.update_ui()

    def send_to_new(self):
        rows = self.selected_rows()
        if not rows:
            return
        sub = subset_doc(self.doc, rows)
        self.main.add_tab(pymupdf.open(stream=sub.tobytes(), filetype="pdf"), None,
                          f"{self.base_name()} - págs {ranges_text(rows)}.pdf",
                          pixmaps=[self.pixmaps[r] for r in rows])

    def move_to_position(self):
        rows = self.selected_rows()
        if not rows:
            return
        n, ok = QInputDialog.getInt(self, "Mover páginas",
                                    f"¿A qué posición muevo {'la página' if len(rows) == 1 else f'las {len(rows)} páginas'}?\n"
                                    f"(1 = al inicio, {self.doc.page_count} = al final)",
                                    rows[0] + 1, 1, self.doc.page_count)
        if not ok:
            return
        rest = [i for i in range(self.doc.page_count) if i not in rows]
        k = max(0, min(len(rest), n - 1))
        target = rest[k] if k < len(rest) else self.doc.page_count
        target_index = target if k < len(rest) else self.doc.page_count
        self.move_pages(rows, target_index)

    def send_menu(self, menu):
        """Llena un menú con 'Copiar a / Mover a' los otros documentos abiertos."""
        menu.clear()
        others = [self.main.tabs.widget(i) for i in range(self.main.tabs.count())
                  if self.main.tabs.widget(i) is not self]
        has = bool(self.selected_rows())
        for o in others:
            a = menu.addAction(make_icon("copy"), f"Copiar al final de «{o.name}»", lambda o=o: self.send_to(o))
            a.setEnabled(has)
        for o in others:
            a = menu.addAction(make_icon("cut"), f"Mover al final de «{o.name}»", lambda o=o: self.send_to(o, move=True))
            a.setEnabled(has)
        if others:
            menu.addSeparator()
        a = menu.addAction(make_icon("duplicate"), "A un documento nuevo (pestaña)", self.send_to_new)
        a.setEnabled(has)
        if not others:
            note = menu.addAction("Abre otro documento para poder enviarle páginas")
            note.setEnabled(False)

    def insert_pdf_at(self, paths, at):
        """Pone las páginas de otros PDF en la posición indicada."""
        docs = []
        for p in paths:
            try:
                d = open_pdf_file(p, self)
                if d is not None:
                    docs.append((p, d))
            except Exception:
                QMessageBox.warning(self, "No se pudo leer",
                                    f"«{os.path.basename(p)}» no parece ser un PDF válido o está dañado.")
        if not docs:
            return
        self._push_undo("Insertar páginas")
        pos = at
        total = 0
        for _, d in docs:
            self.doc.insert_pdf(d, start_at=pos)
            self.pixmaps[pos:pos] = [None] * d.page_count
            pos += d.page_count
            total += d.page_count
        new_rows = list(range(at, at + total))
        self._after_change(new_rows, rerender=new_rows)
        self.main.flash(f"Se insertaron {total} página{'s' if total != 1 else ''} desde la posición {at + 1}. "
                        "Quedaron seleccionadas.")

    def insert_from_dialog(self, at=None):
        if at is None:
            sel = self.selected_rows()
            at = (sel[-1] + 1) if sel else self.doc.page_count
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Elegir el archivo con las páginas a insertar", self.main.last_dir,
            "PDF, Word y Excel (*.pdf *.docx *.doc *.docm *.rtf *.odt *.xlsx *.xls *.xlsm *.ods *.csv)")
        if paths:
            self.main.last_dir = os.path.dirname(paths[0])
            self.main.add_to_current(paths, at=at)

    def _files_dropped(self, paths, target):
        m = QMenu(self)
        names = ", ".join(os.path.basename(p) for p in paths[:2]) + ("…" if len(paths) > 2 else "")
        a_ins = m.addAction(make_icon("insert", PINK), f"Insertar sus páginas aquí (antes de la página {target + 1})"
                            if target < self.doc.page_count else "Insertar sus páginas al final")
        a_open = m.addAction(make_icon("open"), "Abrirlo aparte, en otra pestaña")
        m.setToolTip(names)
        chosen = m.exec(self.cursor().pos())
        if chosen is a_ins:
            self.insert_pdf_at(paths, target)
        elif chosen is a_open:
            self.main.open_paths(paths)

    # --- exportar: el corazón de la app
    def temp_pdf_for(self, rows):
        """PDF temporal con esas páginas, para arrastrarlo fuera (al Escritorio o una carpeta)."""
        try:
            os.makedirs(TEMP_DIR, exist_ok=True)
            fname = safe_filename(f"{self.base_name()} - págs {ranges_text(rows)}")[:150] + ".pdf"
            path = os.path.join(TEMP_DIR, fname)
            sub = subset_doc(self.doc, rows)
            save_doc(sub, path)
            sub.close()
            return path
        except Exception as ex:
            self.last_temp_error = repr(ex) + " " + ascii(locals().get("path"))
            return None

    def export_selection(self):
        rows = self.selected_rows()
        if not rows:
            self.main.flash("Primero selecciona las páginas que quieres sacar a un PDF aparte.", error=True)
            return None
        return self.export_rows(rows)

    def export_rows(self, rows):
        suggested = safe_filename(f"{self.base_name()} - págs {ranges_text(rows)}")[:150] + ".pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, f"Guardar {len(rows)} página{'s' if len(rows) != 1 else ''} como PDF",
            os.path.join(self.main.last_dir, suggested), "Documento PDF (*.pdf)")
        if not path:
            return None
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            sub = subset_doc(self.doc, rows)
            save_doc(sub, path)
            sub.close()
        except Exception as ex:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "No se pudo guardar",
                                 f"No fue posible guardar el archivo.\n¿Está abierto en otro programa?\n\nDetalle: {ex}")
            return None
        QApplication.restoreOverrideCursor()
        self.main.last_dir = os.path.dirname(path)
        self.main.flash(f"✦ Listo: {os.path.basename(path)} ({len(rows)} página{'s' if len(rows) != 1 else ''})")
        self.main.notify_saved(path, len(rows))
        return path

    def duplicate(self):
        new = pymupdf.open(stream=self.doc.tobytes(), filetype="pdf")
        self.main.add_tab(new, None, f"Copia de {self.base_name()}.pdf", pixmaps=list(self.pixmaps))
        self.main.flash("Se creó una copia en una pestaña nueva. El original no cambia.")

    def split_doc(self):
        dlg = SplitDialog(self, self.doc.page_count)
        if dlg.exec() != QDialog.Accepted:
            return
        parts = dlg.result_parts
        folder = QFileDialog.getExistingDirectory(self, "¿En qué carpeta guardo las partes?", self.main.last_dir)
        if not folder:
            return
        written = []
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            for k, rows in enumerate(parts, 1):
                part = subset_doc(self.doc, rows)
                fname = safe_filename(f"{self.base_name()} - parte {k} (págs {ranges_text(rows)})")[:150] + ".pdf"
                out = os.path.join(folder, fname)
                save_doc(part, out)
                part.close()
                written.append(out)
        except Exception as ex:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "No se pudo dividir", f"Ocurrió un problema al guardar:\n{ex}")
            return
        QApplication.restoreOverrideCursor()
        self.main.last_dir = folder
        box = QMessageBox(self)
        box.setWindowTitle("Listo ✦")
        box.setText(f"Se crearon {len(written)} archivo{'s' if len(written) != 1 else ''} en:\n{folder}")
        open_btn = box.addButton("Abrir carpeta", QMessageBox.ActionRole)
        box.addButton("Cerrar", QMessageBox.AcceptRole)
        box.exec()
        if box.clickedButton() is open_btn:
            open_in_system(folder)

    # ---------------------------------------------------------------- búsqueda (para ubicar páginas)
    def _build_search_panel(self):
        w = QFrame()
        w.setObjectName("searchPanel")
        w.setMinimumWidth(280)
        w.setMaximumWidth(460)
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 14)
        head = QHBoxLayout()
        title = QLabel("Páginas encontradas")
        title.setObjectName("panelTitle")
        close = QToolButton()
        close.setIcon(make_icon("close", MUTED))
        close.setToolTip("Cerrar búsqueda (Esc)")
        close.setAutoRaise(True)
        close.clicked.connect(self.clear_search)
        head.addWidget(title, 1)
        head.addWidget(close)
        lay.addLayout(head)
        self.search_summary = QLabel()
        self.search_summary.setWordWrap(True)
        lay.addWidget(self.search_summary)
        self.results = QListWidget()
        self.results.setObjectName("results")
        self.results.setWordWrap(True)
        self.results.itemClicked.connect(self._result_clicked)
        self.results.itemDoubleClicked.connect(lambda it: self.preview(it.data(Qt.UserRole)))
        lay.addWidget(self.results, 1)
        lay.addWidget(QLabel("Con esas páginas:"))
        self.b_sel_hits = QPushButton(make_icon("select", PINK_DARK), "  Seleccionarlas")
        self.b_exp_hits = QPushButton(make_icon("export", PINK_DARK), "  Guardarlas como PDF aparte…")
        self.b_del_hits = QPushButton(make_icon("delete", VERMILION), "  Quitarlas del documento")
        self.b_sel_hits.clicked.connect(lambda: self.select_rows(sorted(self.hits)))
        self.b_exp_hits.clicked.connect(lambda: self.export_rows(sorted(self.hits)))
        self.b_del_hits.clicked.connect(self.delete_hit_pages)
        for b in (self.b_sel_hits, self.b_exp_hits, self.b_del_hits):
            b.setObjectName("panelBtn")
            lay.addWidget(b)
        return w

    def search(self, term):
        self.search_term = term.strip()
        if not self.search_term:
            self.clear_search()
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self._do_search()
        finally:
            QApplication.restoreOverrideCursor()
        if not self.search_panel.isVisible():
            self.search_panel.show()
            sizes = self.split.sizes()
            side_w, total = sizes[0], sum(sizes)
            an = QVariantAnimation(self)
            an.setDuration(320)
            an.setStartValue(0)
            an.setEndValue(340)
            an.setEasingCurve(QEasingCurve.OutCubic)
            an.valueChanged.connect(lambda v: self.split.setSizes([side_w, max(300, total - side_w - int(v)), int(v)]))
            _keep(an).start()

    def _do_search(self):
        old = set(self.hits)
        self.hits = {}
        self.results.clear()
        has_text = False
        term_low = self.search_term.lower()
        for i in range(self.doc.page_count):
            page = self.doc[i]
            if not has_text and page.get_text("text").strip():
                has_text = True
            rects = page.search_for(self.search_term)
            if rects:
                self.hits[i] = rects
                r = rects[0]
                line = page.get_textbox(pymupdf.Rect(0, r.y0, page.rect.width, r.y1)).strip()
                line = re.sub(r"\s+", " ", line)
                if len(line) > 90:
                    idx = line.lower().find(term_low)
                    a = max(0, idx - 35)
                    line = ("…" if a else "") + line[a:a + 90] + "…"
                more = f"  (+{len(rects) - 1})" if len(rects) > 1 else ""
                it = QListWidgetItem(f"Página {i + 1}{more}\n{line or self.search_term}")
                it.setData(Qt.UserRole, i)
                self.results.addItem(it)
        total = sum(len(v) for v in self.hits.values())
        pages = len(self.hits)
        if total:
            self.search_summary.setText(
                f"«<b>{self.search_term}</b>» está en <b>{pages}</b> página{'s' if pages != 1 else ''}.")
        elif not has_text:
            self.search_summary.setText(
                "Este PDF no tiene texto que se pueda buscar. Probablemente es un documento "
                "escaneado (son fotos de páginas). Usa las miniaturas o «Seleccionar páginas».")
        else:
            self.search_summary.setText(f"No se encontró «<b>{self.search_term}</b>».")
        for b in (self.b_sel_hits, self.b_exp_hits, self.b_del_hits):
            b.setEnabled(bool(total))
        for i in old | set(self.hits):
            self.refresh_icon(i)
        if self.hits:
            first = min(self.hits)
            self.list.setCurrentRow(first, QItemSelectionModel.NoUpdate)
            self.list.scrollToItem(self.list.item(first))
        self._view_timer.start(0)

    def _rerun_search(self):
        if self.search_term:
            self._do_search()
        elif self.hits:
            self.hits = {}

    def clear_search(self):
        old = set(self.hits)
        self.search_term = ""
        self.hits = {}
        self.results.clear()
        self.search_panel.hide()
        for i in old:
            self.refresh_icon(i)
        self.main.search_box.clear()
        self._view_timer.start(0)

    def _result_clicked(self, it):
        r = it.data(Qt.UserRole)
        self.list.setCurrentRow(r, QItemSelectionModel.NoUpdate)
        self.list.scrollToItem(self.list.item(r))

    def delete_hit_pages(self):
        rows = sorted(self.hits)
        if not rows:
            return
        ans = QMessageBox.question(
            self, "Quitar páginas",
            f"¿Quitar del documento las {len(rows)} página{'s' if len(rows) != 1 else ''} donde aparece «{self.search_term}»?\n"
            f"Páginas: {ranges_text(rows)}\n\nPuedes deshacerlo con Ctrl+Z.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if ans == QMessageBox.Yes:
            self.delete_rows(rows, "Quitar páginas encontradas")

    # ---------------------------------------------------------------- guardar
    def save(self, path):
        cif = herramientas.opciones_cifrado(self.seguridad)
        data = save_doc(self.doc, path, **cif)
        if cif:   # en pantalla se sigue trabajando con la versión sin cifrar
            data = self.doc.tobytes(garbage=4, deflate=True, use_objstms=1)
        self.doc = pymupdf.open(stream=data, filetype="pdf")
        self.path = path
        self.name = os.path.basename(path)
        self.modified = False
        self.changed.emit()


# ---------------------------------------------------------------------------
# Pantalla de bienvenida
# ---------------------------------------------------------------------------
class SparkleCard(QFrame):
    """Recuadro con destellos que titilan despacio y una lunita."""
    def __init__(self):
        super().__init__()
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(60)

    def paintEvent(self, e):
        super().paintEvent(e)
        import math
        t = self._clock.elapsed() / 1000.0
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        w, h = self.width(), self.height()
        draw_branch(p, w - 8, 18, 1.0, flip=True, alpha=0.95)
        draw_branch(p, 8, h - 70, 0.7, flip=False, alpha=0.8)
        for fx, fy, r, c in ((0.1, 0.16, 12, GOLD), (0.88, 0.2, 16, PETAL), (0.84, 0.8, 11, PETAL),
                             (0.14, 0.82, 14, PETAL), (0.94, 0.52, 7, GOLD), (0.05, 0.5, 7, PETAL),
                             (0.3, 0.1, 6, LAVENDER), (0.7, 0.9, 6, GOLD)):
            phase = (fx * 7.3 + fy * 3.1)
            k = 0.5 + 0.5 * math.sin(t * 1.6 + phase)
            col = QColor(c)
            col.setAlpha(int(70 + 150 * k))
            p.setBrush(col)
            p.drawPath(_star_path(w * fx, h * fy, r * (0.8 + 0.3 * k)))
        p.end()


class CatHelper(QToolButton):
    """La gatita de ayuda: flota suavemente; al hacer clic abre la ayuda."""
    def __init__(self, parent, on_click, size=96, bubble="¿Te ayudo?"):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Ayuda: cómo usar Olivia")
        self.setAutoRaise(True)
        self.setObjectName("catHelper")
        self._pm = asset_pixmap("olivia_head", size)
        self._size = size
        self._bubble = bubble
        self.setFixedSize(size + 150, size + 10)
        self.clicked.connect(on_click)
        self.clock = QElapsedTimer()
        self.clock.start()
        self._hover = False
        tm = QTimer(self)
        tm.timeout.connect(self.update)
        tm.start(40)

    def enterEvent(self, e):
        self._hover = True
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        super().leaveEvent(e)

    def paintEvent(self, e):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = self.clock.elapsed() / 1000.0
        bob = 4 * math.sin(t * 2.4) - (4 if self._hover else 0)
        x = self.width() - self._size - 4
        p.drawPixmap(QPointF(x, 5 + bob), self._pm)
        # burbuja
        f = QFont(self.font())
        f.setPointSize(10)
        f.setBold(True)
        p.setFont(f)
        w = p.fontMetrics().horizontalAdvance(self._bubble) + 26
        r = QRectF(x - w - 6, 14 + bob * 0.5, w, 32)
        p.setPen(QPen(QColor(PINK if self._hover else LINE), 1.5))
        p.setBrush(QColor(PINK_SOFT if self._hover else SURFACE))
        p.drawRoundedRect(r, 16, 16)
        p.setPen(QColor(PINK_DARK))
        p.drawText(r, Qt.AlignCenter, self._bubble)
        p.end()


class Welcome(QFrame):
    filesDropped = Signal(list)
    openClicked = Signal()
    helpClicked = Signal()
    scanClicked = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("welcome")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 30, 40, 20)
        self.card = SparkleCard()
        self.card.setObjectName("dropCard")
        row = QHBoxLayout(self.card)
        row.setContentsMargins(40, 30, 40, 30)
        row.setSpacing(30)
        self.logo = QLabel()
        self.logo.setAlignment(Qt.AlignCenter)
        row.addStretch(1)
        row.addWidget(self.logo, 0, Qt.AlignVCenter)
        col = QVBoxLayout()
        col.setSpacing(4)
        col.addStretch()
        t0 = QLabel("OLIVIA")
        t0.setObjectName("brand")
        t0b = QLabel("pdf")
        t0b.setObjectName("brandLight")
        t1 = QLabel(TAGLINE + " Quita, pon, ordena y saca a un PDF aparte\nlas páginas que necesitas.")
        t1.setObjectName("lead")
        t = QLabel("Abre un PDF para empezar")
        t.setObjectName("dropTitle")
        t2 = QLabel("También un Word o un Excel: Olivia lo pasa a PDF sin cambiar nada.")
        t2.setObjectName("muted")
        b = QPushButton("Abrir archivo…")
        b.setObjectName("primary")
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(self.openClicked)
        bs = QPushButton(make_icon("scan"), " Escanear documento…")
        bs.setCursor(Qt.PointingHandCursor)
        bs.clicked.connect(self.scanClicked)
        bs.setProperty("icon_name", "scan")
        self.b_scan = bs
        note = QLabel("Complemento de Corto Suite · un producto de the empire")
        note.setObjectName("muted")
        col.addWidget(t0)
        col.addWidget(t0b)
        col.addSpacing(10)
        col.addWidget(t1)
        col.addSpacing(28)
        col.addWidget(t)
        col.addWidget(t2)
        col.addSpacing(14)
        fila_b = QHBoxLayout()
        fila_b.addWidget(b)
        fila_b.addWidget(bs)
        fila_b.addStretch()
        col.addLayout(fila_b)
        col.addSpacing(30)
        col.addWidget(note)
        col.addStretch()
        row.addLayout(col)
        row.addStretch(1)
        outer.addWidget(self.card, 1)
        self.cat = CatHelper(self.card, lambda: self.helpClicked.emit())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.cat.move(self.card.width() - self.cat.width() - 24, self.card.height() - self.cat.height() - 18)
        h = max(260, min(560, int(self.height() * 0.72)))
        self.logo.setPixmap(asset_pixmap("olivia", h))

    def _hover(self, on):
        self.card.setProperty("hover", on)
        self.card.style().unpolish(self.card)
        self.card.style().polish(self.card)

    def dragEnterEvent(self, e):
        if is_supported_drop(e.mimeData()) and e.source() is None:
            e.acceptProposedAction()
            self._hover(True)

    def dragLeaveEvent(self, e):
        self._hover(False)

    def dropEvent(self, e):
        self._hover(False)
        self.filesDropped.emit([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])


# ---------------------------------------------------------------------------
# Ventana principal
# ---------------------------------------------------------------------------
HELP_HTML = f"""
<h2 style="margin-top:0;color:{PINK_DARK}">Cómo usar {APP_NAME}</h2>
<p>Esta app no cambia el contenido de las páginas: sirve para <b>quitar, poner, girar, ordenar</b>,
<b>pasar páginas de un documento a otro</b> y <b>sacar páginas a un PDF aparte</b>.</p>
<ol>
<li><b>Abre:</b> botón <i>Abrir</i> (Ctrl+O). Si ya tienes un documento abierto, te pregunta si lo
<i>agregas</i> a ese documento o lo abres en otra pestaña. Los Word y Excel se convierten a PDF sin cambiar nada.</li>
<li><b>Ubica las páginas:</b> miniaturas a la izquierda (ensancha la barra para ver 1, 2 o 3 columnas);
la página en la que haces clic se ve en grande a la derecha. Deja el mouse quieto sobre una miniatura para una vista rápida.
También puedes escribir los números (<code>120-135, 140</code>) y pulsar Enter, o buscar una palabra.</li>
<li><b>Selecciona:</b> clic en una miniatura; <i>Ctrl</i> para sumar sueltas, <i>Mayús</i> para un bloque seguido.</li>
<li><b>Sácalas a un PDF aparte:</b> botón <i>Exportar</i> (Ctrl+E) o el botón rosado de abajo a la izquierda.
Eliges nombre y carpeta, y listo.</li>
<li><b>Pásalas a otro documento:</b> <i>Copiar</i> (Ctrl+C) o <i>Cortar</i> (Ctrl+X), ve a la otra pestaña,
selecciona la página después de la cual las quieres, y <i>Pegar</i> (Ctrl+V). O usa <i>Enviar a</i> para copiarlas
o moverlas al final de otro documento abierto.</li>
<li><b>Organiza:</b> <i>Girar</i>, <i>Eliminar</i>, <i>Insertar</i>, arrastrar miniaturas para cambiar el orden,
o clic derecho → <i>Mover a la posición…</i></li>
<li><b>Convertir:</b> un Word o Excel, o una carpeta completa (menú de la flechita en <i>Convertir</i>): crea una
carpeta «… (PDF)» con la misma estructura y los mismos nombres.</li>
<li><b>Imprimir</b> (Ctrl+P): elige la impresora, las copias y qué imprimir (todo, la página actual,
un rango o solo las páginas seleccionadas). Cada página se ajusta a la hoja. Las opciones de color, doble cara o
bandeja están en <i>Propiedades</i>, que es el programa de tu impresora. La flechita del botón tiene la vista previa.</li>
<li><b>Tamaño:</b> al convertir un Word o Excel, el programa calcula tres versiones (Alta calidad, Equilibrado y
Más liviano) y te muestra cuánto pesa cada una antes de guardar. Para un PDF abierto, usa la flechita de
<i>Guardar</i> → <i>Reducir tamaño y guardar…</i></li>
<li><b>Guarda</b> si cambiaste el documento. Si te equivocas, <i>Deshacer</i> (Ctrl+Z).</li>
</ol>
<h3 style="color:{PINK_DARK}">Nuevo en la 2.1</h3>
<ul>
<li><b>Páginas</b> (botón con la escuadra): <i>Recortar márgenes</i> (al contenido o con medidas fijas),
<i>Numerar páginas</i> y <i>Encabezado y pie de página</i> (con número, total, fecha o nombre del archivo).
Cada uno muestra cómo queda antes de aplicarlo.</li>
<li><b>Abrir ▸ Unir una carpeta en un solo PDF:</b> junta todos los PDF de una carpeta (y los Word y Excel, que
se convierten) en el orden que elijas, con un marcador por archivo.</li>
<li><b>Abrir ▸ Comparar dos versiones:</b> muestra lado a lado qué texto se quitó (rojo), qué se agregó (verde) y
qué se ve distinto (dorado). Puedes guardar el informe en PDF.</li>
<li><b>Convertir ▸</b> <i>Comprimir un PDF</i>, <i>PDF a imágenes</i> (PNG o JPG por página) y
<i>Reconocer texto (OCR)</i>: vuelve buscable un escaneado, en español e inglés, sin internet.</li>
<li><b>Editar</b> (Ctrl+Mayús+E): aparece una barra sobre la página para resaltar, subrayar, tachar, dejar notas y
comentarios, dibujar, poner recuadros o texto nuevo, corregir una línea de texto, llenar formularios, firmar
(dibujada, escrita o con imagen) y tachar datos. Elige con la flecha y Supr borra la marca elegida. Esc para salir.</li>
<li><b>Proteger:</b> contraseña para abrir y permisos (imprimir, copiar, cambiar, comentar), quitar metadatos y
<i>Tachar datos sensibles</i>: busca nombres, cédulas, correos o teléfonos y los <b>borra del archivo</b>,
no solo los tapa.</li>
<li><b>Guardar ▸ Guardar como PDF/A:</b> la versión para conservar documentos a largo plazo.</li>
</ul>
<h3 style="color:{PINK_DARK}">Deshacer y rehacer</h3>
<ul>
<li>Junto a «Página N de M» están <b>Deshacer</b> (Ctrl+Z) y <b>Rehacer</b> (Ctrl+Y). Sirven para borrar, mover,
girar, insertar, editar y todo lo demás. Su flechita muestra el historial: eliges un paso y Olivia vuelve hasta ahí.
Guarda hasta 50 pasos por documento mientras está abierto.</li>
</ul>
<h3 style="color:{PINK_DARK}">Revista web (2.4)</h3>
<ul>
<li><b>Convertir ▸ Exportar como revista web</b> (también en Guardar ▸): convierte el documento en una revista para
internet. En computador se ve abierta, con las páginas que giran; en celular, una página a la vez para pasar con el
dedo, tocar dos veces para ampliar y pellizcar.</li>
<li>Olivia prepara tres versiones (<i>escritorio</i>, <i>celular</i> y <i>ligera</i> para conexiones lentas) y la
revista elige sola cuál mostrar según la pantalla y la conexión. Quien la ve puede cambiarla en Ajustes.</li>
<li>Tú decides qué botones tiene: compartir (WhatsApp, Facebook, X, LinkedIn, Telegram, correo, copiar enlace),
descargar el PDF, imprimir, buscar, índice, ver todas las páginas y pantalla completa. También título, color, tema
y logo.</li>
<li>Se entrega como <b>carpeta</b> para subir a tu servidor (con LEEME, código para insertar en otra página y
«configuracion.js» para cambiar cosas sin volver a exportar) o como <b>un solo archivo .html</b>.</li>
</ul>
<h3 style="color:{PINK_DARK}">Escanear (2.3)</h3>
<ul>
<li><b>Escanear</b> (botón de la barra, Ctrl+Mayús+D, o en la pantalla de inicio): elige escáner, color, resolución,
tamaño (carta, A4, oficio, foto, cédula…), brillo y contraste. <i>Vista previa</i> muestra el vidrio y puedes
arrastrar para escanear solo una parte. Escanea una hoja tras otra; gira, quita o reordena las páginas.</li>
<li><b>Guardar como PDF:</b> se abre en Olivia (documento nuevo o dentro del abierto) para seguir editando y guardar.
Puedes elegir el peso y reconocer el texto (OCR).</li>
<li><b>Guardar como imagen:</b> JPG, PNG, TIFF o BMP, con «Guardar como» en la carpeta que quieras.</li>
<li>Si el escáner no acepta algún ajuste, usa <i>el cuadro de escaneo de Windows</i> desde la misma ventana.</li>
</ul>
<h3 style="color:{PINK_DARK}">Firmar (2.2)</h3>
<ul>
<li><b>Editar ▸ Mis firmas:</b> la primera vez creas tu certificado y tu PIN. Luego agregas firmas (dibujada,
escrita o imagen), les pones nombre, eliges la de por defecto, cambias el PIN o exportas tu certificado.
Todo queda protegido con tu PIN y solo en tu sesión de Windows.</li>
<li><b>Editar ▸ Firmar:</b> pide tu PIN, eliges la firma y haces clic (o arrastras) donde va. Puedes poner varias.
Después <b>Guardar firmado</b>: Olivia firma digitalmente con tu certificado y guarda «… (firmado).pdf».
Cualquier lector de PDF lo muestra como firmado y avisa si alguien lo cambia después.</li>
<li><b>Proteger ▸ Ver firmas del documento:</b> quién firmó, cuándo y si el documento sigue igual.</li>
</ul>
<h3 style="color:{PINK_DARK}">Atajos de teclado</h3>
<table cellpadding="3">
<tr><td><b>Ctrl+O</b></td><td>Abrir</td><td width="24"></td><td><b>Ctrl+E</b></td><td>Exportar selección</td></tr>
<tr><td><b>Ctrl+C / Ctrl+X</b></td><td>Copiar / Cortar páginas</td><td></td><td><b>Ctrl+V</b></td><td>Pegar páginas</td></tr>
<tr><td><b>Ctrl+S</b></td><td>Guardar</td><td></td><td><b>Supr</b></td><td>Eliminar páginas</td></tr>
<tr><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Deshacer / Rehacer</td><td></td><td><b>Ctrl+R</b></td><td>Girar a la derecha</td></tr>
<tr><td><b>Ctrl+F</b></td><td>Buscar</td><td></td><td><b>Ctrl+I</b></td><td>Insertar páginas</td></tr>
<tr><td><b>Ctrl+A</b></td><td>Seleccionar todas</td><td></td><td><b>Ctrl+W</b></td><td>Cerrar pestaña</td></tr>
<tr><td><b>Ctrl+P</b></td><td>Imprimir</td><td></td><td><b>Ctrl+Mayús+E</b></td><td>Modo Editar</td></tr>
</table>
<p style="color:{MUTED}">{APP_NAME} {APP_VERSION} · complemento independiente de Corto Suite<br>
Un producto de the empire · concepto: Miguel Rincón · desarrollo: the empire Labs · theempire.tech<br>{COPYRIGHT}.</p>
"""

def build_style():
    return f"""
QMainWindow, QWidget {{ background: {SURFACE}; color: {INK}; }}
QLabel, QRadioButton, QCheckBox {{ background: transparent; color: {INK}; }}
QToolBar {{ background: {SURFACE}; border: none; border-bottom: 1px solid {LINE}; padding: 6px 10px; spacing: 2px; }}
QToolBar QToolButton {{ padding: 5px 9px; border-radius: 6px; min-width: 62px; background: transparent; color: {INK}; }}
QToolBar QToolButton:hover {{ background: {HOVER}; }}
QToolBar QToolButton:pressed {{ background: {PINK_SOFT}; }}
QToolBar QToolButton:disabled {{ color: {DISABLED}; }}
QToolBar[compact="true"] QToolButton {{ min-width: 0px; padding: 7px; }}
QToolBar QToolButton#exportBtn {{ background: {PRIMARY}; color: #FFFFFF; font-weight: 700; padding: 5px 14px; border-bottom: 3px solid {PINK}; }}
QToolBar QToolButton#exportBtn:hover {{ background: {PRIMARY_HOVER}; }}
QToolButton#historyBtn {{ background: transparent; border: 1px solid {BORDER}; border-radius: 8px; padding: 4px 22px 4px 8px; color: {INK}; font-weight: 600; }}
QToolButton#historyBtn:hover {{ border-color: {PINK}; background: {HOVER}; }}
QToolButton#historyBtn:disabled {{ color: {DISABLED}; border-color: {HOVER}; }}
QToolButton#historyBtn::menu-button {{ border: 0; width: 18px; }}
QToolBar QToolButton#exportBtn:disabled {{ background: {HOVER}; color: {DISABLED}; border-bottom-color: {HOVER}; }}
QToolBar::separator {{ background: {LINE}; width: 1px; margin: 10px 6px; }}
QLineEdit {{ border: 1px solid {BORDER}; border-radius: 6px; padding: 6px 10px; background: {WASHI}; color: {INK}; selection-background-color: {PINK}; }}
QLineEdit:focus {{ border: 1px solid {PINK}; }}
QLineEdit#searchBox {{ max-width: 380px; border-radius: 16px; padding: 7px 14px; background: {WASHI}; }}
QSpinBox {{ padding: 4px 6px; min-height: 22px; background: {WASHI}; color: {INK}; border: 1px solid {BORDER}; border-radius: 4px; }}
QPushButton {{ border: 1px solid {BORDER}; border-radius: 6px; padding: 7px 14px; background: {SURFACE}; color: {INK}; }}
QPushButton:hover {{ background: {HOVER}; border-color: {PINK}; }}
QPushButton:disabled {{ color: {DISABLED}; border-color: {LINE}; }}
QPushButton#link {{ border: none; color: {PINK_DARK}; padding: 4px 6px; background: transparent; font-weight: 700; }}
QPushButton#link:hover {{ text-decoration: underline; }}
QPushButton#primary {{ background: {PRIMARY}; color: #FFFFFF; border: none; border-bottom: 3px solid {PINK}; padding: 11px 26px; font-weight: 700; border-radius: 6px; }}
QPushButton#primary:hover {{ background: {PRIMARY_HOVER}; }}
QPushButton#primary:disabled {{ background: {HOVER}; color: {DISABLED}; }}
QPushButton#soft {{ background: {PINK_SOFT}; border: none; color: {PINK_DARK}; font-weight: 700; }}
QPushButton#soft[on="true"] {{ background: {PINK}; color: #FFFFFF; }}
QPushButton#panelBtn {{ text-align: left; padding: 9px 12px; }}
QRadioButton {{ spacing: 8px; padding: 3px 0; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border: 2px solid {BORDER}; border-radius: 9px; background: {WASHI}; }}
QRadioButton::indicator:checked {{ border: 5px solid {PINK}; width: 8px; height: 8px; }}
QListWidget {{ border: none; background: {PINK_PALE}; outline: none; color: {INK}; }}
QListWidget::item {{ border-radius: 6px; padding: 5px; color: {MUTED}; }}
QListWidget::item:hover {{ background: {HOVER}; }}
QListWidget::item:selected {{ background: {PINK_SOFT}; color: {PINK_DARK}; border: 2px solid {PINK}; }}
QListWidget#results {{ background: {WASHI}; border: 1px solid {LINE}; border-radius: 6px; }}
QListWidget#results::item {{ padding: 7px; border-bottom: 1px solid {LINE}; border-radius: 0; color: {INK}; }}
QListWidget#results::item:selected {{ border: none; background: {LAVENDER_SOFT}; color: {INK}; }}
QFrame#searchPanel {{ background: {SURFACE}; border-left: 1px solid {LINE}; }}
QLabel#panelTitle {{ font-weight: 700; font-size: 11pt; color: {PINK_DARK}; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#brand {{ font-family: "Zen Kaku Gothic New Black"; font-size: 40pt; color: {INK}; letter-spacing: 5px; }}
QLabel#brandLight {{ font-family: "Shippori Mincho B1"; font-size: 20pt; color: {PINK_DARK}; margin-top: -12px; }}
QLabel#lead {{ font-family: "Shippori Mincho B1"; font-size: 12.5pt; color: {LEAD}; }}
QLabel#dropTitle {{ font-size: 14pt; font-weight: 700; color: {INK}; }}
QLabel#footer {{ color: {MUTED}; font-size: 8.5pt; }}
QFrame#welcome {{ background: {WASHI}; }}
QFrame#dropCard {{ border: 1px solid {LINE}; border-radius: 10px; background: {SURFACE}; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ padding: 8px 16px; border: none; border-bottom: 3px solid transparent; background: {SURFACE}; color: {MUTED}; }}
QTabBar::tab:selected {{ border-bottom: 3px solid {PINK}; color: {INK}; font-weight: 700; }}
QTabBar::close-button {{ image: url(CLOSE_ICON); subcontrol-position: right; margin: 2px; }}
QTabBar::close-button:hover {{ background: {HOVER}; border-radius: 4px; }}
QStatusBar {{ background: {SURFACE}; border-top: 1px solid {LINE}; color: {MUTED}; }}
QStatusBar::item {{ border: none; }}
QSlider::groove:horizontal {{ height: 4px; background: {LINE}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {PINK}; width: 16px; margin: -6px 0; border-radius: 8px; }}
QMenu {{ background: {SURFACE}; color: {INK}; border: 1px solid {LINE}; padding: 5px; border-radius: 6px; }}
QMenu::item {{ padding: 7px 24px; border-radius: 4px; }}
QMenu::item:selected {{ background: {PINK_SOFT}; color: {INK}; }}
QMenu::item:disabled {{ color: {DISABLED}; }}
QMenu::separator {{ height: 1px; background: {LINE}; margin: 4px 8px; }}
QToolTip {{ background: {RIBBON}; color: {RIBBON_TEXT}; border: none; padding: 6px 9px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {SCROLL}; border-radius: 3px; min-height: 40px; }}
QScrollBar::handle:vertical:hover {{ background: {PINK}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {SCROLL}; border-radius: 3px; min-width: 40px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QDialog, QMessageBox {{ background: {SURFACE}; color: {INK}; }}
QFrame#ribbon {{ background: {RIBBON}; border: none; border-bottom: 3px solid {PINK}; border-radius: 3px; }}
QLabel#ribbonText {{ color: {RIBBON_TEXT}; font-weight: 700; letter-spacing: 2px; font-size: 9pt; }}
QLabel#ribbonBrand {{ color: {PETAL}; font-family: "Zen Kaku Gothic New Black"; letter-spacing: 3px; font-size: 9pt; }}
QFrame#sizeOption {{ border: 1.5px solid {LINE}; border-radius: 8px; background: {SURFACE}; }}
QFrame#sizeOption:hover {{ border-color: {BORDER}; background: {HOVER}; }}
QFrame#sizeOption[selected="true"] {{ border: 2px solid {PINK}; background: {PINK_SOFT}; }}
QLabel#sizeBig {{ font-size: 15pt; font-weight: 700; color: {PINK_DARK}; }}
QToolButton#catHelper {{ background: transparent; border: none; }}
QPushButton#sideExport {{ background: {PRIMARY}; border: none; border-bottom: 3px solid {PINK}; border-radius: 6px; padding: 10px 12px; color: #FFFFFF; font-weight: 700; text-align: center; }}
QPushButton#sideExport:hover {{ background: {PRIMARY_HOVER}; }}
QPushButton#sideExport:disabled {{ background: {SURFACE}; color: {DISABLED}; border: 1px dashed {LINE}; }}
QFrame#sidebar {{ background: {SURFACE}; border-right: 1px solid {LINE}; }}
QFrame#viewer {{ background: {SURFACE}; }}
QScrollArea#viewerScroll {{ border: none; background: {PINK_PALE}; }}
QLabel#pageLabel {{ background: {PINK_PALE}; }}
QLabel#viewerInfo {{ color: {INK}; padding: 0 6px; }}
QToolButton#navBtn {{ font-size: 15pt; color: {PINK_DARK}; border-radius: 14px; min-width: 28px; min-height: 28px; }}
QToolButton#navBtn:hover {{ background: {HOVER}; }}
QToolButton#navBtn:disabled {{ color: {DISABLED}; }}
QLabel#hoverPreview {{ background: {SURFACE}; border: 2px solid {PINK}; border-radius: 4px; }}
QSplitter::handle:horizontal {{ background: {LINE}; }}
QSplitter::handle:horizontal:hover {{ background: {PINK}; }}
QFrame#toast {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px; }}
QPushButton#signedBtn {{ background: {PRIMARY}; color: #FFFFFF; border: none; border-bottom: 3px solid {GOLD}; font-weight: 700; padding: 6px 14px; }}
QPushButton#signedBtn:hover {{ background: {PRIMARY_HOVER}; }}
QFrame#editBar {{ background: {WASHI}; border-top: 1px solid {LINE}; border-bottom: 2px solid {PINK}; }}
QToolButton#editTool {{ border-radius: 6px; padding: 5px; background: transparent; color: {INK}; }}
QToolButton#editTool:hover {{ background: {HOVER}; }}
QToolButton#editTool:checked {{ background: {PINK_SOFT}; border-bottom: 2px solid {PINK}; }}
QFrame#editSep {{ color: {LINE}; margin: 4px 3px; }}
QLabel#miniPreview {{ background: {PINK_PALE}; border: 1px solid {LINE}; border-radius: 6px; }}
QCheckBox {{ spacing: 8px; padding: 3px 0; }}
QCheckBox::indicator {{ width: 15px; height: 15px; border: 2px solid {BORDER}; border-radius: 3px; background: {WASHI}; }}
QCheckBox::indicator:checked {{ background: {PINK}; border-color: {PINK}; image: url(CHECK_ICON); }}
QComboBox, QDoubleSpinBox {{ padding: 4px 8px; min-height: 22px; background: {WASHI}; color: {INK}; border: 1px solid {BORDER}; border-radius: 4px; }}
QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {{ border-color: {PINK}; }}
QComboBox QAbstractItemView {{ background: {SURFACE}; color: {INK}; selection-background-color: {PINK_SOFT}; selection-color: {INK}; }}
QTextEdit {{ border: 1px solid {BORDER}; border-radius: 6px; padding: 6px; background: {WASHI}; color: {INK}; }}
QTextEdit:focus {{ border-color: {PINK}; }}
"""


# ᓚᘏᗢ  la ventana de Olivia · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
class MainWindow(Revista24, Escaneo23, Firmas22, Main21, QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(int(screen.width() * 0.85), int(screen.height() * 0.85))
        self.setMinimumSize(760, 520)
        self.thumb_size = 132 if screen.width() < 2200 else 170
        self.page_clipboard = None
        self.last_dir = os.path.join(os.path.expanduser("~"), "Documents")
        if not os.path.isdir(self.last_dir):
            self.last_dir = os.path.expanduser("~")

        def act(text, icon, slot, shortcut=None, tip=None, color=None):
            a = QAction(make_icon(icon, color or INK) if icon else QIcon(), text, self)
            if icon:
                a.setProperty("icon_name", icon)
                a.setProperty("icon_white", color in ("white", "#FFFFFF"))
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            t = tip or text
            if shortcut:
                t += f"  ({QKeySequence(shortcut).toString(QKeySequence.NativeText)})"
            a.setToolTip(t)
            self.addAction(a)
            return a

        c = lambda f: (lambda: self.cur and f(self.cur))  # noqa: E731
        self.a_open = act("Abrir", "open", self.open_dialog, "Ctrl+O", "Abrir uno o varios PDF")
        self.a_save = act("Guardar", "save", self.save, "Ctrl+S", "Guardar los cambios del documento")
        self.a_save_as = act("Guardar como…", None, self.save_as, "Ctrl+Shift+S",
                             "Guardar con otro nombre (el original queda igual)")
        self.a_undo = act("Deshacer", "undo", c(lambda t: t.undo()), "Ctrl+Z", "Deshacer el último cambio")
        self.a_redo = act("Rehacer", "redo", c(lambda t: t.redo()), "Ctrl+Y", "Volver a aplicar lo deshecho")
        self.a_export = act("Exportar selección", "export", c(lambda t: t.export_selection()), None,
                            "Guardar las páginas seleccionadas como un PDF aparte, con el nombre que quieras",
                            color="white")
        self.a_rotate = act("Girar", "rotate", c(lambda t: t.rotate(90)), "Ctrl+R",
                            "Girar las páginas seleccionadas 90° a la derecha")
        self.a_delete = act("Eliminar", "delete", c(lambda t: t.delete_key()), "Del",
                            "Quitar las páginas seleccionadas")
        self.a_insert = act("Insertar", "insert", c(lambda t: t.insert_from_dialog()), "Ctrl+I",
                            "Poner páginas de otro PDF (después de la selección o al final)")
        self.a_dup = act("Duplicar", "duplicate", c(lambda t: t.duplicate()), "Ctrl+D",
                         "Crear una copia del documento en otra pestaña")
        self.a_split = act("Dividir", "split", c(lambda t: t.split_doc()), None,
                           "Partir el documento en varios PDF")
        self.a_help = act("Ayuda", "help", self.show_help, "F1", "Cómo se usa")
        self.a_theme = act("Modo oscuro" if THEME == "claro" else "Modo claro",
                           "moon" if THEME == "claro" else "sun", self.toggle_theme, "Ctrl+Shift+L",
                           "Cambiar entre modo claro y modo oscuro")
        self.a_convert = act("Convertir", "convert", self.convert_dialog, "Ctrl+Shift+P",
                             "Convertir un Word o un Excel a PDF, sin cambiar su contenido")
        self.a_copy = act("Copiar", "copy", c(lambda t: t.copy_pages()), "Ctrl+C",
                          "Copiar las páginas seleccionadas (luego Ctrl+V aquí o en otro documento)")
        self.a_cut = act("Cortar", "cut", c(lambda t: t.copy_pages(cut=True)), "Ctrl+X",
                         "Cortar las páginas seleccionadas para pegarlas en otro lugar")
        self.a_paste = act("Pegar", "paste", self.paste, "Ctrl+V",
                           "Pegar las páginas copiadas después de la selección (o al final)")
        self.a_send = QAction(make_icon("send"), "Enviar a", self)
        self.a_send.setProperty("icon_name", "send")
        self.a_send.setToolTip("Copiar o mover las páginas seleccionadas a otro documento abierto")
        self.send_menu = QMenu(self)
        self.send_menu.aboutToShow.connect(lambda: self.cur and self.cur.send_menu(self.send_menu))
        self.a_send.setMenu(self.send_menu)
        self.a_send.triggered.connect(self._show_send_menu)
        self.a_print = act("Imprimir", "print", lambda: self.print_current(), "Ctrl+P",
                           "Imprimir el documento o las páginas seleccionadas")
        self.a_reduce = act("Reducir tamaño y guardar…", None, lambda: self.reduce_current(), "Ctrl+Alt+S",
                            "Guardar una versión más liviana del documento, viendo antes cuánto pesa cada opción")
        self.a_print_sel = QAction(make_icon("print"), "Imprimir solo las páginas seleccionadas…", self)
        self.a_print_sel.setProperty("icon_name", "print")
        self.a_print_sel.triggered.connect(lambda: self.print_current(only_selection=True))
        self.a_print_preview = QAction(make_icon("fit"), "Vista previa de impresión…", self)
        self.a_print_preview.setProperty("icon_name", "fit")
        self.a_print_preview.triggered.connect(lambda: self.print_current(preview=True))
        self.a_print_app = QAction("Imprimir con la app de PDF de Windows…", self)
        self.a_print_app.triggered.connect(self.print_with_system)
        self.a_convert_folder = QAction(make_icon("convert"), "Convertir una carpeta completa…", self)
        self.a_convert_folder.setProperty("icon_name", "convert")
        self.a_convert_folder.triggered.connect(self.convert_folder_dialog)
        act("", None, self.focus_search, "Ctrl+F")
        act("", None, self.close_current_tab, "Ctrl+W")
        act("", None, c(lambda t: t.escape()), "Esc")
        self.a_rotate_left = act("Girar a la izquierda", None, c(lambda t: t.rotate(-90)), "Ctrl+Shift+R")

        self._build_tools21(None, c)
        tb = QToolBar("Herramientas")
        tb.setMovable(False)
        tb.setIconSize(QSize(30, 30))
        tb.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        tb.setContextMenuPolicy(Qt.PreventContextMenu)
        self.addToolBar(tb)
        brand = QLabel()
        brand.setPixmap(logo_pixmap(46))
        brand.setContentsMargins(4, 0, 10, 0)
        brand.setToolTip(APP_NAME)
        tb.addWidget(brand)
        open_btn = QToolButton()
        open_btn.setDefaultAction(self.a_open)
        open_btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        open_menu = QMenu(open_btn)
        open_menu.addAction(self.a_open)
        open_menu.addSeparator()
        open_menu.addAction(self.a_merge)
        open_menu.addAction(self.a_compare)
        open_btn.setMenu(open_menu)
        open_btn.setPopupMode(QToolButton.MenuButtonPopup)
        tb.addWidget(open_btn)
        scan_btn = QToolButton()
        scan_btn.setDefaultAction(self.a_scan)
        scan_btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        scan_menu = QMenu(scan_btn)
        scan_menu.addAction(self.a_scan)
        scan_menu.addSeparator()
        scan_menu.addAction(self.a_scan_new)
        scan_menu.addAction(self.a_scan_add)
        scan_btn.setMenu(scan_menu)
        scan_btn.setPopupMode(QToolButton.MenuButtonPopup)
        tb.addWidget(scan_btn)
        conv_btn = QToolButton()
        conv_btn.setDefaultAction(self.a_convert)
        conv_btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        conv_menu = QMenu(conv_btn)
        conv_menu.addAction(self.a_convert)
        conv_menu.addAction(self.a_convert_folder)
        conv_menu.addSeparator()
        conv_menu.addAction(self.a_compress)
        conv_menu.addAction(self.a_images)
        conv_menu.addAction(self.a_ocr)
        conv_menu.addSeparator()
        conv_menu.addAction(self.a_revista)
        conv_btn.setMenu(conv_menu)
        conv_btn.setPopupMode(QToolButton.MenuButtonPopup)
        tb.addWidget(conv_btn)
        save_btn = QToolButton()
        save_btn.setDefaultAction(self.a_save)
        save_btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        save_menu = QMenu(save_btn)
        save_menu.addAction(self.a_save)
        save_menu.addAction(self.a_save_as)
        save_menu.addSeparator()
        save_menu.addAction(self.a_reduce)
        save_menu.addAction(self.a_pdfa)
        save_menu.addAction(self.a_revista)
        save_menu.addAction(self.a_save_signed)
        save_btn.setMenu(save_menu)
        save_btn.setPopupMode(QToolButton.MenuButtonPopup)
        tb.addWidget(save_btn)
        print_btn = QToolButton()
        print_btn.setDefaultAction(self.a_print)
        print_btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        print_menu = QMenu(print_btn)
        for a_ in (self.a_print, self.a_print_sel, self.a_print_preview):
            print_menu.addAction(a_)
        print_menu.addSeparator()
        print_menu.addAction(self.a_print_app)
        print_btn.setMenu(print_menu)
        print_btn.setPopupMode(QToolButton.MenuButtonPopup)
        tb.addWidget(print_btn)
        tb.addSeparator()
        tb.addAction(self.a_undo)
        tb.addAction(self.a_redo)
        tb.addSeparator()
        tb.addAction(self.a_export)
        self.export_btn = tb.widgetForAction(self.a_export)
        QShortcut(QKeySequence("Ctrl+E"), self, lambda: self.a_export.isEnabled() and self.a_export.trigger())
        self.export_btn.setObjectName("exportBtn")
        self.export_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.export_btn.setMinimumWidth(176)
        self.export_btn.setIconSize(QSize(24, 24))
        self.toolbar = tb
        self._compact = None
        tb.addSeparator()
        tb.addAction(self.a_copy)
        tb.addAction(self.a_cut)
        tb.addAction(self.a_paste)
        tb.addAction(self.a_send)
        self.send_btn = tb.widgetForAction(self.a_send)
        self.send_btn.setPopupMode(QToolButton.InstantPopup)
        tb.addSeparator()
        tb.addAction(self.a_rotate)
        tb.addAction(self.a_delete)
        tb.addAction(self.a_insert)
        tb.addSeparator()
        tb.addAction(self.a_dup)
        tb.addAction(self.a_split)
        self._add_tool_buttons21(tb)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        spacer.setStyleSheet("background: transparent;")
        tb.addWidget(spacer)
        self.search_box = QLineEdit()
        self.search_box.setObjectName("searchBox")
        self.search_box.setPlaceholderText("Buscar una palabra para ubicar páginas…")
        self.search_box.setToolTip("Escribe y pulsa Enter (Ctrl+F)")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.returnPressed.connect(self.run_search)
        tb.addWidget(self.search_box)
        tb.addSeparator()
        tb.addAction(self.a_theme)
        tb.addAction(self.a_help)

        self.stack = QStackedWidget()
        self.welcome = Welcome()
        self.welcome.filesDropped.connect(self.open_paths)
        self.welcome.openClicked.connect(self.open_dialog)
        self.welcome.helpClicked.connect(self.show_help)
        self.welcome.scanClicked.connect(lambda: self.scan_dialog("nuevo"))
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(lambda _: (self.update_ui(), fade_in(self.tabs.currentWidget(), 260)))
        self.stack.addWidget(self.welcome)
        self.stack.addWidget(self.tabs)
        self.setCentralWidget(self.stack)

        sb = self.statusBar()
        sb.setSizeGripEnabled(True)
        self.status_msg = QLabel()
        self.status_msg.setContentsMargins(8, 0, 0, 0)
        self.status_msg.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status_msg.setMinimumWidth(40)
        sb.addWidget(self.status_msg, 1)
        self.zoom_label = QLabel("Miniaturas")
        self.zoom = QSlider(Qt.Horizontal)
        self.zoom.setRange(80, 280)
        self.zoom.setValue(self.thumb_size)
        self.zoom.setFixedWidth(130)
        self.zoom.setToolTip("Tamaño de las miniaturas (Ctrl + rueda del mouse)")
        self.zoom.valueChanged.connect(self.set_thumb_size)
        footer = QLabel(FOOTER)
        self.footer = footer
        footer.setObjectName("footer")
        footer.setContentsMargins(16, 0, 8, 0)
        sb.addPermanentWidget(self.zoom_label)
        sb.addPermanentWidget(self.zoom)
        sb.addPermanentWidget(footer)
        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self.update_ui)
        self.update_ui()
        self.page_clipboard = None

    @property
    def cur(self):
        return self.tabs.currentWidget() if self.stack.currentWidget() is self.tabs else None

    def flash(self, msg, error=False):
        self.status_msg.setText(f"<span style='color:{'#B4235A' if error else PINK_DARK}'>{msg}</span>")
        self._flash_timer.start(7000)

    def set_thumb_size(self, v):
        self.thumb_size = v
        for i in range(self.tabs.count()):
            self.tabs.widget(i).set_thumb_size(v)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        compact = self.width() < 1800
        if compact != self._compact:
            self._compact = compact
            self.toolbar.setToolButtonStyle(Qt.ToolButtonIconOnly if compact else Qt.ToolButtonTextUnderIcon)
            for b in self.toolbar.findChildren(QToolButton):
                if b is self.export_btn:
                    continue
                b.setToolButtonStyle(Qt.ToolButtonIconOnly if compact else Qt.ToolButtonTextUnderIcon)
            # en pantallas angostas el mismo botón ya está grande abajo a la izquierda
            self.a_export.setVisible(not compact)
            self.toolbar.setProperty("compact", compact)
            self.toolbar.style().unpolish(self.toolbar)
            self.toolbar.style().polish(self.toolbar)
            for b in self.toolbar.findChildren(QToolButton):
                b.style().unpolish(b)
                b.style().polish(b)
                b.setIconSize(QSize(24, 24) if b is self.export_btn else QSize(30, 30))
                if b is not self.export_btn:
                    b.setMinimumWidth(46 if compact else 0)
                    b.setMinimumHeight(46 if compact else 0)
        self.search_box.setMinimumWidth(160 if self.width() < 1000 else 220)
        self.footer.setText(FOOTER if self.width() >= 1250 else "© 2026 the empire")

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier and self.cur:
            self.zoom.setValue(self.zoom.value() + (12 if e.angleDelta().y() > 0 else -12))
            e.accept()
        else:
            super().wheelEvent(e)

    # ------------------------------------------------------------ imprimir
    def print_current(self, only_selection=False, preview=False):
        t = self.cur
        if t is None:
            return
        from PySide6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog, QAbstractPrintDialog
        printer = QPrinter(QPrinter.HighResolution)
        printer.setDocName(t.base_name())
        n = t.doc.page_count
        sel = t.selected_rows()
        printer.setFromTo(1, n)
        if preview:
            rows = sel if (only_selection and sel) else list(range(n))
            dlg = QPrintPreviewDialog(printer, self)
            dlg.setWindowTitle(f"Vista previa de impresión — {t.name}")
            scr = QApplication.primaryScreen().availableGeometry()
            dlg.resize(int(scr.width() * 0.7), int(scr.height() * 0.85))
            dlg.paintRequested.connect(lambda p: self._paint_pages(t, p, rows, preview=True))
            dlg.exec()
            return
        dlg = QPrintDialog(printer, self)
        dlg.setWindowTitle(f"Imprimir «{t.name}»")
        opts = (QAbstractPrintDialog.PrintPageRange | QAbstractPrintDialog.PrintCollateCopies
                | QAbstractPrintDialog.PrintCurrentPage | QAbstractPrintDialog.PrintToFile)
        if sel:
            opts |= QAbstractPrintDialog.PrintSelection
        dlg.setOptions(opts)
        dlg.setMinMax(1, n)
        if only_selection and sel:
            printer.setPrintRange(QPrinter.Selection)
        if dlg.exec() != QDialog.Accepted:
            return
        rng = printer.printRange()
        if rng == QPrinter.Selection and sel:
            rows = sel
        elif rng == QPrinter.PageRange:
            a_, b_ = max(1, printer.fromPage()), min(n, printer.toPage() or n)
            rows = list(range(a_ - 1, b_))
        elif rng == QPrinter.CurrentPage:
            rows = [max(0, t.viewer.row)]
        else:
            rows = list(range(n))
        if not rows:
            return
        self._paint_pages(t, printer, rows)

    def _paint_pages(self, t, printer, rows, preview=False):
        from PySide6.QtPrintSupport import QPrinter
        painter = QPainter()
        if not painter.begin(printer):
            if not preview:
                self.flash("No se pudo empezar la impresión. Revisa que la impresora esté disponible.", error=True)
            return False
        copies = 1
        if not preview and not printer.supportsMultipleCopies():
            copies = max(1, printer.copyCount())
        busy = None if preview else BusyOverlay(self, f"Enviando {len(rows)} página{'s' if len(rows) != 1 else ''} a la impresora…")
        max_dpi = 150 if preview else 300
        first = True
        ok = True
        try:
            for c in range(copies):
                for k, r in enumerate(rows):
                    if not first:
                        printer.newPage()
                    first = False
                    if busy is not None:
                        busy.set_text(f"Imprimiendo página {k + 1} de {len(rows)}…")
                        QApplication.processEvents()
                    area = printer.pageRect(QPrinter.DevicePixel)
                    aw, ah = area.width(), area.height()
                    page = t.doc[r]
                    pr = page.rect * page.rotation_matrix
                    pw, ph = abs(pr.width), abs(pr.height)
                    rotate = (pw > ph) != (aw > ah) and abs(pw - ph) > 1
                    if rotate:
                        pw, ph = ph, pw
                    scale = min(aw / pw, ah / ph)
                    tw, th = pw * scale, ph * scale
                    # resolución: la de la impresora, con tope para no gastar memoria
                    px_per_pt = min(scale, max_dpi / 72.0)
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(px_per_pt, px_per_pt), alpha=False)
                    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy()
                    if rotate:
                        from PySide6.QtGui import QTransform
                        img = img.transformed(QTransform().rotate(90))
                    target = QRectF((aw - tw) / 2, (ah - th) / 2, tw, th)
                    painter.setRenderHint(QPainter.SmoothPixmapTransform)
                    painter.drawImage(target, img)
        except Exception as ex:
            ok = False
            if not preview:
                QMessageBox.critical(self, "No se pudo imprimir", f"Ocurrió un problema al imprimir:\n{ex}")
        finally:
            painter.end()
            if busy is not None:
                busy.close_soft()
        if ok and not preview:
            self.flash(f"✦ Enviado a la impresora: {len(rows)} página{'s' if len(rows) != 1 else ''}"
                       + (f" × {copies} copias" if copies > 1 else "") + ".")
        return ok

    def print_with_system(self):
        """Plan B: entrega el PDF a la aplicación de PDF predeterminada de Windows para que imprima."""
        t = self.cur
        if t is None:
            return
        try:
            os.makedirs(TEMP_DIR, exist_ok=True)
            path = os.path.join(TEMP_DIR, safe_filename(t.base_name())[:120] + " (imprimir).pdf")
            save_doc(t.doc, path)
            if sys.platform.startswith("win"):
                os.startfile(path, "print")  # noqa
            else:
                open_in_system(path)
            self.flash("Se envió a la aplicación de PDF de Windows para imprimir.")
        except Exception as ex:
            QMessageBox.warning(self, "No se pudo imprimir",
                                "Windows no tiene una aplicación de PDF que acepte imprimir directamente.\n"
                                f"Usa el botón Imprimir de Olivia.\n\nDetalle: {ex}")

    def toggle_theme(self):
        name = "oscuro" if THEME == "claro" else "claro"
        apply_theme(QApplication.instance(), name)
        save_theme(name)
        self.refresh_icons()
        self.a_theme.setText("Modo oscuro" if THEME == "claro" else "Modo claro")
        self.a_theme.setIcon(make_icon("moon" if THEME == "claro" else "sun"))
        fade_in(self.centralWidget(), 260)
        self.flash("Modo oscuro activado." if THEME == "oscuro" else "Modo claro activado.")

    def refresh_icons(self):
        for a in self.findChildren(QAction):
            name = a.property("icon_name")
            if name:
                a.setIcon(make_icon(name, "#FFFFFF" if a.property("icon_white") else INK))
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            t.export_zone.setIcon(make_icon("export", "#FFFFFF"))
            t.viewer.fit_btn.setIcon(make_icon("fit"))
            t.b_sel_hits.setIcon(make_icon("select", PINK_DARK))
            t.b_exp_hits.setIcon(make_icon("export", PINK_DARK))
            t.b_del_hits.setIcon(make_icon("delete", VERMILION))
            t.viewer.edit_bar.refresh_icons()
            for r in range(t.list.count()):
                t.refresh_icon(r)
        for w in self.findChildren(QWidget):
            w.update()

    def paste(self):
        if not self.page_clipboard:
            self.flash("No hay páginas copiadas. Selecciona páginas y pulsa Ctrl+C.", error=True)
            return
        if self.cur is None:
            data, n, origin = self.page_clipboard
            self.add_tab(pymupdf.open(stream=data, filetype="pdf"), None, "Páginas pegadas.pdf")
            return
        self.cur.paste_pages()

    def _show_send_menu(self):
        if self.cur:
            self.cur.send_menu(self.send_menu)
            self.send_menu.exec(self.send_btn.mapToGlobal(self.send_btn.rect().bottomLeft()))

    def update_ui(self):
        t = self.cur
        has = t is not None
        sel = len(t.selected_rows()) if has else 0
        self.a_save.setEnabled(has)
        self.a_save_as.setEnabled(has)
        self.a_undo.setEnabled(has and bool(t.undo_stack))
        self.a_redo.setEnabled(has and bool(t.redo_stack))
        if has:
            t.viewer.actualizar_historia()
        for a in (self.a_rotate, self.a_delete, self.a_rotate_left, self.a_export, self.a_copy, self.a_cut, self.a_send):
            a.setEnabled(sel > 0)
        self.a_paste.setEnabled(bool(self.page_clipboard))
        for a_ in (self.a_print, self.a_print_preview, self.a_print_app, self.a_reduce):
            a_.setEnabled(has)
        self.a_print_sel.setEnabled(sel > 0)
        self.a_export.setText(f"Exportar {sel} pág." if sel else "Exportar")
        for a in (self.a_dup, self.a_insert):
            a.setEnabled(has)
        self.a_split.setEnabled(has and t.doc.page_count > 1)
        self.update_ui21(t, sel)
        self.search_box.setEnabled(has)
        self.zoom.setEnabled(has)
        self.zoom.setVisible(has)
        self.zoom_label.setVisible(has)
        if has:
            self.a_undo.setToolTip(("Deshacer: " + t.undo_stack[-1][0]) if t.undo_stack else "Deshacer")
            idx = self.tabs.indexOf(t)
            self.tabs.setTabText(idx, t.tab_title())
            self.tabs.setTabToolTip(idx, t.path or "Aún no se ha guardado")
            self.setWindowTitle(f"{t.tab_title()} — {APP_NAME}")
            if not self._flash_timer.isActive():
                if sel:
                    self.status_msg.setText("Exportar para sacarlas aparte · Ctrl+C / Ctrl+V para copiarlas · "
                                            "Enviar a, para pasarlas a otro documento.")
                else:
                    self.status_msg.setText("Clic para seleccionar (Ctrl o Mayús para varias) · "
                                            "doble clic para ver en grande.")
        else:
            self.setWindowTitle(APP_NAME)
            if not self._flash_timer.isActive():
                self.status_msg.setText("Usa «Abrir» para empezar con un PDF, un Word o un Excel.")
        target = self.tabs if self.tabs.count() else self.welcome
        if self.stack.currentWidget() is not target:
            self.stack.setCurrentWidget(target)
            fade_in(target, 380)

    def notify_saved(self, path, n, extra=None, folder=False):
        t = self.cur
        if t is not None and t.export_zone.isVisible():
            z = t.export_zone
            origin = z.mapTo(self, z.rect().center())
        else:
            origin = self.rect().center()
        is_folder = folder
        folder = os.path.dirname(path)
        if len(folder) > 52:
            folder = "…" + folder[-50:]
        detail = extra if extra else f"{n} página{'s' if n != 1 else ''}"
        html = (f"<b style='color:{PINK_DARK}'>¡Listo! ✦</b> &nbsp;<b>{os.path.basename(path)}</b><br>"
                f"<span style='color:{MUTED}'>{detail} · {folder}</span>")
        if getattr(self, "_toast", None) is not None:
            try:
                self._toast.dismiss()
            except RuntimeError:
                pass
        acts = ([("Abrir la carpeta", lambda: open_in_system(path))] if is_folder else
                [("Mostrar en la carpeta", lambda: show_folder_with_file(path)), ("Abrir", lambda: open_in_system(path))])
        self._toast = Toast(self, html, acts)
        SparkleBurst(self, origin)

    # ------------------------------------------------------------ convertir Word / Excel
    def convert_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Elegir Word o Excel para convertir a PDF", self.last_dir,
            "Word y Excel (*.docx *.doc *.docm *.rtf *.odt *.xlsx *.xls *.xlsm *.ods *.csv)")
        if paths:
            self.convert_files(paths)

    def run_conversion(self, jobs, on_done, copies=(), nivel=None):
        if getattr(self, "_worker", None) is not None:
            self.flash("Espera a que termine la conversión en curso.", error=True)
            return
        total = len(jobs)
        first = f"Convirtiendo «{os.path.basename(jobs[0][0])}» a PDF…" if total == 1 else \
            f"Convirtiendo {total} archivos a PDF…"
        self._busy = BusyOverlay(self, first)

        def prog(n, name):
            if n < 0:
                self._busy.set_text(f"Optimizando el tamaño {name}…")
            elif total > 1:
                self._busy.set_text(f"Convirtiendo {min(n, total)} de {total}: «{name}»")
        self._worker = ConvertWorker(jobs, self, copies, nivel)
        self._worker.progress.connect(prog)

        def finished(results):
            self._worker.wait()
            self._worker = None
            self._busy.close_soft()
            on_done(results)
        self._worker.finished_all.connect(finished)
        self._worker.start()

    def choose_size(self, data, on_chosen, source_size=None, heading="", source_label="Original"):
        """Calcula las tres versiones, muestra cuánto pesa cada una y devuelve la elegida."""
        if getattr(self, "_cworker", None) is not None:
            return
        self._busy2 = BusyOverlay(self, "Calculando cuánto pesará cada versión…")
        self._cworker = CompressWorker(data, self)
        self._cworker.progress.connect(self._busy2.set_text)

        def finished(res):
            self._cworker.wait()
            self._cworker = None
            self._busy2.close_soft()
            dlg = SizeDialog(self, res, len(data), source_size, heading, source_label)
            if dlg.exec() == QDialog.Accepted:
                on_chosen(res[dlg.choice], dlg.choice)
            else:
                self.flash("No se guardó ninguna versión.", error=True)
        self._cworker.done.connect(finished)
        self._cworker.start()

    def reduce_current(self):
        t = self.cur
        if t is None:
            return
        data = t.doc.tobytes()

        def chosen(blob, nivel):
            sug = os.path.join(os.path.dirname(t.path) if t.path else self.last_dir,
                               safe_filename(f"{t.base_name()} ({NOMBRES[nivel].lower()})")[:150] + ".pdf")
            path, _ = QFileDialog.getSaveFileName(self, "Guardar la versión más liviana como", sug,
                                                  "Documento PDF (*.pdf)")
            if not path:
                return
            if not path.lower().endswith(".pdf"):
                path += ".pdf"
            try:
                with open(path + ".tmp", "wb") as f:
                    f.write(blob)
                os.replace(path + ".tmp", path)
            except Exception as ex:
                QMessageBox.critical(self, "No se pudo guardar", str(ex))
                return
            self.last_dir = os.path.dirname(path)
            self.notify_saved(path, None, extra=f"{NOMBRES[nivel]} · {human_size(len(blob))} (antes {human_size(len(data))})")
        self.choose_size(data, chosen, heading=f"Reducir el tamaño de «{t.name}»", source_size=None)

    def _report_errors(self, bad):
        if not bad:
            return
        names = "\n".join(f"• {os.path.basename(s)}" for s, _ in bad[:12]) + ("\n…" if len(bad) > 12 else "")
        box = QMessageBox(self)
        box.setWindowTitle("Algunos archivos no se convirtieron")
        box.setText(f"No se pudieron convertir {len(bad)} archivo{'s' if len(bad) != 1 else ''}:\n{names}")
        box.setInformativeText("Para la mejor conversión, el equipo necesita Microsoft Word / Excel "
                               "(o LibreOffice). Si un archivo tiene contraseña, quítasela primero en Office.")
        box.setDetailedText("\n\n".join(f"{os.path.basename(s)}: {e}" for s, e in bad))
        box.exec()

    def convert_files(self, paths):
        paths = [p for p in paths if is_convertible(p) and os.path.isfile(p)]
        if not paths:
            return
        if len(paths) == 1:
            src = paths[0]
            suggested = os.path.join(os.path.dirname(src), os.path.splitext(os.path.basename(src))[0] + ".pdf")
            out, _ = QFileDialog.getSaveFileName(self, "Guardar el PDF convertido como", suggested,
                                                 "Documento PDF (*.pdf)")
            if not out:
                return
            if not out.lower().endswith(".pdf"):
                out += ".pdf"
            os.makedirs(TEMP_DIR, exist_ok=True)
            raw = os.path.join(TEMP_DIR, f"convertido_{os.getpid()}_{id(out)}.pdf")

            def done1(results):
                src_, raw_, how, err = results[0]
                if err:
                    self._report_errors([(src_, err)])
                    return
                with open(raw_, "rb") as f:
                    data = f.read()
                try:
                    os.remove(raw_)
                except OSError:
                    pass

                def chosen(blob, nivel):
                    try:
                        with open(out + ".tmp", "wb") as f:
                            f.write(blob)
                        os.replace(out + ".tmp", out)
                    except Exception as ex:
                        QMessageBox.critical(self, "No se pudo guardar", str(ex))
                        return
                    self.last_dir = os.path.dirname(out)
                    self.open_paths([out])
                    self.notify_saved(out, None, extra=f"{NOMBRES[nivel]} · {human_size(len(blob))} · con {how}")
                kind = "Word" if os.path.splitext(src)[1].lower() in WORD_EXT else "Excel"
                self.choose_size(data, chosen, source_size=os.path.getsize(src), source_label=f"{kind} original",
                                 heading=f"«{os.path.basename(src)}» ya está convertido")
            self.run_conversion([(src, raw)], done1)
            return
        else:
            folder = QFileDialog.getExistingDirectory(self, f"¿Dónde guardo los {len(paths)} PDF?",
                                                      os.path.dirname(paths[0]))
            if not folder:
                return
            jobs = [(p, os.path.join(folder, os.path.splitext(os.path.basename(p))[0] + ".pdf")) for p in paths]
        pd = PresetDialog(self, len(jobs))
        if pd.exec() != QDialog.Accepted:
            return
        self.run_conversion(jobs, self._convert_done, nivel=pd.nivel())

    def _convert_done(self, results):
        ok = [(src, out, how) for src, out, how, err in results if not err]
        bad = [(src, err) for src, out, how, err in results if err]
        for src, out, how in ok[:8]:
            self.last_dir = os.path.dirname(out)
            self.open_paths([out])
        if ok:
            src, out, how = ok[-1]
            total = sum(os.path.getsize(o) for _, o, _ in ok if os.path.exists(o))
            self.notify_saved(out, None, extra=(f"Convertido con {how}" if len(ok) == 1
                                                else f"{len(ok)} archivos convertidos · {human_size(total)} en total"))
        self._report_errors(bad)

    def convert_folders(self, folders):
        start = os.path.dirname(os.path.abspath(folders[0]))
        dest = QFileDialog.getExistingDirectory(
            self, "¿Dónde creo la copia en PDF? (se crea una carpeta «… (PDF)» con la misma estructura)", start)
        if not dest:
            return
        jobs, copies, roots = [], [], []
        for f in folders:
            root = os.path.join(dest, os.path.basename(os.path.normpath(f)) + " (PDF)")
            j, c = scan_folder(f, root)
            jobs += j
            copies += c
            roots.append(root)
        if not jobs:
            QMessageBox.information(self, "Nada para convertir",
                                    "En esa carpeta no encontré archivos de Word ni de Excel.")
            return
        ans = QMessageBox.question(
            self, "Convertir carpeta",
            f"Encontré {len(jobs)} archivo{'s' if len(jobs) != 1 else ''} de Word / Excel"
            + (f" y {len(copies)} PDF" if copies else "") + ".\n\n"
            f"Se creará «{os.path.basename(roots[0])}» con la misma estructura de subcarpetas y los mismos nombres. "
            "Los originales no se tocan.\n\n¿Empezamos?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if ans != QMessageBox.Yes:
            return
        pd = PresetDialog(self, len(jobs))
        if pd.exec() != QDialog.Accepted:
            return

        def done(results):
            ok = [r for r in results if not r[3]]
            bad = [(r[0], r[3]) for r in results if r[3]]
            if ok:
                self.notify_saved(roots[0], None,
                                  extra=f"{len(ok)} archivo{'s' if len(ok) != 1 else ''} convertido{'s' if len(ok) != 1 else ''} · "
                                        f"{human_size(sum(os.path.getsize(r[1]) for r in ok if os.path.exists(r[1])))} en total",
                                  folder=True)
            self._report_errors(bad)
        self.run_conversion(jobs, done, copies, nivel=pd.nivel())

    def add_to_current(self, paths, at=None):
        """Agrega al documento abierto las páginas de esos archivos (convierte Word/Excel antes)."""
        t = self.cur
        if t is None:
            self.open_paths(paths)
            return
        if at is None:
            at = t.insert_point()
        items = [p for p in paths if p.lower().endswith(".pdf") or is_convertible(p)]
        if not items:
            return
        to_convert = [p for p in items if is_convertible(p)]
        if not to_convert:
            t.insert_pdf_at(items, at)
            return
        tmp = tempfile.mkdtemp(prefix="olivia_ins_", dir=TEMP_DIR)
        mapping = {p: os.path.join(tmp, f"{k}_" + os.path.splitext(os.path.basename(p))[0] + ".pdf")
                   for k, p in enumerate(to_convert)}

        def done(results):
            failed = {r[0]: r[3] for r in results if r[3]}
            final = [mapping.get(p, p) for p in items if p not in failed]
            if final and t in [self.tabs.widget(i) for i in range(self.tabs.count())]:
                t.insert_pdf_at(final, at)
            self._report_errors(list(failed.items()))
        self.run_conversion(list(mapping.items()), done, nivel="equilibrado")

    # ------------------------------------------------------------ soltar archivos (zona elegante)
    # ------------------------------------------------------------ abrir
    def open_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Abrir PDF, Word o Excel", self.last_dir,
            "PDF, Word y Excel (*.pdf *.docx *.doc *.docm *.rtf *.odt *.xlsx *.xls *.xlsm *.ods *.csv);;"
            "Documentos PDF (*.pdf);;Word (*.docx *.doc *.docm *.rtf *.odt);;Excel (*.xlsx *.xls *.xlsm *.ods *.csv)")
        if not paths:
            return
        self.last_dir = os.path.dirname(paths[0])
        t = self.cur
        if t is not None:
            names = os.path.basename(paths[0]) if len(paths) == 1 else f"{len(paths)} archivos"
            box = QMessageBox(self)
            box.setWindowTitle("¿Dónde lo pongo?")
            box.setIconPixmap(logo_pixmap(64))
            box.setText(f"Ya tienes abierto «{t.name}».<br>¿Qué hago con <b>{names}</b>?")
            box.setInformativeText("«Agregar» pone sus páginas en el documento abierto, después de la página "
                                   "seleccionada (o al final). Los Word y Excel se convierten a PDF primero.")
            b_add = box.addButton(f"Agregar a «{t.name}»", QMessageBox.AcceptRole)
            b_new = box.addButton("Abrir en otra pestaña", QMessageBox.ActionRole)
            box.addButton("Cancelar", QMessageBox.RejectRole)
            box.setDefaultButton(b_add)
            box.exec()
            if box.clickedButton() is b_add:
                self.add_to_current(paths)
                return
            if box.clickedButton() is not b_new:
                return
        self.open_paths(paths)

    def convert_folder_dialog(self):
        folder = QFileDialog.getExistingDirectory(self, "Elegir la carpeta con los Word / Excel a convertir",
                                                  self.last_dir)
        if folder:
            self.convert_folders([folder])

    def open_paths(self, paths):
        folders = [p for p in paths if os.path.isdir(p)]
        if folders:
            QTimer.singleShot(0, lambda: self.convert_folders(folders))
        others = [p for p in paths if is_convertible(p)]
        if others:
            QTimer.singleShot(0, lambda: self.convert_files(others))
        for p in paths:
            if os.path.isdir(p) or not p.lower().endswith(".pdf"):
                continue
            for i in range(self.tabs.count()):
                tw = self.tabs.widget(i)
                if tw.path and os.path.normcase(os.path.abspath(tw.path)) == os.path.normcase(os.path.abspath(p)):
                    self.stack.setCurrentWidget(self.tabs)
                    self.tabs.setCurrentIndex(i)
                    break
            else:
                try:
                    doc = open_pdf_file(p, self)
                    if doc is None:
                        continue
                except Exception:
                    QMessageBox.warning(self, "No se pudo abrir",
                                        f"«{os.path.basename(p)}» no parece ser un PDF válido o está dañado.")
                    continue
                self.last_dir = os.path.dirname(p)
                t = self.add_tab(doc, p, os.path.basename(p))
                if (doc.metadata or {}).get("encryption") or getattr(doc, "_olivia_pw", None):
                    # se conserva la protección que traía (al guardar se vuelve a aplicar)
                    import secrets
                    pw = getattr(doc, "_olivia_pw", "") or ""
                    perms = herramientas.permisos_actuales(doc)
                    limita = not all(perms.values())
                    t.seguridad = {"abrir": pw, "duenio": secrets.token_urlsafe(18) if (limita or not pw) else pw,
                                   "permisos": perms}
                if any(w.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE and doc.xref_get_key(w.xref, "V")[0] != "null"
                       for pg_ in doc for w in pg_.widgets()):
                    t.firmado = True
                    self.flash("✍ Este PDF tiene firmas digitales. Proteger ▸ Ver firmas del documento.")
                t.modified = False
                self.update_ui()

    def add_tab(self, doc, path, name, pixmaps=None):
        t = DocTab(self, doc, path, name)
        if pixmaps:
            t.pixmaps = list(pixmaps)
            t.render_all([i for i, pm in enumerate(t.pixmaps) if pm is None])
            for i in range(doc.page_count):
                t.refresh_icon(i)
        t.changed.connect(self.update_ui)
        idx = self.tabs.addTab(t, t.tab_title())
        self.stack.setCurrentWidget(self.tabs)
        self.tabs.setCurrentIndex(idx)
        t.list.setFocus()
        self.update_ui()
        return t

    # ------------------------------------------------------------ guardar
    def save(self):
        t = self.cur
        if not t:
            return False
        if not t.path:
            return self.save_as()
        if not t.modified:
            self.flash("No hay cambios por guardar.")
            return True
        box = QMessageBox(self)
        box.setWindowTitle("Guardar")
        box.setText(f"¿Reemplazar el archivo original «{t.name}» con esta versión?")
        box.setInformativeText("Si prefieres conservar el original, elige «Guardar como copia».")
        b_rep = box.addButton("Reemplazar", QMessageBox.AcceptRole)
        b_copy = box.addButton("Guardar como copia…", QMessageBox.ActionRole)
        box.addButton("Cancelar", QMessageBox.RejectRole)
        box.setDefaultButton(b_copy)
        box.exec()
        if box.clickedButton() is b_rep:
            return self._write(t, t.path)
        if box.clickedButton() is b_copy:
            return self.save_as()
        return False

    def save_as(self):
        t = self.cur
        if not t:
            return False
        start_dir = os.path.dirname(t.path) if t.path else self.last_dir
        suggested = t.name
        if t.path and os.path.join(start_dir, suggested) == t.path:
            suggested = t.base_name() + " (editado).pdf"
        path, _ = QFileDialog.getSaveFileName(self, "Guardar como", os.path.join(start_dir, suggested),
                                              "Documento PDF (*.pdf)")
        if not path:
            return False
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        return self._write(t, path)

    def _write(self, t, path):
        if not self.antes_de_guardar(t):
            return False
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            t.save(path)
        except Exception as ex:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "No se pudo guardar",
                                 f"No fue posible guardar el archivo.\n¿Está abierto en otro programa?\n\nDetalle: {ex}")
            return False
        QApplication.restoreOverrideCursor()
        self.last_dir = os.path.dirname(path)
        self.flash(f"✦ Guardado en {path}")
        self.update_ui()
        return True

    # ------------------------------------------------------------ pestañas
    def close_current_tab(self):
        if self.cur:
            self.close_tab(self.tabs.currentIndex())

    def close_tab(self, idx):
        t = self.tabs.widget(idx)
        self.tabs.setCurrentIndex(idx)
        if t.modified and not self._ask_save(t):
            return False
        self.tabs.removeTab(idx)
        t.deleteLater()
        self.update_ui()
        return True

    def _ask_save(self, t):
        ans = QMessageBox.question(self, "Cambios sin guardar",
                                   f"«{t.name}» tiene cambios sin guardar. ¿Quieres guardarlos?",
                                   QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
                                   QMessageBox.Save)
        if ans == QMessageBox.Cancel:
            return False
        if ans == QMessageBox.Save:
            return self.save()
        return True

    def closeEvent(self, e):
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if t.modified:
                self.tabs.setCurrentIndex(i)
                if not self._ask_save(t):
                    e.ignore()
                    return
        shutil.rmtree(TEMP_DIR, ignore_errors=True)
        e.accept()

    # ------------------------------------------------------------ otros
    def focus_search(self):
        if self.cur:
            self.search_box.setFocus()
            self.search_box.selectAll()

    def run_search(self):
        if self.cur:
            self.cur.search(self.search_box.text())

    def show_help(self):
        d = FadeDialog(self)
        d.setWindowTitle(f"Ayuda — {APP_NAME}")
        d.resize(700, 660)
        lay = QVBoxLayout(d)
        lay.addWidget(ribbon("Ayuda"))
        head = QHBoxLayout()
        lg = QLabel()
        lg.setPixmap(logo_pixmap(64))
        head.addWidget(lg)
        head.addStretch()
        catl = QLabel()
        catl.setPixmap(asset_pixmap("olivia_head", 64))
        head.addWidget(catl)
        head.addStretch()
        lay.addLayout(head)
        lbl = QLabel(HELP_HTML)
        lbl.setWordWrap(True)
        lbl.setTextFormat(Qt.RichText)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        il = QVBoxLayout(inner)
        il.addWidget(lbl)
        il.addStretch()
        sc.setWidget(inner)
        lay.addWidget(sc)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText("Cerrar")
        bb.rejected.connect(d.reject)
        lay.addWidget(bb)
        d.exec()


class Splash(QWidget):
    """Intro al estilo de la suite: papel washi, ensō bermellón detrás de Olivia, pétalos que caen,
    barra de carga con mensajes y créditos. Se salta con clic o con cualquier tecla."""
    MENSAJES = ["Preparando el papel…", "Cargando tipografías…", "Llamando a Olivia…",
                "Revisando los conversores de Word y Excel…", "Afinando la impresión…", "Todo listo"]

    def __init__(self, duration=2600):
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.duration = duration
        self.resize(760, 470)
        scr = QApplication.primaryScreen().availableGeometry()
        self.move(scr.center() - self.rect().center())
        self._olivia = asset_pixmap("olivia", 400)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.skipped = False
        import random
        rnd = random.Random(7)
        self.petals = [(rnd.uniform(0, 1), rnd.uniform(-0.3, 1), rnd.uniform(5, 10), rnd.uniform(0.6, 1.4),
                        rnd.uniform(0, 6.28)) for _ in range(26)]
        tm = QTimer(self)
        tm.timeout.connect(self.update)
        tm.start(30)

    def mousePressEvent(self, e):
        self.skipped = True

    def keyPressEvent(self, e):
        self.skipped = True

    def paintEvent(self, e):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        t = self.clock.elapsed() / 1000.0
        a = min(1.0, t / 0.3)
        p.setOpacity(a)
        W, H = self.width(), self.height()
        card = QRectF(8, 8, W - 16, H - 16)
        p.setPen(QPen(QColor(LINE), 1.2))
        p.setBrush(QColor(WASHI))
        p.drawRoundedRect(card, 18, 18)
        # cinta negra superior con línea rosada (como los diálogos de la suite)
        p.save()
        clip = QPainterPath()
        clip.addRoundedRect(card, 18, 18)
        p.setClipPath(clip)
        p.fillRect(QRectF(8, 8, W - 16, 34), QColor(RIBBON))
        p.fillRect(QRectF(8, 42, W - 16, 3), QColor(PINK))
        p.restore()
        f = QFont("Zen Kaku Gothic New")
        f.setPixelSize(12)
        f.setBold(True)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 3)
        p.setFont(f)
        p.setPen(QColor(RIBBON_TEXT))
        p.drawText(QRectF(28, 8, 400, 34), Qt.AlignVCenter | Qt.AlignLeft, "COMPLEMENTO DE CORTO SUITE")
        p.setPen(QColor(PINK))
        p.drawText(QRectF(W - 330, 8, 300, 34), Qt.AlignVCenter | Qt.AlignRight, "THE EMPIRE")
        # ensō bermellón detrás de Olivia
        cx, cy = 230, 268
        grow = min(1.0, t / 0.9)
        p.setPen(QPen(QColor(VERMILION), 16, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(cx - 165, cy - 165, 330, 330), 100 * 16, int(-330 * 16 * grow))
        p.setPen(Qt.NoPen)
        # pétalos que caen
        for (x0, y0, r, sp, ph) in self.petals:
            y = ((y0 + t * 0.12 * sp) % 1.3) - 0.15
            x = x0 + 0.03 * math.sin(t * 1.5 + ph)
            c = QColor(PETAL)
            c.setAlpha(170)
            p.setBrush(c)
            p.drawPath(_star_path(16 + x * (W - 32), 46 + y * (H - 60), r, (t * 60 * sp + ph * 57) % 360))
        draw_branch(p, W - 12, 62, 0.55, flip=True, alpha=min(1.0, t / 0.6))
        # Olivia
        rise = 14 * (1 - min(1.0, t / 0.8)) ** 2
        ow = self._olivia.width() / self._olivia.devicePixelRatio()
        oh = self._olivia.height() / self._olivia.devicePixelRatio()
        sc = 360 / oh
        p.drawPixmap(QRectF(cx - ow * sc / 2, 72 + rise, ow * sc, oh * sc), self._olivia, QRectF(self._olivia.rect()))
        # nombre: OLIVIA (pesada) + pdf (ligera), como CORTO / maltese
        f = QFont("Zen Kaku Gothic New Black")
        f.setPixelSize(64)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 6)
        p.setFont(f)
        p.setPen(QColor(INK))
        p.drawText(QRectF(410, 120, 330, 80), Qt.AlignLeft | Qt.AlignVCenter, "OLIVIA")
        f2 = QFont("Shippori Mincho B1")
        f2.setPixelSize(30)
        p.setFont(f2)
        p.setPen(QColor(PINK_DARK))
        p.drawText(QRectF(414, 192, 330, 40), Qt.AlignLeft | Qt.AlignVCenter, "pdf")
        f3 = QFont("Shippori Mincho B1")
        f3.setPixelSize(17)
        p.setFont(f3)
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(414, 236, 320, 30), Qt.AlignLeft | Qt.AlignVCenter, TAGLINE)
        # barra de carga con mensajes reales
        k = min(1.0, t * 1000 / self.duration)
        bar = QRectF(414, 300, 300, 4)
        p.setBrush(QColor(LINE))
        p.drawRoundedRect(bar, 2, 2)
        p.setBrush(QColor(VERMILION))
        p.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * k, 4), 2, 2)
        msg = self.MENSAJES[min(len(self.MENSAJES) - 1, int(k * (len(self.MENSAJES) - 1) + 0.0001))]
        f4 = QFont("Zen Kaku Gothic New")
        f4.setPixelSize(12)
        p.setFont(f4)
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(414, 310, 300, 22), Qt.AlignLeft | Qt.AlignVCenter, msg)
        # créditos
        f5 = QFont("Zen Kaku Gothic New")
        f5.setPixelSize(11)
        p.setFont(f5)
        p.setPen(QColor(MUTED))
        p.drawText(QRectF(414, 372, 330, 60), Qt.AlignLeft | Qt.TextWordWrap,
                   "un producto de the empire\nconcepto: Miguel Rincón · desarrollo: the empire Labs\n"
                   f"versión {APP_VERSION}  ·  clic para saltar")
        p.end()


def apply_theme(app, name):
    """Cambia entre modo claro y oscuro (misma lógica que Corto Suite)."""
    global THEME
    THEME = name if name in THEMES else "claro"
    globals().update(THEMES[THEME])
    pal = app.palette()
    pal.setColor(QPalette.Highlight, QColor(PINK))
    pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    pal.setColor(QPalette.Window, QColor(SURFACE))
    pal.setColor(QPalette.Base, QColor(WASHI))
    pal.setColor(QPalette.AlternateBase, QColor(HOVER))
    pal.setColor(QPalette.Text, QColor(INK))
    pal.setColor(QPalette.WindowText, QColor(INK))
    pal.setColor(QPalette.ButtonText, QColor(INK))
    pal.setColor(QPalette.Button, QColor(SURFACE))
    pal.setColor(QPalette.ToolTipBase, QColor(RIBBON))
    pal.setColor(QPalette.ToolTipText, QColor(RIBBON_TEXT))
    pal.setColor(QPalette.PlaceholderText, QColor(MUTED))
    app.setPalette(pal)
    os.makedirs(TEMP_DIR, exist_ok=True)
    close_png = os.path.join(TEMP_DIR, f"close_{THEME}.png")
    make_icon("close", MUTED, 32).pixmap(32, 32).save(close_png)
    check_png = os.path.join(TEMP_DIR, "check.png")
    make_icon("check", "#FFFFFF", 32).pixmap(32, 32).save(check_png)
    app.setStyleSheet(build_style().replace("CLOSE_ICON", close_png.replace("\\", "/"))
                      .replace("CHECK_ICON", check_png.replace("\\", "/")))


def saved_theme():
    try:
        from PySide6.QtCore import QSettings
        return QSettings("the empire", "Olivia").value("tema", "claro")
    except Exception:
        return "claro"


def save_theme(name):
    try:
        from PySide6.QtCore import QSettings
        QSettings("the empire", "Olivia").setValue("tema", name)
    except Exception:
        pass


def setup_app(app):
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(app_icon())
    app.setStyle(QStyleFactory.create("Fusion"))
    herramientas.set_recursos(resource_path())
    from PySide6.QtGui import QFontDatabase
    fdir = resource_path("assets", "fonts")
    try:
        for fn in sorted(os.listdir(fdir)):
            if fn.lower().endswith(".ttf"):
                QFontDatabase.addApplicationFont(os.path.join(fdir, fn))
    except Exception:
        pass
    f = QFont("Zen Kaku Gothic New")
    if not QFontDatabase.hasFamily("Zen Kaku Gothic New"):
        f = QFont("Segoe UI") if sys.platform.startswith("win") else app.font()
    f.setPointSize(10)
    app.setFont(f)
    apply_theme(app, saved_theme())


INBOX = os.path.join(TEMP_DIR, "entrada")


def _file_args():
    """Archivos recibidos por línea de comandos (desde la barra de Corto Suite, «Abrir con» o soltados sobre el ícono)."""
    out = []
    for a in sys.argv[1:]:
        if a.startswith("-"):
            continue
        if os.path.isdir(a) or a.lower().endswith(".pdf") or os.path.splitext(a)[1].lower() in CONVERTIBLE:
            out.append(os.path.abspath(a))
    return out


def _hand_to_running_instance(args):
    """Una sola ventana, como en Corto Suite: si Olivia ya está abierta, le pasa los archivos y termina."""
    from PySide6.QtCore import QLockFile
    os.makedirs(TEMP_DIR, exist_ok=True)
    lock = QLockFile(os.path.join(TEMP_DIR, "olivia.lock"))
    lock.setStaleLockTime(0)
    if lock.tryLock(100):
        return lock          # somos la primera instancia
    try:
        os.makedirs(INBOX, exist_ok=True)
        import uuid
        tmp = os.path.join(INBOX, f"{uuid.uuid4().hex}.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(args) if args else "__mostrar__")
        os.replace(tmp, tmp[:-4] + ".txt")
    except Exception:
        pass
    return None


def _watch_inbox(w):
    from PySide6.QtCore import QFileSystemWatcher
    os.makedirs(INBOX, exist_ok=True)
    for fn in os.listdir(INBOX):
        try:
            os.remove(os.path.join(INBOX, fn))
        except OSError:
            pass
    watcher = QFileSystemWatcher([INBOX], w)

    def read_inbox(_=None):
        for fn in sorted(os.listdir(INBOX)):
            if not fn.endswith(".txt"):
                continue
            path = os.path.join(INBOX, fn)
            try:
                with open(path, encoding="utf-8") as f:
                    lines = [x.strip() for x in f.read().splitlines() if x.strip()]
                os.remove(path)
            except OSError:
                continue
            w.showNormal() if w.isMinimized() else w.show()
            w.raise_()
            w.activateWindow()
            files = [x for x in lines if x != "__mostrar__"]
            if files:
                w.open_paths(files)
    watcher.directoryChanged.connect(read_inbox)
    w._inbox_watcher = watcher
    poll = QTimer(w)          # respaldo por si el aviso del sistema de archivos no llega
    poll.timeout.connect(read_inbox)
    poll.start(1500)


# ᓚᘏᗢ  aquí despierta Olivia · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
def main():
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("theempire.Olivia.PDF.1")
        except Exception:
            pass
    app = QApplication(sys.argv)
    args = _file_args()
    lock = None
    if not os.environ.get("OLIVIA_SELFTEST"):
        lock = _hand_to_running_instance(args)
        if lock is None:
            return
    setup_app(app)
    splash = Splash()
    splash.show()
    app.processEvents()
    w = MainWindow()
    revealed = [False]

    def _reveal():
        if revealed[0]:
            return
        revealed[0] = True
        splash.close()
        fade_window(w, 420)
        w.show()
    QTimer.singleShot(splash.duration, _reveal)
    chk = QTimer(splash)
    chk.timeout.connect(lambda: splash.skipped and _reveal())
    chk.start(60)
    if args:
        QTimer.singleShot(splash.duration + 200, lambda: w.open_paths(args))
    _watch_inbox(w)
    app._olivia_lock = lock
    selftest = os.environ.get("OLIVIA_SELFTEST")
    if selftest:  # verificación técnica de la compilación
        def _check():
            t = w.cur
            ok = t is not None and t.doc.page_count > 0
            info = ""
            if ok:
                t.select_rows([2, 3])
                p = t.temp_pdf_for([2, 3])
                info = f" temp={bool(p) and pymupdf.open(p).page_count} err={getattr(t, 'last_temp_error', '')}"
                t.search(t.doc[0].get_text().split()[0] if t.doc[0].get_text().split() else "a")
            for _ in range(50):
                app.processEvents()
            for src in [x for x in os.environ.get("OLIVIA_SELFTEST_CONVERT", "").split(";") if x]:
                try:
                    o = src + ".pdf"
                    how = convert_to_pdf(src, o)
                    info += f" [conv {os.path.basename(src)}: {how}, {pymupdf.open(o).page_count} pág]"
                except Exception as ex3:
                    info += f" [conv {os.path.basename(src)} ERROR {ex3}]"
            try:
                from PySide6.QtPrintSupport import QPrinter
                pr = QPrinter(QPrinter.HighResolution)
                pr.setOutputFormat(QPrinter.PdfFormat)
                pr.setOutputFileName(os.path.join(TEMP_DIR, "impresion.pdf"))
                okp = w._paint_pages(t, pr, [0, 1, 2], preview=True)
                info += f" [imprimir: {okp}, {pymupdf.open(os.path.join(TEMP_DIR, 'impresion.pdf')).page_count} pág]"
            except Exception as ex5:
                info += f" [imprimir ERROR {ex5!r}]"
            cp = os.environ.get("OLIVIA_SELFTEST_COMPRESS")
            if cp:
                try:
                    import time as _t
                    raw = open(cp, "rb").read()
                    t0 = _t.time()
                    sizes = {n: len(compress_bytes(raw, n)) for n in ("alta", "equilibrado", "liviano")}
                    info += (f" [comprimir {human_size(len(raw))} -> " +
                             ", ".join(f"{n}: {human_size(v)}" for n, v in sizes.items()) + f" en {_t.time() - t0:.1f}s]")
                except Exception as ex6:
                    info += f" [comprimir ERROR {ex6!r}]"
            fold = os.environ.get("OLIVIA_SELFTEST_FOLDER")
            if fold:
                try:
                    jobs, copies = scan_folder(fold, fold + " (PDF)")
                    res = convert_batch(jobs)
                    info += f" [carpeta: {sum(1 for r in res if not r[3])}/{len(jobs)} ok, {len(copies)} pdf]"
                except Exception as ex4:
                    info += f" [carpeta ERROR {ex4!r}]"
            scan = os.environ.get("OLIVIA_SELFTEST_21")
            if scan:   # herramientas 2.1 dentro del ejecutable
                try:
                    sd = pymupdf.open(scan)
                    h_, pal = herramientas.ocr(sd, range(sd.page_count))
                    info += f" [ocr: {h_} pág, {pal} palabras, Peña={bool(sd[0].search_for('Peña'))}]"
                    pa, inf_, av_ = herramientas.a_pdfa(t.doc.tobytes())
                    info += f" [pdfa: {len(pa)} bytes, revisión={herramientas.revisar_pdfa(pymupdf.open(stream=pa, filetype='pdf')) or 'ok'}]"
                    cif = herramientas.opciones_cifrado({"abrir": "x1", "duenio": "y2", "permisos": {"imprimir": True}})
                    cd = pymupdf.open(stream=t.doc.tobytes(**cif), filetype="pdf")
                    info += f" [cifrado: pide={cd.needs_pass} abre={bool(cd.authenticate('x1'))}]"
                    cmp_ = herramientas.comparar(t.doc, pymupdf.open(stream=t.doc.tobytes(), filetype="pdf"))
                    info += f" [comparar: {sum(1 for r in cmp_ if r['estado'] != 'igual')} cambios]"
                    ed = pymupdf.open(stream=t.doc.tobytes(), filetype="pdf")
                    herramientas.estampar(ed, range(ed.page_count), {"id": "Página {n} de {total}"}, fuente="suite")
                    herramientas.marcar_texto(ed[0], ed[0].rect, "resaltar")
                    png = herramientas.firma_escrita_png("Prueba")
                    herramientas.firmar(ed[0], (100, 100, 250, 160), png)
                    info += f" [editar: num={'Página 1 de' in ed[0].get_text()} firma={len(ed[0].get_images())}]"
                    alm = firmas.Almacen(os.path.join(TEMP_DIR, "firmas_prueba"))
                    alm.borrar_todo()
                    ss = alm.crear("Prueba Olivia", "2468")
                    fid = ss.agregar("f", png)
                    ss2 = alm.abrir("2468")
                    so = ss2.firmar_pdf(t.doc.tobytes(), [(0, pymupdf.Rect(300, 300, 460, 360), fid)], motivo="Prueba")
                    vv = firmas.verificar(so, alm.autoridad())
                    crudo = open(os.path.join(alm.carpeta, f"firma_{fid}.olv"), "rb").read()
                    info += (f" [firma digital: íntegra={vv[0]['intacta']} tuya={vv[0]['tuya']} "
                             f"protegida={b'IHDR' not in crudo} dpapi={sys.platform.startswith('win')}]")
                    alm.borrar_todo()
                    try:      # escáner real: sin escáner debe responder con un mensaje claro, sin romperse
                        escaner.listar()
                        info += " [escáner real: listar ok]"
                    except escaner.ErrorEscaner as exs:
                        info += f" [escáner real: {str(exs)[:60]}]"
                    os.environ["OLIVIA_ESCANER_PRUEBA"] = "1"
                    im_, _ = escaner.escanear("prueba", 150, "color", (0, 0, 215.9, 279.4))
                    pdf_ = pymupdf.open(stream=escaner.a_pdf([(escaner.mejorar_documento(im_), 150)]), filetype="pdf")
                    dsal = os.path.join(TEMP_DIR, "escaneo_prueba")
                    os.makedirs(dsal, exist_ok=True)
                    fs_ = []
                    for fx in ("jpg", "png", "tif", "bmp"):
                        fs_ += escaner.guardar_imagenes([(im_, 150), (im_, 150)], os.path.join(dsal, "e." + fx), fx)
                    del os.environ["OLIVIA_ESCANER_PRUEBA"]
                    info += f" [escanear simulado: pdf {pdf_[0].rect.width:.0f}x{pdf_[0].rect.height:.0f} pt, imágenes {len(fs_)}]"
                    # 2.4 revista web
                    dre = os.path.join(TEMP_DIR, "revista_prueba")
                    ore = revista.opciones_base("Revista de prueba")
                    ore["salida"] = "ambas"
                    rre = revista.exportar(t.doc.tobytes(), dre, "Revista de prueba", ore, pdf_descarga=t.doc.tobytes(),
                                           version_olivia=APP_VERSION)
                    nimg = sum(len(os.listdir(os.path.join(rre["carpeta"], "paginas", v))) for v in rre["versiones"])
                    info += (f" [revista: {rre['paginas']} págs, {nimg} imágenes webp, "
                             f"visor {os.path.getsize(os.path.join(rre['carpeta'], 'visor', 'revista.js'))} b, "
                             f"único {os.path.getsize(rre['unico']) // 1024} KB]")
                except Exception as ex7:
                    import traceback
                    info += f" [2.1 ERROR {ex7!r} {traceback.format_exc()[-300:]}]"
            for nm in ("prueba á.txt", "prueba a.txt"):
                try:
                    with open(os.path.join(TEMP_DIR, nm), "w") as fh2:
                        fh2.write("x")
                    info += f" [{ascii(nm)} ok]"
                except Exception as ex2:
                    info += f" [{ascii(nm)} {ex2!r}]"
            w.grab().save(selftest + ".png")
            with open(selftest + ".txt", "w", encoding="utf-8") as fh:
                fh.write(f"ok={ok} pages={t.doc.page_count if t else 0} hits={len(t.hits) if t else 0}{info}\n")
            os._exit(0)
        QTimer.singleShot(4000, _check)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
