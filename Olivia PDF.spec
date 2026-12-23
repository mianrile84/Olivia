# -*- mode: python ; coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#         /\_/\    receta para armar a Olivia (PyInstaller)
#        ( ◒.◒ )   MIGUEL CODE · Miguel Ángel Rincón León · @mianrile · 2026
#         > ▾ <
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Compilación:  pyinstaller --noconfirm --clean "Olivia PDF.spec"

from PyInstaller.utils.hooks import collect_submodules, collect_data_files, copy_metadata

EXCLUDE_DATA = ("pymupdf\\layout", "pymupdf/layout", "mupdf-devel", "pymupdf\\_pymupdf_layout")
EXCLUDE_BIN = ("icuuc.dll", "Qt6Network", "Qt6Qml", "Qt6Quick", "Qt6Pdf", "opengl32sw", "qtuiotouch")

a = Analysis(
    ["olivia_pdf.py"],
    pathex=[],
    binaries=[],
    datas=[("assets/*.png", "assets"), ("assets/fonts/*", "assets/fonts"), ("assets/tessdata/*.traineddata", "assets/tessdata"), ("assets/revista/*", "assets/revista")] + collect_data_files("pyhanko") + copy_metadata("pyhanko") + copy_metadata("pyhanko-certvalidator"),
    hiddenimports=["herramientas", "firmas", "escaner", "revista", "PIL.WebPImagePlugin", "PIL.TiffImagePlugin", "PIL.BmpImagePlugin", "PIL.JpegImagePlugin", "PIL.PngImagePlugin", "PIL.ImageCms", "PIL.ImageChops"] + collect_submodules("pyhanko") + collect_submodules("pyhanko_certvalidator") + collect_submodules("asn1crypto") + ["tzdata"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "pydoc", "pymupdf.layout", "pymupdf4llm", "onnxruntime", "numpy",
              "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf"],
    noarchive=False,
)
a.datas = [d for d in a.datas if not any(x in d[0] for x in EXCLUDE_DATA)]
a.binaries = [b for b in a.binaries if not any(x.lower() in b[0].lower() for x in EXCLUDE_BIN)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Olivia PDF",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon="olivia.ico",
    version="version.txt",
)
