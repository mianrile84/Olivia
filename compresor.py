# -*- coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#                        z Z
#                   z  Z
#              /\_/\                   C O M P R E S O R
#             ( -.- )___               Olivia se hace bolita y el PDF también
#            /  ▓▓▓▓▓▓▓ \__
#           (_ ▓▓▓▓▓▓▓▓▓___)>          MIGUEL CODE
#         ___[ PDF ][ PDF ]___         Miguel Ángel Rincón León · @mianrile
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
Reducción de peso de PDF sin tocar el contenido.

Qué hace:
  - Cada imagen se reduce a la resolución con la que realmente se ve en la página
    (según el nivel elegido) y se recomprime una sola vez aunque aparezca en varias páginas.
  - Las imágenes con transparencia conservan la transparencia.
  - Las fuentes incrustadas se recortan a los caracteres usados.
  - Se eliminan objetos duplicados o huérfanos y se comprime la estructura del archivo.
"""
import io

import pymupdf

# nivel: (dpi máximo de las imágenes, calidad JPEG)
NIVELES = {
    "alta": (300, 90),
    "equilibrado": (150, 78),
    "liviano": (100, 60),
}
NOMBRES = {
    "alta": "Alta calidad",
    "equilibrado": "Equilibrado",
    "liviano": "Más liviano",
}
DESCRIPCIONES = {
    "alta": "Para imprimir. Imágenes nítidas hasta 300 ppp.",
    "equilibrado": "Para pantalla y para compartir. Se ve bien y pesa poco.",
    "liviano": "Para correo o web. Lo más pequeño posible; las fotos pierden algo de detalle.",
}


def _image_uses(doc):
    """xref de imagen -> mayor tamaño (en pulgadas) con el que se dibuja en alguna página."""
    uses = {}
    for page in doc:
        for img in page.get_images(full=True):
            xref = img[0]
            try:
                rects = page.get_image_rects(xref)
            except Exception:
                rects = []
            for r in rects:
                w_in, h_in = abs(r.width) / 72.0, abs(r.height) / 72.0
                cur = uses.get(xref, (0.0, 0.0))
                uses[xref] = (max(cur[0], w_in), max(cur[1], h_in))
    return uses


def _pil():
    from PIL import Image
    return Image


def _recompress(doc, xref, size_in, dpi, quality):
    """Devuelve bytes nuevos (JPEG o PNG) si la imagen queda más liviana; si no, None."""
    Image = _pil()
    info = doc.extract_image(xref)
    if not info:
        return None
    orig_len = len(doc.xref_stream_raw(xref) or b"")
    w, h = info.get("width", 0), info.get("height", 0)
    if w < 32 or h < 32:
        return None
    smask = info.get("smask", 0)
    tw = max(1, int(round(size_in[0] * dpi))) if size_in[0] else w
    th = max(1, int(round(size_in[1] * dpi))) if size_in[1] else h
    scale = min(1.0, max(tw / w, th / h))
    lossy_source = info.get("ext") in ("jpeg", "jpg", "jpx")
    if scale > 0.9 and lossy_source and info.get("ext") != "jpx":
        return None  # ya está comprimida y no sobra resolución
    pix = pymupdf.Pixmap(doc, xref)
    if pix.colorspace and pix.colorspace.n not in (1, 3):
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    if pix.alpha:
        pix = pymupdf.Pixmap(pix, 0)
    mode = "L" if pix.n == 1 else "RGB"
    im = Image.frombytes(mode, (pix.width, pix.height), pix.samples)
    alpha = None
    if smask:
        try:
            mpix = pymupdf.Pixmap(doc, smask)
            if mpix.n == 1 and (mpix.width, mpix.height) == (pix.width, pix.height):
                alpha = Image.frombytes("L", (mpix.width, mpix.height), mpix.samples)
        except Exception:
            alpha = None
    if scale < 0.9:
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        im = im.resize((nw, nh), Image.LANCZOS)
        if alpha is not None:
            alpha = alpha.resize((nw, nh), Image.LANCZOS)
    buf = io.BytesIO()
    if alpha is not None:
        im = im.convert("RGBA") if mode == "RGB" else im.convert("LA")
        im.putalpha(alpha)
        im.save(buf, "PNG", optimize=True)
    else:
        # pocas tintas (logos, diagramas, capturas planas) -> PNG; fotos -> JPEG
        few_colors = im.getcolors(maxcolors=256) is not None
        if few_colors:
            im.convert("P", palette=Image.ADAPTIVE, colors=256).save(buf, "PNG", optimize=True)
        else:
            im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True, subsampling=0 if quality >= 88 else 2)
    data = buf.getvalue()
    if orig_len and len(data) >= orig_len * 0.95:
        return None
    return data


def compress_bytes(data, nivel="equilibrado", progress=None):
    """Recibe los bytes de un PDF y devuelve los bytes del PDF más liviano."""
    dpi, quality = NIVELES[nivel]
    doc = pymupdf.open(stream=data, filetype="pdf")
    uses = _image_uses(doc)
    total = len(uses)
    done = set()
    for k, (xref, size_in) in enumerate(uses.items()):
        if progress:
            progress(k + 1, total)
        if xref in done:
            continue
        done.add(xref)
        try:
            new = _recompress(doc, xref, size_in, dpi, quality)
        except Exception:
            new = None
        if not new:
            continue
        # reemplaza la imagen en su xref: vale para todas las páginas que la usan
        for page in doc:
            if any(img[0] == xref for img in page.get_images(full=True)):
                try:
                    page.replace_image(xref, stream=new)
                except Exception:
                    pass
                break
    try:
        doc.subset_fonts()
    except Exception:
        pass
    out = doc.tobytes(garbage=4, deflate=True, deflate_images=True, deflate_fonts=True, use_objstms=1)
    doc.close()
    # nunca entregar algo más pesado que el original optimizado sin pérdida
    if len(out) > len(data):
        try:
            d2 = pymupdf.open(stream=data, filetype="pdf")
            alt = d2.tobytes(garbage=4, deflate=True, use_objstms=1)
            d2.close()
            out = alt if len(alt) < len(data) else data
        except Exception:
            out = data
    return out


def optimize_lossless(doc):
    """Bytes del documento con limpieza y compresión sin pérdida (para Guardar / Exportar)."""
    return doc.tobytes(garbage=4, deflate=True, deflate_images=True, deflate_fonts=True, use_objstms=1)


def human_size(n):
    if n < 1024 * 1024:
        return f"{max(1, round(n / 1024))} KB"
    return f"{n / (1024 * 1024):.1f} MB".replace(".", ",")
