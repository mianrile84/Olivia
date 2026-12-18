# -*- coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#               /\_/\
#              ( ◒.◒ )          herramientas de Olivia
#               > ▾ <           recortar · numerar · unir · comparar · OCR · tachar · PDF/A
#             _/ ▓▓▓ \_
#            / ▓▓▓▓▓▓▓ \        MIGUEL CODE
#           |  ▓▓   ▓▓  |       Miguel Ángel Rincón León · @mianrile
#           |  ▓▓▓▓▓▓▓  | /\    the empire · 2026
#            \__(_)(_)_/_/  >
#                             ˇ   ← la cola: corta, en punta, como la de verdad
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
Olivia 2.1 — motor de las herramientas nuevas (sin interfaz).

Todo es local: PyMuPDF (MuPDF + Tesseract integrado) y Pillow. Nada se descarga ni sale del equipo.
Coordenadas: las funciones que reciben rectángulos de la página usan las coordenadas
«sin girar» de PyMuPDF (las mismas de get_text / anotaciones), salvo donde se diga «de pantalla».
"""
import datetime
import difflib
import io
import os
import re
import unicodedata

import pymupdf

RECURSOS = os.path.dirname(os.path.abspath(__file__))


def set_recursos(path):
    global RECURSOS
    RECURSOS = path


def tessdata_dir():
    return os.path.join(RECURSOS, "assets", "tessdata")


def mm(v):
    return float(v) * 72.0 / 25.4


# ---------------------------------------------------------------------------
# Fuentes incrustadas (para que lo que agrega Olivia sirva también en PDF/A)
# ---------------------------------------------------------------------------
_FUENTES_BASE = {"sans": "helv", "sans-negrita": "hebo", "serif": "tiro", "serif-negrita": "tibo", "mono": "cour"}
_BUF = {}


def fuente_buffer(clave):
    if clave not in _BUF:
        if clave == "suite":
            p = os.path.join(RECURSOS, "assets", "fonts", "ZenKakuGothicNew-Medium.ttf")
            if os.path.exists(p):
                with open(p, "rb") as f:
                    _BUF[clave] = f.read()
            else:
                _BUF[clave] = pymupdf.Font("helv").buffer
        elif clave in ("manuscrita", "manuscrita2"):
            nombre = "GreatVibes-Regular.ttf" if clave == "manuscrita" else "Allura-Regular.ttf"
            p = os.path.join(RECURSOS, "assets", "fonts", nombre)
            with open(p, "rb") as f:
                _BUF[clave] = f.read()
        else:
            _BUF[clave] = pymupdf.Font(_FUENTES_BASE.get(clave, "helv")).buffer
    return _BUF[clave]


def fuente_obj(clave):
    return pymupdf.Font(fontbuffer=fuente_buffer(clave))


def _clave_valida(clave, texto):
    """Si la fuente elegida no tiene algún carácter, usa la sans."""
    if clave == "suite":
        f = fuente_obj("suite")
        if any(not f.has_glyph(ord(c)) for c in texto if not c.isspace()):
            return "sans"
    return clave


def _pon_fuente(page, clave):
    nombre = "Olv" + re.sub(r"[^A-Za-z0-9]", "", clave.title())
    page.insert_font(fontname=nombre, fontbuffer=fuente_buffer(clave))
    return nombre


def a_pagina(page, rect_pantalla):
    """Rectángulo en coordenadas de pantalla (página girada) → coordenadas sin girar."""
    r = pymupdf.Rect(rect_pantalla) * page.derotation_matrix
    r.normalize()
    return r


def a_pantalla(page, rect):
    r = pymupdf.Rect(rect) * page.rotation_matrix
    r.normalize()
    return r


def _rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return tuple(c)


# ---------------------------------------------------------------------------
# 1. Páginas: recortar márgenes, numerar, encabezado y pie
# ---------------------------------------------------------------------------
def caja_contenido(page, holgura=0.0):
    """Rectángulo (coordenadas de la página, sin girar) que encierra todo lo visible."""
    area = abs(page.rect)
    caja = pymupdf.Rect()
    for tipo, r in page.get_bboxlog():
        r = pymupdf.Rect(r)
        if r.is_empty or r.is_infinite:
            continue
        # fondos blancos de página completa no cuentan como contenido
        if tipo.startswith("fill-path") and abs(r) > 0.97 * area:
            continue
        caja |= r
    if caja.is_empty:
        return None
    caja = pymupdf.Rect(caja.x0 - holgura, caja.y0 - holgura, caja.x1 + holgura, caja.y1 + holgura)
    lim = pymupdf.Rect(0, 0, page.cropbox.width, page.cropbox.height)
    caja &= lim
    return caja


def recortar(doc, filas, modo="auto", margenes_mm=(10, 10, 10, 10), holgura_mm=4):
    """Recorta páginas cambiando su CropBox (no se borra nada: se puede deshacer en Olivia).
    modo «auto»: ajusta al contenido con una holgura. modo «manual»: quita márgenes fijos
    (izquierda, arriba, derecha, abajo en mm, tal como se ve la página)."""
    hechas = 0
    for i in filas:
        page = doc[i]
        if modo == "auto":
            caja = caja_contenido(page, mm(holgura_mm))
            if caja is None or caja.width < 10 or caja.height < 10:
                continue
        else:
            l, t, r, b = (mm(x) for x in margenes_mm)
            pr = page.rect
            vis = pymupdf.Rect(pr.x0 + l, pr.y0 + t, pr.x1 - r, pr.y1 - b)
            if vis.width < 20 or vis.height < 20:
                raise ValueError(f"En la página {i + 1} los márgenes se comen toda la página.")
            caja = a_pagina(page, vis)
        nueva = caja + (page.cropbox_position.x, page.cropbox_position.y,
                        page.cropbox_position.x, page.cropbox_position.y)
        nueva &= page.mediabox
        page.set_cropbox(nueva)
        hechas += 1
    return hechas


POSICIONES = {
    "si": ("arriba", 0), "sc": ("arriba", 1), "sd": ("arriba", 2),
    "ii": ("abajo", 0), "ic": ("abajo", 1), "id": ("abajo", 2),
}
NOMBRE_POS = {"si": "Arriba a la izquierda", "sc": "Arriba al centro", "sd": "Arriba a la derecha",
              "ii": "Abajo a la izquierda", "ic": "Abajo al centro", "id": "Abajo a la derecha"}


def formatear(plantilla, n, total, archivo=""):
    hoy = datetime.date.today()
    return (plantilla.replace("{n}", str(n)).replace("{total}", str(total))
            .replace("{fecha}", hoy.strftime("%d/%m/%Y")).replace("{archivo}", archivo))


def estampar(doc, filas, textos, fuente="sans", tam=10, color="#1C191A", margen_mm=10,
             inicio=1, omitir_primera=False, archivo=""):
    """Escribe textos en las posiciones pedidas (dict pos → plantilla con {n} {total} {fecha} {archivo}).
    Sirve para numerar y para encabezado / pie de página. Fuente incrustada."""
    filas = list(filas)
    contables = filas[1:] if omitir_primera else filas
    total = len(contables) + inicio - 1
    col = _rgb(color)
    margen = mm(margen_mm)
    hechas = 0
    for k, i in enumerate(contables):
        page = doc[i]
        n = inicio + k
        pr = page.rect                         # tal como se ve (girada)
        alto = tam * 1.6
        for pos, plantilla in textos.items():
            if not plantilla or not plantilla.strip():
                continue
            texto = formatear(plantilla, n, total, archivo)
            clave = _clave_valida(fuente, texto)
            fname = _pon_fuente(page, clave)
            vert, col_h = POSICIONES[pos]
            y0 = pr.y0 + margen if vert == "arriba" else pr.y1 - margen - alto
            caja_vis = pymupdf.Rect(pr.x0 + margen, y0, pr.x1 - margen, y0 + alto)
            caja = a_pagina(page, caja_vis)
            r = -1
            t = tam
            while r < 0 and t > 4:
                r = page.insert_textbox(caja, texto, fontname=fname, fontsize=t, color=col,
                                        align=col_h, rotate=page.rotation)
                t -= 0.5
        hechas += 1
    return hechas


# ---------------------------------------------------------------------------
# 2. Entre documentos: unir carpeta y comparar versiones
# ---------------------------------------------------------------------------
def _clave_natural(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def listar_carpeta(carpeta, subcarpetas=True, extensiones=(".pdf",)):
    """Archivos de la carpeta en orden natural (1, 2, 10…), subcarpetas después de sus archivos."""
    out = []
    try:
        nombres = sorted(os.listdir(carpeta), key=_clave_natural)
    except OSError:
        return out
    for n in nombres:
        p = os.path.join(carpeta, n)
        if os.path.isfile(p) and os.path.splitext(n)[1].lower() in extensiones and not n.startswith("~$"):
            out.append(p)
    if subcarpetas:
        for n in nombres:
            p = os.path.join(carpeta, n)
            if os.path.isdir(p) and not n.startswith("."):
                out += listar_carpeta(p, True, extensiones)
    return out


def unir(rutas, raiz=None, marcadores=True, abrir=None, titulos=None):
    """Une los PDF en uno solo. Devuelve (doc, problemas). Agrega un marcador por archivo.
    `abrir(ruta)` permite pedir contraseña desde la interfaz; si devuelve None se salta."""
    nuevo = pymupdf.open()
    toc, problemas = [], []
    for ruta in rutas:
        try:
            if abrir:
                src = abrir(ruta)
                if src is None:
                    problemas.append((ruta, "tiene contraseña y no se abrió"))
                    continue
            else:
                with open(ruta, "rb") as f:
                    src = pymupdf.open(stream=f.read(), filetype="pdf")
                if src.needs_pass:
                    problemas.append((ruta, "tiene contraseña"))
                    continue
            if src.page_count == 0:
                problemas.append((ruta, "no tiene páginas"))
                continue
            inicio = nuevo.page_count
            nuevo.insert_pdf(src)
            if titulos and ruta in titulos:
                titulo = titulos[ruta]
            else:
                titulo = os.path.splitext(os.path.relpath(ruta, raiz) if raiz else os.path.basename(ruta))[0]
            toc.append([1, titulo.replace("\\", " / ").replace("/", " / "), inicio + 1])
        except Exception as ex:  # archivo dañado: se informa y se sigue
            problemas.append((ruta, str(ex) or "está dañado"))
    if marcadores and toc:
        try:
            nuevo.set_toc(toc)
        except Exception:
            pass
    return nuevo, problemas


def _firma_pagina(page):
    t = re.sub(r"\s+", " ", page.get_text("text")).strip().lower()
    return t[:400]


def alinear_paginas(a, b):
    """Empareja las páginas de dos versiones aunque se hayan agregado o quitado páginas."""
    fa = [_firma_pagina(p) for p in a]
    fb = [_firma_pagina(p) for p in b]
    if not any(fa) and not any(fb):        # escaneados sin texto: por posición
        n = max(len(fa), len(fb))
        return [(i if i < len(fa) else None, i if i < len(fb) else None) for i in range(n)]
    sm = difflib.SequenceMatcher(None, fa, fb, autojunk=False)
    pares = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            pares += [(i1 + k, j1 + k) for k in range(i2 - i1)]
        elif op == "replace":
            n = max(i2 - i1, j2 - j1)
            for k in range(n):
                pares.append((i1 + k if i1 + k < i2 else None, j1 + k if j1 + k < j2 else None))
        elif op == "delete":
            pares += [(i, None) for i in range(i1, i2)]
        else:
            pares += [(None, j) for j in range(j1, j2)]
    return pares


def _palabras(page):
    ws = page.get_text("words", sort=True)
    return [(pymupdf.Rect(w[:4]), w[4]) for w in ws]


def _unir_rects(rects, tol=2.0):
    """Une rectángulos de una misma línea que se tocan, para resaltar frases y no palabra por palabra."""
    out = []
    for r in rects:
        if out and abs(out[-1].y0 - r.y0) < tol and abs(out[-1].y1 - r.y1) < tol and r.x0 - out[-1].x1 < 8:
            out[-1] |= r
        else:
            out.append(pymupdf.Rect(r))
    return out


def _difs_imagen(pa, pb, ancho=700, umbral=40, celda=10):
    """Zonas donde las páginas se ven distintas (imágenes, sellos, firmas, dibujos)."""
    from PIL import Image, ImageChops
    za = ancho / max(pa.rect.width, 1)
    ia = pa.get_pixmap(matrix=pymupdf.Matrix(za, za), alpha=False)
    zb = ancho / max(pb.rect.width, 1)
    ib = pb.get_pixmap(matrix=pymupdf.Matrix(zb, zb), alpha=False)
    A = Image.frombytes("RGB", (ia.width, ia.height), ia.samples).convert("L")
    B = Image.frombytes("RGB", (ib.width, ib.height), ib.samples).convert("L")
    if B.size != A.size:
        B = B.resize(A.size)
    d = ImageChops.difference(A, B).point(lambda v: 255 if v > umbral else 0)
    w, h = d.size
    cw, ch = (w + celda - 1) // celda, (h + celda - 1) // celda
    peq = d.resize((cw, ch), Image.BOX)
    data = peq.load()
    marcadas = {(x, y) for y in range(ch) for x in range(cw) if data[x, y] > 6}
    cajas = []
    vistos = set()
    for c in marcadas:
        if c in vistos:
            continue
        pila, x0, y0, x1, y1 = [c], c[0], c[1], c[0], c[1]
        vistos.add(c)
        while pila:
            x, y = pila.pop()
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    v = (x + dx, y + dy)
                    if v in marcadas and v not in vistos:
                        vistos.add(v)
                        pila.append(v)
        cajas.append((x0, y0, x1 + 1, y1 + 1))
    # a coordenadas de pantalla de cada página → sin girar
    out_a, out_b = [], []
    for x0, y0, x1, y1 in cajas:
        ra = pymupdf.Rect(x0 * celda / za, y0 * celda / za, x1 * celda / za, y1 * celda / za)
        sx, sy = pb.rect.width / max(pa.rect.width, 1), pb.rect.height / max(pa.rect.height, 1)
        rb = pymupdf.Rect(ra.x0 * sx, ra.y0 * sy, ra.x1 * sx, ra.y1 * sy)
        out_a.append(a_pagina(pa, ra))
        out_b.append(a_pagina(pb, rb))
    return out_a, out_b


def comparar_paginas(pa, pb):
    """Diferencias entre dos páginas. Devuelve dict con rectángulos (sin girar) y cambios de texto."""
    res = {"quitado": [], "agregado": [], "img_a": [], "img_b": [], "cambios": []}
    wa, wb = _palabras(pa), _palabras(pb)
    sa = [unicodedata.normalize("NFC", t) for _, t in wa]
    sb = [unicodedata.normalize("NFC", t) for _, t in wb]
    sm = difflib.SequenceMatcher(None, sa, sb, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        if i2 > i1:
            res["quitado"] += _unir_rects([wa[k][0] for k in range(i1, i2)])
        if j2 > j1:
            res["agregado"] += _unir_rects([wb[k][0] for k in range(j1, j2)])
        res["cambios"].append((op, " ".join(sa[i1:i2]), " ".join(sb[j1:j2])))
    ia, ib = _difs_imagen(pa, pb)
    # lo que ya explica el texto no se repite como cambio de imagen
    def explicada(r, lista):
        # el texto que cambia corre el resto de la línea: eso no es «se ve distinto»
        for q in lista:
            alto = min(r.height, q.height) or 1
            if min(r.y1, q.y1) - max(r.y0, q.y0) > 0.4 * alto:
                return True
        return False
    # «se ve distinto» es para lo que no es texto (imágenes, sellos, firmas, dibujos); el texto ya se comparó
    graf_a = [pymupdf.Rect(b["bbox"]) for b in pa.get_image_info()] + [pymupdf.Rect(d["rect"]) for d in pa.get_drawings()]
    graf_b = [pymupdf.Rect(b["bbox"]) for b in pb.get_image_info()] + [pymupdf.Rect(d["rect"]) for d in pb.get_drawings()]
    hay_texto = bool(wa or wb)

    def grafica(ra, rb):
        if not hay_texto:
            return True
        return any(ra.intersects(g) for g in graf_a) or any(rb.intersects(g) for g in graf_b)
    pares = [(ra, rb) for ra, rb in zip(ia, ib) if grafica(ra, rb) and not explicada(ra, res["quitado"] + res["agregado"])]
    res["img_a"] = [ra for ra, _ in pares]
    res["img_b"] = [rb for _, rb in pares]
    return res


def comparar(a, b, progreso=None):
    """Compara dos documentos completos. Devuelve lista de pares con sus diferencias."""
    pares = alinear_paginas(a, b)
    out = []
    for k, (i, j) in enumerate(pares):
        if progreso:
            progreso(k, len(pares))
        if i is None or j is None:
            out.append({"a": i, "b": j, "estado": "agregada" if i is None else "quitada", "difs": None})
            continue
        d = comparar_paginas(a[i], b[j])
        cambia = bool(d["quitado"] or d["agregado"] or d["img_a"] or d["img_b"])
        out.append({"a": i, "b": j, "estado": "cambia" if cambia else "igual", "difs": d})
    return out


def informe_comparacion(a, b, resultado, nombre_a, nombre_b, solo_cambios=True):
    """PDF horizontal con cada par de páginas lado a lado y las diferencias marcadas."""
    out = pymupdf.open()
    W, H = 842, 595
    rojo, verde, oro = (0.76, 0.25, 0.18), (0.18, 0.55, 0.34), (0.69, 0.53, 0.23)
    f = "OlvSans"
    portada = out.new_page(width=W, height=H)
    portada.insert_font(fontname=f, fontbuffer=fuente_buffer("sans"))
    ncamb = sum(1 for r in resultado if r["estado"] != "igual")
    lineas = [f"Comparación de versiones — Olivia", "",
              f"Versión A: {nombre_a}", f"Versión B: {nombre_b}", "",
              f"Páginas comparadas: {len(resultado)}  ·  con cambios: {ncamb}",
              f"Fecha: {datetime.datetime.now():%d/%m/%Y %H:%M}", "",
              "Rojo: texto que estaba en A y ya no está.  Verde: texto nuevo en B.",
              "Dorado: zonas que se ven distintas (imágenes, sellos, firmas, dibujos)."]
    portada.insert_textbox(pymupdf.Rect(60, 60, W - 60, H - 60), "\n".join(lineas), fontname=f, fontsize=13,
                           color=(0.11, 0.1, 0.1))
    for r in resultado:
        if solo_cambios and r["estado"] == "igual":
            continue
        pg = out.new_page(width=W, height=H)
        pg.insert_font(fontname=f, fontbuffer=fuente_buffer("sans"))
        celdas = [pymupdf.Rect(20, 40, W / 2 - 10, H - 20), pymupdf.Rect(W / 2 + 10, 40, W - 20, H - 20)]
        etiqueta = {"cambia": "con cambios", "agregada": "página nueva en B", "quitada": "página quitada en B"}[r["estado"]]
        pa = f"A pág. {r['a'] + 1}" if r["a"] is not None else "A —"
        pb = f"B pág. {r['b'] + 1}" if r["b"] is not None else "B —"
        pg.insert_text((20, 26), f"{pa}   ·   {pb}   ·   {etiqueta}", fontname=f, fontsize=11, color=(0.11, 0.1, 0.1))
        for lado, (src, idx) in enumerate(((a, r["a"]), (b, r["b"]))):
            celda = celdas[lado]
            pg.draw_rect(celda, color=(0.82, 0.78, 0.73), width=0.6)
            if idx is None:
                pg.insert_textbox(celda, "\n\n(no existe en esta versión)", fontname=f, fontsize=12,
                                  color=(0.5, 0.45, 0.42), align=1)
                continue
            sp = src[idx]
            pr = sp.rect
            esc = min(celda.width / pr.width, celda.height / pr.height)
            dest = pymupdf.Rect(celda.x0, celda.y0, celda.x0 + pr.width * esc, celda.y0 + pr.height * esc)
            pg.show_pdf_page(dest, src, idx)
            if r["difs"]:
                claves = (("quitado", rojo), ("img_a", oro)) if lado == 0 else (("agregado", verde), ("img_b", oro))
                for clave, colr in claves:
                    for q in r["difs"][clave]:
                        v = a_pantalla(sp, q)
                        rr = pymupdf.Rect(dest.x0 + v.x0 * esc, dest.y0 + v.y0 * esc,
                                          dest.x0 + v.x1 * esc, dest.y0 + v.y1 * esc)
                        pg.draw_rect(rr, color=colr, fill=colr, fill_opacity=0.22, width=0.8)
    return out


# ---------------------------------------------------------------------------
# 3. Conversión: PDF a imagen y OCR
# ---------------------------------------------------------------------------
def exportar_imagenes(doc, filas, carpeta, base, formato="png", dpi=150, calidad=88, progreso=None):
    os.makedirs(carpeta, exist_ok=True)
    rutas = []
    ancho = max(3, len(str(doc.page_count)))
    for k, i in enumerate(filas):
        if progreso:
            progreso(k, len(filas))
        pix = doc[i].get_pixmap(dpi=dpi, alpha=False)
        nombre = f"{base} - pág {str(i + 1).zfill(ancho)}.{'jpg' if formato == 'jpg' else 'png'}"
        ruta = os.path.join(carpeta, nombre)
        if formato == "jpg":
            data = pix.tobytes("jpg", jpg_quality=calidad)
        else:
            data = pix.tobytes("png")
        with open(ruta, "wb") as f:
            f.write(data)
        rutas.append(ruta)
    return rutas


def tiene_texto(page, minimo=12):
    return len(page.get_text("text").strip()) >= minimo


def paginas_escaneadas(doc):
    """Páginas que parecen escaneadas: casi sin texto y con imagen grande."""
    out = []
    for i, p in enumerate(doc):
        if tiene_texto(p):
            continue
        area = abs(p.rect)
        grande = any(abs(pymupdf.Rect(b["bbox"])) > 0.3 * area for b in p.get_image_info())
        if grande:
            out.append(i)
    return out


def ocr(doc, filas, idiomas="spa+eng", dpi=300, solo_sin_texto=True, progreso=None):
    """Reconoce el texto de páginas escaneadas y lo agrega como capa invisible debajo de la imagen:
    la página se ve igual, pero se puede buscar, seleccionar y copiar. Todo local (Tesseract integrado)."""
    td = tessdata_dir()
    fuente = fuente_obj("sans")
    hechas, palabras = 0, 0
    for k, i in enumerate(filas):
        if progreso:
            progreso(k, len(filas))
        page = doc[i]
        if solo_sin_texto and tiene_texto(page):
            continue
        rot = page.rotation
        if rot:
            page.set_rotation(0)
        try:
            tp = page.get_textpage_ocr(language=idiomas, dpi=dpi, full=True, tessdata=td)
            ws = page.get_text("words", textpage=tp)
            tw = pymupdf.TextWriter(page.rect)
            n = 0
            for w in ws:
                r = pymupdf.Rect(w[:4])
                txt = w[4]
                if not txt.strip() or r.is_empty:
                    continue
                largo = fuente.text_length(txt, fontsize=1)
                fs = min(r.height * 0.92, r.width / max(largo, 0.01))
                if fs < 1:
                    continue
                try:
                    tw.append((r.x0, r.y1 - r.height * 0.2), txt, font=fuente, fontsize=fs)
                    n += 1
                except Exception:
                    continue
            if n:
                tw.write_text(page, render_mode=3)
                hechas += 1
                palabras += n
        finally:
            if rot:
                page.set_rotation(rot)
    return hechas, palabras


# ---------------------------------------------------------------------------
# 4. Edición: anotaciones, texto, formularios y firma
# ---------------------------------------------------------------------------
COLORES_MARCADO = {"resaltar": (1.0, 0.85, 0.35), "subrayar": (0.18, 0.42, 0.78), "tachar": (0.76, 0.25, 0.18)}


def autor():
    try:
        return os.environ.get("USERNAME") or os.environ.get("USER") or "Olivia"
    except Exception:
        return "Olivia"


def marcar_texto(page, rect, tipo="resaltar", color=None):
    """Resalta / subraya / tacha las palabras dentro del rectángulo (coordenadas sin girar).
    Si no hay texto ahí (p. ej. un escaneado sin OCR), marca el rectángulo tal cual."""
    rect = pymupdf.Rect(rect)
    # como al seleccionar texto: toda palabra que el arrastre toque (aunque sea una raya fina)
    ws = []
    for w in page.get_text("words", sort=True):
        wr = pymupdf.Rect(w[:4])
        cruce = wr & rect
        if not cruce.is_empty and cruce.width > 0.25 * wr.width or (wr.contains(rect.tl) or wr.contains(rect.br)):
            ws.append(wr)
    quads = [r.quad for r in _unir_rects(ws)] if ws else [rect.quad]
    f = {"resaltar": page.add_highlight_annot, "subrayar": page.add_underline_annot,
         "tachar": page.add_strikeout_annot}[tipo]
    a = f(quads)
    a.set_colors(stroke=color or COLORES_MARCADO[tipo])
    a.set_info(title=autor())
    a.update()
    return a


def agregar_nota(page, punto, texto):
    a = page.add_text_annot(pymupdf.Point(punto), texto, icon="Comment")
    a.set_info(title=autor(), content=texto)
    a.set_colors(stroke=(0.62, 0.16, 0.23))
    a.update()
    return a


def agregar_comentario(page, rect, texto, tam=11, color="#1C191A", fondo="#FFF6D6"):
    a = page.add_freetext_annot(pymupdf.Rect(rect), texto, fontsize=tam, fontname="helv",
                                text_color=_rgb(color), fill_color=_rgb(fondo),
                                border_width=0.6, rotate=page.rotation)
    a.set_info(title=autor(), content=texto)
    a.update()
    return a


def agregar_trazo(page, trazos, color="#9E2A3A", ancho=2.0):
    a = page.add_ink_annot([[tuple(p) for p in t] for t in trazos])
    a.set_border(width=ancho)
    a.set_colors(stroke=_rgb(color))
    a.set_info(title=autor())
    a.update()
    return a


def agregar_recuadro(page, rect, color="#9E2A3A", ancho=1.5):
    a = page.add_rect_annot(pymupdf.Rect(rect))
    a.set_border(width=ancho)
    a.set_colors(stroke=_rgb(color))
    a.set_info(title=autor())
    a.update()
    return a


def anotacion_en(page, punto):
    p = pymupdf.Point(punto)
    for a in page.annots():
        if a.type[0] in (pymupdf.PDF_ANNOT_POPUP, pymupdf.PDF_ANNOT_WIDGET):
            continue
        if a.rect.contains(p) or (a.rect + (-4, -4, 4, 4)).contains(p):
            return a
    return None


def tramo_en(page, punto):
    """El trozo de texto (span) que está debajo del punto, para editarlo."""
    p = pymupdf.Point(punto)
    d = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)
    for b in d["blocks"]:
        for ln in b.get("lines", []):
            for sp in ln["spans"]:
                if pymupdf.Rect(sp["bbox"]).contains(p) and sp["text"].strip():
                    s = dict(sp)
                    s["dir"] = ln["dir"]
                    return s
    return None


def _fuente_parecida(span):
    n = (span.get("font") or "").lower()
    bold = bool(span.get("flags", 0) & 16) or "bold" in n or "black" in n
    serif = bool(span.get("flags", 0) & 4) or any(k in n for k in ("times", "serif", "roman", "georgia", "garamond", "mincho"))
    mono = bool(span.get("flags", 0) & 8) or "mono" in n or "courier" in n
    if mono:
        return "mono"
    if serif:
        return "serif-negrita" if bold else "serif"
    return "sans-negrita" if bold else "sans"


def editar_tramo(page, span, nuevo):
    """Cambia un trozo de texto: borra el original de verdad y escribe el nuevo en el mismo lugar,
    con tamaño y color parecidos. Pensado para correcciones cortas (una línea)."""
    r = pymupdf.Rect(span["bbox"])
    alto = r.height
    caja = pymupdf.Rect(r.x0, r.y0 + alto * 0.18, r.x1, r.y1 - alto * 0.18)
    page.add_redact_annot(caja)
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    if not nuevo:
        return None
    clave = _fuente_parecida(span)
    fuente = fuente_obj(clave)
    if any(not fuente.has_glyph(ord(c)) for c in nuevo if not c.isspace()):
        clave, fuente = "sans", fuente_obj("sans")
    c = span.get("color", 0)
    color = ((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255)
    tw = pymupdf.TextWriter(page.rect, color=color)
    tw.append(span["origin"], nuevo, font=fuente, fontsize=span["size"])
    dx, dy = span.get("dir", (1, 0))
    if abs(dx - 1) > 1e-3 or abs(dy) > 1e-3:
        import math
        ang = math.degrees(math.atan2(-dy, dx))
        tw.write_text(page, morph=(pymupdf.Point(span["origin"]), pymupdf.Matrix(-ang)))
    else:
        tw.write_text(page)
    return pymupdf.Rect(span["origin"][0], r.y0, span["origin"][0] + fuente.text_length(nuevo, span["size"]), r.y1)


def agregar_texto(page, rect, texto, tam=11, color="#1C191A", fuente="sans"):
    """Texto nuevo sobre la página (no es una nota: queda como parte de la página)."""
    clave = _clave_valida(fuente, texto)
    fname = _pon_fuente(page, clave)
    r = -1
    t = tam
    while r < 0 and t > 4:
        r = page.insert_textbox(pymupdf.Rect(rect), texto, fontname=fname, fontsize=t, color=_rgb(color),
                                rotate=page.rotation)
        t -= 0.5
    return r >= 0


TIPOS_CAMPO = {
    pymupdf.PDF_WIDGET_TYPE_TEXT: "texto", pymupdf.PDF_WIDGET_TYPE_CHECKBOX: "casilla",
    pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON: "opción", pymupdf.PDF_WIDGET_TYPE_COMBOBOX: "lista",
    pymupdf.PDF_WIDGET_TYPE_LISTBOX: "lista", pymupdf.PDF_WIDGET_TYPE_SIGNATURE: "firma",
    pymupdf.PDF_WIDGET_TYPE_BUTTON: "botón",
}


def _nombre_pdf(impreso):
    """Nombre de PDF tal como lo imprime MuPDF (con escapes \\ooo) → bytes."""
    t = impreso.lstrip("/")
    t = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), t)
    return t.encode("latin-1", "replace")


def _nombre_a_pdf(b):
    return "/" + "".join(chr(c) if 33 <= c <= 126 and chr(c) not in "#()<>[]{}/%" else f"#{c:02X}" for c in b)


def _legible(b):
    if b[:2] == b"\xfe\xff":
        try:
            return b[2:].decode("utf-16-be")
        except Exception:
            pass
    return b.decode("latin-1")


def _estado_on(doc, xref):
    """Nombre del estado «encendido» de una casilla u opción (el que no es Off), en bytes."""
    t, v = doc.xref_get_key(xref, "AP/N")
    if t == "xref":
        v = doc.xref_object(int(v.split()[0]))
    for m in re.finditer(r"/((?:\\[0-7]{3}|\\.|[^\s/<>\[\]()\\])+)", v or ""):
        b = _nombre_pdf(m.group(1))
        if b != b"Off":
            return b
    return b"Yes"


def _encendido(doc, xref):
    t, v = doc.xref_get_key(xref, "AS")
    return t == "name" and _nombre_pdf(v) != b"Off"


def campos(doc):
    """Todos los campos de formulario: [{pagina, xref, nombre, tipo, valor, opciones, …}]."""
    out = []
    for i, page in enumerate(doc):
        for w in page.widgets():
            tipo = TIPOS_CAMPO.get(w.field_type, "otro")
            if tipo in ("botón", "otro"):
                continue
            ops = []
            valor = w.field_value
            if tipo == "lista":
                ops = [c if isinstance(c, str) else c[0] for c in (w.choice_values or [])]
            elif tipo in ("casilla", "opción"):
                ops = [_legible(_estado_on(doc, w.xref))]
                valor = _encendido(doc, w.xref)
            out.append({"pagina": i, "xref": w.xref, "nombre": w.field_name or f"Campo {w.xref}",
                        "etiqueta": w.field_label or "", "tipo": tipo, "valor": valor,
                        "opciones": ops, "rect": pymupdf.Rect(w.rect), "solo_lectura": bool(w.field_flags & 1)})
    return out


def poner_valor(doc, pagina, xref, valor):
    page = doc[pagina]
    for w in page.widgets():
        if w.xref != xref:
            continue
        tipo = TIPOS_CAMPO.get(w.field_type)
        if tipo == "casilla":
            try:
                w.field_value = bool(valor)
                w.update()
            except Exception:
                pass
            if _encendido(doc, xref) != bool(valor):      # casillas raras: a mano
                nombre = _nombre_a_pdf(_estado_on(doc, xref)) if valor else "/Off"
                doc.xref_set_key(xref, "AS", nombre)
                doc.xref_set_key(xref, "V", nombre)
            return True
        if tipo == "opción":
            # se maneja el grupo completo a mano: así sirve también con nombres de estado raros
            grupo = [x for p in doc for x in p.widgets() if x.field_name == w.field_name
                     and TIPOS_CAMPO.get(x.field_type) == "opción"]
            elegido = _nombre_a_pdf(_estado_on(doc, xref)) if valor else "/Off"
            for x in grupo:
                if x.xref == xref:
                    doc.xref_set_key(x.xref, "AS", elegido)
                elif valor:
                    doc.xref_set_key(x.xref, "AS", "/Off")
                padre = doc.xref_get_key(x.xref, "Parent")
                if padre[0] == "xref":
                    doc.xref_set_key(int(padre[1].split()[0]), "V", elegido)
                else:
                    doc.xref_set_key(x.xref, "V", elegido)
            return True
        w.field_value = valor
        w.update()
        return True
    return False


def campo_en(page, punto):
    p = pymupdf.Point(punto)
    for w in page.widgets():
        if w.rect.contains(p):
            return w.xref
    return None


def aplanar_formulario(doc):
    """Convierte los campos en contenido fijo (ya no se pueden cambiar)."""
    try:
        doc.bake(annots=False, widgets=True)
        return True
    except Exception:
        return False


def firmar(page, rect, png):
    """Pone la firma (PNG con transparencia) en el rectángulo, conservando su proporción."""
    page.insert_image(pymupdf.Rect(rect), stream=png, keep_proportion=True, rotate=page.rotation, overlay=True)


def firma_escrita_png(nombre, clave="manuscrita", color="#1C2A6B", alto=220):
    """Firma escrita: el nombre con letra manuscrita, como PNG transparente."""
    f = fuente_obj(clave)
    fs = alto * 0.55
    ancho = f.text_length(nombre, fs) + fs
    d = pymupdf.open()
    pg = d.new_page(width=ancho, height=alto)
    tw = pymupdf.TextWriter(pg.rect, color=_rgb(color))
    tw.append((fs * 0.5, alto * 0.66), nombre, font=f, fontsize=fs)
    tw.write_text(pg)
    pix = pg.get_pixmap(dpi=144, alpha=True)
    return pix.tobytes("png")


def limpiar_fondo_firma(data, umbral=225):
    """Imagen de una firma (foto o escaneo): vuelve transparente el papel blanco."""
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            lum = (r * 299 + g * 587 + b * 114) // 1000
            if lum >= umbral:
                px[x, y] = (r, g, b, 0)
            elif lum > umbral - 40:
                px[x, y] = (r, g, b, int(a * (umbral - lum) / 40))
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 5. Seguridad
# ---------------------------------------------------------------------------
PERMISOS = {
    "imprimir": pymupdf.PDF_PERM_PRINT | pymupdf.PDF_PERM_PRINT_HQ,
    "copiar": pymupdf.PDF_PERM_COPY,
    "modificar": pymupdf.PDF_PERM_MODIFY | pymupdf.PDF_PERM_ASSEMBLE,
    "anotar": pymupdf.PDF_PERM_ANNOTATE | pymupdf.PDF_PERM_FORM,
}


def opciones_cifrado(seg):
    """seg = {"abrir": "...", "duenio": "...", "permisos": {"imprimir": True, ...}} → kwargs de guardado."""
    if not seg:
        return {}
    perm = pymupdf.PDF_PERM_ACCESSIBILITY
    for k, on in seg.get("permisos", {}).items():
        if on:
            perm |= PERMISOS[k]
    duenio = seg.get("duenio") or seg.get("abrir") or ""
    if not duenio:
        return {}
    return dict(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=seg.get("abrir") or "", owner_pw=duenio,
                permissions=perm)


def permisos_actuales(doc):
    p = doc.permissions
    return {k: bool(p & v) for k, v in PERMISOS.items()}


def quitar_metadatos(doc, autor_anotaciones=True, adjuntos=True, javascript=True, miniaturas=True):
    doc.scrub(attached_files=adjuntos, clean_pages=False, embedded_files=adjuntos, hidden_text=False,
              javascript=javascript, metadata=True, redactions=False, redact_images=0, remove_links=False,
              reset_fields=False, reset_responses=False, thumbnails=miniaturas, xml_metadata=True)
    doc.set_metadata({})
    try:
        doc.del_xml_metadata()
    except Exception:
        pass
    n = 0
    if autor_anotaciones:
        for page in doc:
            for a in page.annots():
                info = a.info
                if info.get("title") or info.get("subject"):
                    for k in ("T", "Subj"):
                        doc.xref_set_key(a.xref, k, "null")
                    pop = doc.xref_get_key(a.xref, "Popup")
                    if pop[0] == "xref":
                        doc.xref_set_key(int(pop[1].split()[0]), "T", "null")
                    n += 1
    return n


PATRONES = {
    "correos": (r"[\w.+-]+@[\w-]+\.[\w.-]+", "Correos electrónicos"),
    "cuentas": (r"\b(?:\d[ -]?){13,19}\b", "Tarjetas y cuentas largas"),
    "documentos": (r"\b\d{1,3}(?:[.\s]?\d{3}){2,3}\b|\b\d{6,12}\b", "Cédulas y números de documento"),
    "telefonos": (r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)\d{3}[\s.-]?\d{3,4}", "Teléfonos"),
}


def rect_de_texto(page, rect):
    """Ajusta un rectángulo a las letras completas que tiene adentro (para que no se escape media letra)."""
    rect = pymupdf.Rect(rect)
    caja = pymupdf.Rect()
    for b in page.get_text("rawdict")["blocks"]:
        for ln in b.get("lines", []):
            for sp in ln["spans"]:
                for ch in sp["chars"]:
                    cb = pymupdf.Rect(ch["bbox"])
                    c = pymupdf.Point((cb.x0 + cb.x1) / 2, (cb.y0 + cb.y1) / 2)
                    if rect.contains(c) and ch["c"].strip():
                        caja |= cb
    if caja.is_empty:
        return rect
    return (caja | rect) + (-0.5, -0.5, 0.5, 0.5)


def _lineas_con_letras(page):
    """Por bloque: (texto con las líneas unidas por un espacio, [rect de cada letra], [nº de línea de cada letra]).
    Así una frase partida en dos líneas también se encuentra."""
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        txt, rects, nlin = [], [], []
        for k, ln in enumerate(b.get("lines", [])):
            if txt and not txt[-1].isspace():
                txt.append(" ")
                rects.append(pymupdf.Rect())
                nlin.append(-1)
            for sp in ln["spans"]:
                for ch in sp["chars"]:
                    txt.append(ch["c"])
                    rects.append(pymupdf.Rect(ch["bbox"]))
                    nlin.append(k)
        if txt:
            out.append(("".join(txt), rects, nlin))
    return out


def _cajas(rects, nlin, i, j):
    """Una caja por cada línea que toca el hallazgo."""
    por_linea = {}
    for k in range(i, j):
        if nlin[k] >= 0 and not rects[k].is_empty:
            por_linea.setdefault(nlin[k], pymupdf.Rect())
            por_linea[nlin[k]] |= rects[k]
    return [r + (-0.3, -0.4, 0.3, 0.4) for _, r in sorted(por_linea.items())]


def buscar_sensibles(doc, terminos=(), patrones=(), filas=None):
    """Encuentra lo que se va a tachar: palabras o frases (sin importar mayúsculas) y patrones
    (correos, cédulas, teléfonos, cuentas). Devuelve [(página, rect, texto, motivo)].
    La caja sale de la posición real de cada letra, para que no se escape ninguna."""
    out = []
    filas = range(doc.page_count) if filas is None else filas
    for i in filas:
        page = doc[i]
        tomadas = []
        for linea, rects, nlin in _lineas_con_letras(page):
            baja = linea.casefold()
            hallazgos = []
            for t in terminos:
                t = re.sub(r"\s+", " ", t.strip())
                if not t:
                    continue
                k = baja.find(t.casefold())
                while k >= 0:
                    hallazgos.append((k, k + len(t), linea[k:k + len(t)], "texto buscado"))
                    k = baja.find(t.casefold(), k + 1)
            for clave in patrones:
                patron, nombre = PATRONES[clave]
                for m in re.finditer(patron, linea):
                    frag = m.group(0).strip()
                    ini = m.start() + (len(m.group(0)) - len(m.group(0).lstrip()))
                    if clave == "telefonos" and len(re.sub(r"\D", "", frag)) < 7:
                        continue
                    if clave in ("documentos", "telefonos") and linea[:ini].rstrip().endswith("$"):
                        continue          # es plata, no un documento
                    hallazgos.append((ini, ini + len(frag), frag, nombre))
            # si dos hallazgos se cruzan, gana el más largo (un teléfono completo antes que un pedazo)
            hallazgos.sort(key=lambda h: (-(h[1] - h[0]), h[0]))
            for ini, fin, frag, motivo in hallazgos:
                if any(not (fin <= a or ini >= b) and lr is rects for a, b, lr in tomadas):
                    continue
                tomadas.append((ini, fin, rects))
                for caja in _cajas(rects, nlin, ini, fin):
                    out.append((i, caja, frag, motivo))
    return out


def marcar_tachado(page, rect):
    a = page.add_redact_annot(pymupdf.Rect(rect), fill=(0, 0, 0))
    a.set_info(title="Olivia", content="Para tachar de verdad")
    a.update()
    return a


def tachados_pendientes(doc):
    return sum(1 for p in doc for a in p.annots() if a.type[0] == pymupdf.PDF_ANNOT_REDACT)


def aplicar_tachados(doc):
    """Borra de verdad lo que está debajo de cada marca: texto, partes de imágenes y dibujos.
    Devuelve (marcas aplicadas, comprobación: textos que siguen apareciendo — debe ser 0)."""
    rects = []
    n = 0
    for i, page in enumerate(doc):
        marcas = [pymupdf.Rect(a.rect) for a in page.annots() if a.type[0] == pymupdf.PDF_ANNOT_REDACT]
        if not marcas:
            continue
        n += len(marcas)
        rects += [(i, r) for r in marcas]
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS,
                              graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
                              text=pymupdf.PDF_REDACT_TEXT_REMOVE)
    # comprobación: ninguna letra con su centro dentro de una marca
    quedan = 0
    por_pag = {}
    for i, r in rects:
        por_pag.setdefault(i, []).append(r)
    for i, rs in por_pag.items():
        for b in doc[i].get_text("rawdict")["blocks"]:
            for ln in b.get("lines", []):
                for sp in ln["spans"]:
                    for ch in sp["chars"]:
                        cb = pymupdf.Rect(ch["bbox"])
                        c = pymupdf.Point((cb.x0 + cb.x1) / 2, (cb.y0 + cb.y1) / 2)
                        if ch["c"].strip() and any(r.contains(c) for r in rs):
                            quedan += 1
    return n, quedan


# ---------------------------------------------------------------------------
# 6. PDF/A-2b para archivo
# ---------------------------------------------------------------------------
_SUSTITUTOS = [  # (palabras en el nombre, fuente de MuPDF con las mismas medidas)
    (("courier", "mono", "consol"), {"": "cour", "b": "cobo", "i": "coit", "bi": "cobi"}),
    (("times", "roman", "serif", "georgia", "garamond", "cambria", "book"), {"": "tiro", "b": "tibo", "i": "tiit", "bi": "tibi"}),
    (("",), {"": "helv", "b": "hebo", "i": "heit", "bi": "hebi"}),
]
_SIMBOLOS = {"symbol": "symb", "zapfdingbats": "zadb", "dingbats": "zadb"}


def _sustituto(nombre):
    n = nombre.lower().split("+")[-1]
    for k, v in _SIMBOLOS.items():
        if k in n:
            return v, True
    estilo = ("b" if any(x in n for x in ("bold", "black", "heavy", "semibold", "demi")) else "") + \
             ("i" if any(x in n for x in ("italic", "oblique")) else "")
    for claves, mapa in _SUSTITUTOS:
        if any(c in n for c in claves):
            return mapa.get(estilo, mapa[""]), False
    return "helv", False


_WINANSI_EXTRA = {128: 0x20AC, 130: 0x201A, 131: 0x0192, 132: 0x201E, 133: 0x2026, 134: 0x2020, 135: 0x2021,
                  136: 0x02C6, 137: 0x2030, 138: 0x0160, 139: 0x2039, 140: 0x0152, 142: 0x017D, 145: 0x2018,
                  146: 0x2019, 147: 0x201C, 148: 0x201D, 149: 0x2022, 150: 0x2013, 151: 0x2014, 152: 0x02DC,
                  153: 0x2122, 154: 0x0161, 155: 0x203A, 156: 0x0153, 158: 0x017E, 159: 0x0178}


_ZADB_EXC = {0x48: 0x2605, 0x6C: 0x25CF, 0x6E: 0x25A0, 0x73: 0x25B2, 0x74: 0x25BC, 0x75: 0x25C6, 0x77: 0x25D7,
             0xA8: 0x2663, 0xA9: 0x2666, 0xAA: 0x2665, 0xAB: 0x2660}
_SYMB_MAY = "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ"
_SYMB_MIN = "αβχδεφγηιϕκλμνοπθρστυϖωξψζ"


def _unicode_simbolo(base, code):
    if base == "zadb":
        if code in _ZADB_EXC:
            return _ZADB_EXC[code]
        if 0x21 <= code <= 0x7E:
            return 0x2700 + code - 0x20
        if 0xA1 <= code <= 0xFE:
            return 0x2760 + code - 0xA0
        return code
    if 0x41 <= code <= 0x5A:
        return ord(_SYMB_MAY[code - 0x41])
    if 0x61 <= code <= 0x7A:
        return ord(_SYMB_MIN[code - 0x61])
    return code


def _mapa_codigos(doc, xref, simbolica, base_fuente):
    """código (32..255) → unicode, según la codificación del PDF (incluye /Differences)."""
    enc = doc.xref_get_key(xref, "Encoding")
    base, txt = "WinAnsiEncoding", ""
    if enc[0] == "name":
        base = enc[1].lstrip("/")
    elif enc[0] in ("xref", "dict"):
        txt = doc.xref_object(int(enc[1].split()[0])) if enc[0] == "xref" else enc[1]
        m = re.search(r"/BaseEncoding\s*/(\w+)", txt)
        if m:
            base = m.group(1)
    mapa = {}
    for code in range(32, 256):
        if simbolica and (enc[0] == "null" or not txt):
            mapa[code] = _unicode_simbolo(base_fuente, code)
        else:
            cod = "mac_roman" if base == "MacRomanEncoding" else "cp1252"
            try:
                mapa[code] = ord(bytes([code]).decode(cod))
            except Exception:
                mapa[code] = 0
    m = re.search(r"/Differences\s*\[(.*?)\]", txt, re.S)
    if m:
        code = 0
        for tok in re.findall(r"\d+|/[^\s/\[\]]+", m.group(1)):
            if tok.isdigit():
                code = int(tok)
                continue
            u = pymupdf.glyph_name_to_unicode(tok[1:])
            if 32 <= code <= 255:
                mapa[code] = 0 if u == 65533 else u
            code += 1
    return mapa, enc


def _incrustar_fuentes(doc):
    """Incrusta las fuentes que el PDF solo nombra (Helvetica, Arial, Times, ZapfDingbats…) usando fuentes
    libres con las mismas medidas. Devuelve (incrustadas, no resueltas)."""
    hechas, sin_resolver = 0, []
    for xref in range(1, doc.xref_length()):
        try:
            if doc.xref_get_key(xref, "Type")[1] != "/Font":
                continue
            sub = doc.xref_get_key(xref, "Subtype")[1]
        except Exception:
            continue
        if sub not in ("/Type1", "/TrueType", "/MMType1"):
            continue
        fd = doc.xref_get_key(xref, "FontDescriptor")
        if fd[0] == "xref":
            fdx = int(fd[1].split()[0])
            if any(doc.xref_get_key(fdx, k)[0] != "null" for k in ("FontFile", "FontFile2", "FontFile3")):
                continue
        nombre = doc.xref_get_key(xref, "BaseFont")[1].lstrip("/")
        base, simbolica = _sustituto(nombre)
        if sub == "/TrueType" and doc.xref_get_key(xref, "Encoding")[0] == "null" and not simbolica:
            sin_resolver.append(nombre)
            continue
        f = pymupdf.Font(base)
        mapa, enc = _mapa_codigos(doc, xref, simbolica, base)
        ff = doc.get_new_xref()
        doc.update_object(ff, "<< /Subtype /Type1C >>")
        doc.update_stream(ff, f.buffer)
        fc, lc = 32, 255
        anchos = []
        for code in range(fc, lc + 1):
            u = mapa.get(code, 0)
            anchos.append(round(f.glyph_advance(u) * 1000) if u and f.has_glyph(u) else 0)
        flags = 4 if simbolica else 32
        bb = f.bbox
        fdx = doc.get_new_xref()
        doc.update_object(fdx, (f"<< /Type /FontDescriptor /FontName /{base.upper()}{xref} /Flags {flags} "
                                f"/FontBBox [{bb.x0 * 1000:.0f} {bb.y0 * 1000:.0f} {bb.x1 * 1000:.0f} {bb.y1 * 1000:.0f}] "
                                f"/ItalicAngle 0 /Ascent {f.ascender * 1000:.0f} /Descent {f.descender * 1000:.0f} "
                                f"/CapHeight 700 /StemV 80 /FontFile3 {ff} 0 R >>"))
        doc.xref_set_key(xref, "Subtype", "/Type1")
        doc.xref_set_key(xref, "BaseFont", f"/{base.upper()}{xref}")
        doc.xref_set_key(xref, "FontDescriptor", f"{fdx} 0 R")
        doc.xref_set_key(xref, "FirstChar", str(fc))
        doc.xref_set_key(xref, "LastChar", str(lc))
        doc.xref_set_key(xref, "Widths", "[" + " ".join(map(str, anchos)) + "]")
        if simbolica:
            doc.xref_set_key(xref, "Encoding", "null")
        elif enc[0] == "null":
            doc.xref_set_key(xref, "Encoding", "/WinAnsiEncoding")
        hechas += 1
    return hechas, sin_resolver


def _icc_srgb():
    from PIL import ImageCms
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def _fecha_pdf(dt):
    return dt.strftime("D:%Y%m%d%H%M%S") + "-05'00'"


def _fecha_xmp(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S") + "-05:00"


def _xml(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _usa_cmyk(doc):
    for page in doc:
        for img in page.get_images(full=True):
            if img[5] in ("DeviceCMYK",):
                return True
    return False


def _cmyk_a_rgb(doc):
    n = 0
    hechos = set()
    for page in doc:
        for img in page.get_images(full=True):
            xref = img[0]
            if img[5] != "DeviceCMYK" or xref in hechos:
                continue
            try:
                pix = pymupdf.Pixmap(doc, xref)
                rgb = pymupdf.Pixmap(pymupdf.csRGB, pix)
                page.replace_image(xref, pixmap=rgb)
                hechos.add(xref)
                n += 1
            except Exception:
                pass
    return n


def _rasterizar_pagina(doc, i, dpi=200):
    """Último recurso para una página que no se puede volver PDF/A: imagen + texto invisible incrustado."""
    page = doc[i]
    rot = page.rotation
    page.set_rotation(0)
    palabras = page.get_text("words")
    pix = page.get_pixmap(dpi=dpi, alpha=False)
    rect = pymupdf.Rect(page.rect)
    page.set_rotation(rot)
    nuevo = pymupdf.open()
    np_ = nuevo.new_page(width=rect.width, height=rect.height)
    np_.insert_image(np_.rect, pixmap=pix)
    fuente = fuente_obj("sans")
    tw = pymupdf.TextWriter(np_.rect)
    for w in palabras:
        r = pymupdf.Rect(w[:4])
        if not w[4].strip() or r.is_empty:
            continue
        ll = fuente.text_length(w[4], 1)
        fs = min(r.height * 0.92, r.width / max(ll, 0.01))
        if fs >= 1:
            try:
                tw.append((r.x0, r.y1 - r.height * 0.2), w[4], font=fuente, fontsize=fs)
            except Exception:
                pass
    tw.write_text(np_, render_mode=3)
    np_.set_rotation(rot)
    doc.delete_page(i)
    doc.insert_pdf(nuevo, start_at=i)


def fuentes_sin_incrustar(doc):
    malas = set()
    for xref in range(1, doc.xref_length()):
        try:
            if doc.xref_get_key(xref, "Type")[1] != "/Font":
                continue
            sub = doc.xref_get_key(xref, "Subtype")[1]
            if sub == "/Type3":
                continue
            if sub == "/Type0":
                d = doc.xref_get_key(xref, "DescendantFonts")
                txt = d[1]
                if d[0] == "xref":          # puede ser una referencia a un arreglo
                    txt = doc.xref_object(int(d[1].split()[0]))
                m = re.search(r"(\d+) 0 R", txt)
                if not m:
                    continue
                desc = int(m.group(1))
                fd = doc.xref_get_key(desc, "FontDescriptor")
            else:
                fd = doc.xref_get_key(xref, "FontDescriptor")
            ok = False
            if fd[0] == "xref":
                fdx = int(fd[1].split()[0])
                ok = any(doc.xref_get_key(fdx, k)[0] != "null" for k in ("FontFile", "FontFile2", "FontFile3"))
            if not ok:
                malas.add(xref)
        except Exception:
            continue
    return malas


def _paginas_con_fuentes(doc, xrefs):
    out = set()
    for i, page in enumerate(doc):
        if any(f[0] in xrefs for f in page.get_fonts(full=True)):
            out.add(i)
    return sorted(out)


# ᓚᘏᗢ  papeles para guardar cien años · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
def a_pdfa(data, titulo="", autor_="", progreso=None):
    """Convierte a PDF/A-2b (archivo a largo plazo). Devuelve (bytes, informe, avisos)."""
    informe, avisos = [], []
    doc = pymupdf.open(stream=data, filetype="pdf")
    if doc.needs_pass:
        raise ValueError("El PDF tiene contraseña: quítasela antes de guardarlo como PDF/A.")
    paso = lambda t: progreso and progreso(t)  # noqa: E731
    paso("Quitando lo que PDF/A no admite…")
    doc.scrub(attached_files=True, clean_pages=False, embedded_files=True, hidden_text=False, javascript=True,
              metadata=False, redactions=False, redact_images=0, remove_links=False, reset_fields=False,
              reset_responses=False, thumbnails=False, xml_metadata=False)
    informe.append("Sin JavaScript ni archivos adjuntos.")
    # tachados pendientes: se aplican (PDF/A no debe esconder nada debajo)
    if tachados_pendientes(doc):
        aplicar_tachados(doc)
        informe.append("Se aplicaron los tachados que estaban marcados.")
    # anotaciones: con apariencia e imprimibles
    paso("Revisando anotaciones y formularios…")
    na = 0
    for page in doc:
        for a in page.annots():
            if a.type[0] in (pymupdf.PDF_ANNOT_POPUP,):
                continue
            try:
                a.set_flags((a.flags | pymupdf.PDF_ANNOT_IS_PRINT) & ~(pymupdf.PDF_ANNOT_IS_HIDDEN | pymupdf.PDF_ANNOT_IS_INVISIBLE | pymupdf.PDF_ANNOT_IS_NO_VIEW))
                if a.opacity is not None and a.opacity < 1 and a.type[0] not in (pymupdf.PDF_ANNOT_HIGHLIGHT,):
                    pass
                a.update()
                na += 1
            except Exception:
                pass
        for w in page.widgets():
            try:
                w.update()
            except Exception:
                pass
    cat = doc.pdf_catalog()
    af = doc.xref_get_key(cat, "AcroForm")
    if af[0] == "xref":
        doc.xref_set_key(int(af[1].split()[0]), "NeedAppearances", "null")
    elif af[0] == "dict":
        doc.xref_set_key(cat, "AcroForm/NeedAppearances", "null")
    if na:
        informe.append(f"{na} anotación{'es' if na != 1 else ''} con apariencia fija e imprimible.")
    # colores
    if _usa_cmyk(doc):
        n = _cmyk_a_rgb(doc)
        if n:
            informe.append(f"{n} imagen{'es' if n != 1 else ''} CMYK pasada{'s' if n != 1 else ''} a RGB.")
    # fuentes
    paso("Incrustando las fuentes…")
    n, sin = _incrustar_fuentes(doc)
    if n:
        informe.append(f"{n} fuente{'s' if n != 1 else ''} incrustada{'s' if n != 1 else ''} "
                       "(sustitutas libres con las mismas medidas).")
    malas = fuentes_sin_incrustar(doc)
    if malas:
        pags = _paginas_con_fuentes(doc, malas)
        for i in reversed(pags):
            paso(f"Fijando la página {i + 1} como imagen con texto…")
            _rasterizar_pagina(doc, i)
        if pags:
            avisos.append("Página" + ("s " if len(pags) > 1 else " ") + ", ".join(str(i + 1) for i in pags)
                          + ": tenían fuentes que no se pueden incrustar; quedaron como imagen con su texto "
                            "buscable debajo.")
        malas = fuentes_sin_incrustar(doc)
    # perfil de color y metadatos
    paso("Agregando perfil de color y metadatos de archivo…")
    icc = doc.get_new_xref()
    doc.update_object(icc, "<< /N 3 >>")
    doc.update_stream(icc, _icc_srgb())
    oi = doc.get_new_xref()
    doc.update_object(oi, f"<< /Type /OutputIntent /S /GTS_PDFA1 /OutputConditionIdentifier (sRGB IEC61966-2.1) "
                          f"/Info (sRGB IEC61966-2.1) /DestOutputProfile {icc} 0 R >>")
    doc.xref_set_key(cat, "OutputIntents", f"[{oi} 0 R]")
    ahora = datetime.datetime.now()
    meta = dict(doc.metadata or {})
    titulo = titulo or meta.get("title") or ""
    autor_ = autor_ or meta.get("author") or ""
    creada = meta.get("creationDate") or _fecha_pdf(ahora)
    try:
        dt_c = datetime.datetime.strptime(creada[2:16], "%Y%m%d%H%M%S")
    except Exception:
        dt_c = ahora
        creada = _fecha_pdf(ahora)
    nueva = {"title": titulo, "author": autor_, "subject": meta.get("subject") or "",
             "keywords": meta.get("keywords") or "", "creator": "Olivia — the empire",
             "producer": "Olivia " + "2.1 (PyMuPDF)", "creationDate": _fecha_pdf(dt_c), "modDate": _fecha_pdf(ahora),
             "trapped": ""}
    doc.set_metadata(nueva)
    xmp = f"""<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about="" xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/" xmlns:dc="http://purl.org/dc/elements/1.1/"
    xmlns:xmp="http://ns.adobe.com/xap/1.0/" xmlns:pdf="http://ns.adobe.com/pdf/1.3/">
   <pdfaid:part>2</pdfaid:part>
   <pdfaid:conformance>B</pdfaid:conformance>
   <dc:format>application/pdf</dc:format>
   {"<dc:title><rdf:Alt><rdf:li xml:lang='x-default'>" + _xml(titulo) + "</rdf:li></rdf:Alt></dc:title>" if titulo else ""}
   {"<dc:creator><rdf:Seq><rdf:li>" + _xml(autor_) + "</rdf:li></rdf:Seq></dc:creator>" if autor_ else ""}
   {"<dc:description><rdf:Alt><rdf:li xml:lang='x-default'>" + _xml(nueva['subject']) + "</rdf:li></rdf:Alt></dc:description>" if nueva['subject'] else ""}
   {"<pdf:Keywords>" + _xml(nueva['keywords']) + "</pdf:Keywords>" if nueva['keywords'] else ""}
   <xmp:CreatorTool>Olivia — the empire</xmp:CreatorTool>
   <xmp:CreateDate>{_fecha_xmp(dt_c)}</xmp:CreateDate>
   <xmp:ModifyDate>{_fecha_xmp(ahora)}</xmp:ModifyDate>
   <xmp:MetadataDate>{_fecha_xmp(ahora)}</xmp:MetadataDate>
   <pdf:Producer>Olivia 2.1 (PyMuPDF)</pdf:Producer>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""
    doc.set_xml_metadata(xmp)
    mx = doc.xref_get_key(cat, "Metadata")
    if mx[0] == "xref":
        mxx = int(mx[1].split()[0])
        # el XMP debe ir sin comprimir para que lo lean los validadores
        doc.update_stream(mxx, xmp.encode("utf-8"), compress=False)
    informe.append("Perfil de color sRGB y metadatos PDF/A-2b.")
    paso("Guardando…")
    out = doc.tobytes(garbage=3, deflate=True, use_objstms=0, encryption=pymupdf.PDF_ENCRYPT_NONE, expand=0)
    # comprobación final
    chk = pymupdf.open(stream=out, filetype="pdf")
    problemas = revisar_pdfa(chk)
    if problemas:
        avisos += problemas
    return out, informe, avisos


def revisar_pdfa(doc):
    """Revisión propia de los puntos clave de PDF/A-2b (no reemplaza a un validador oficial)."""
    p = []
    if doc.is_encrypted:
        p.append("Está cifrado.")
    cat = doc.pdf_catalog()
    if doc.xref_get_key(cat, "OutputIntents")[0] == "null":
        p.append("Falta el perfil de color.")
    xmp = doc.get_xml_metadata() or ""
    if "pdfaid:part" not in xmp:
        p.append("Faltan los metadatos PDF/A.")
    if fuentes_sin_incrustar(doc):
        p.append("Quedan fuentes sin incrustar.")
    for xref in range(1, doc.xref_length()):
        try:
            o = doc.xref_object(xref, compressed=True)
        except Exception:
            continue
        if "/JavaScript" in o or "/JS " in o:
            p.append("Queda JavaScript.")
            break
    if doc.embfile_count():
        p.append("Quedan archivos adjuntos.")
    return p
