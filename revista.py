# -*- coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#                 _________________
#        /\_/\   |  ___     ___    |      R E V I S T A   W E B
#       ( ◒.◒ )  | |   |   |   |   |      Olivia dobla tus páginas y las cuelga en internet
#        > ▾ <   | |___|   |___|   |
#       /▓▓▓▓▓\  |_________|_______|      escritorio · celular · versión ligera
#      (_▓▓_▓▓_)        ✿
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
Olivia 2.4 — exportar un PDF como revista web (sin interfaz).

Arma una carpeta lista para subir a cualquier servidor (o un solo .html):
  index.html                 la revista
  configuracion.js           lo que se puede cambiar después (título, colores, botones…)
  visor/revista.css, .js     el visor (paso de página, celular, búsqueda, compartir…)
  datos/paginas.js           tamaños, enlaces e índice de cada página
  datos/texto.js             el texto (para buscar, copiar y para Google); se carga después
  paginas/escritorio|movil|ligera/001.webp
  portada.jpg                imagen para cuando se comparte el enlace
  <documento>.pdf            si se permite descargar
  LEEME.txt e insertar.html  cómo subirla y cómo meterla en otra página

Todo se hace en el equipo. El visor no usa librerías ni servicios externos.
"""
import base64
import datetime
import html
import io
import json
import os
import re
import shutil
import sys
import unicodedata

import pymupdf
from PIL import Image

RECURSOS = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
VERSION_FORMATO = 1

# Lado largo de la página en píxeles y calidad WebP, por versión.
CALIDADES = {
    "alta":        {"escritorio": (2200, 84), "movil": (1500, 76), "ligera": (720, 58)},
    "equilibrada": {"escritorio": (1800, 80), "movil": (1280, 70), "ligera": (640, 52)},
    "liviana":     {"escritorio": (1400, 74), "movil": (1000, 62), "ligera": (520, 45)},
}
NOMBRES_CALIDAD = {"alta": "Alta", "equilibrada": "Equilibrada", "liviana": "Liviana"}
VERSIONES = ("escritorio", "movil", "ligera")
NOMBRES_VERSION = {"escritorio": "Escritorio", "movil": "Celular", "ligera": "Ligera (conexión lenta)"}
REDES = ("whatsapp", "facebook", "x", "linkedin", "telegram", "correo", "copiar")
BOTONES = ("compartir", "descargar", "imprimir", "buscar", "indice", "miniaturas", "pantalla_completa")

ACENTO = "#9E2A3A"     # cerezo profundo de Olivia


def opciones_base(titulo="Revista"):
    """Opciones por defecto (las mismas que muestra la ventana de Olivia)."""
    return {
        "titulo": titulo,
        "autor": "",
        "descripcion": "",
        "tema": "auto",            # auto · claro · oscuro
        "acento": ACENTO,
        "fondo": "",               # vacío = el del tema
        "modo": "auto",            # auto · una · doble
        "portada_sola": True,
        "pagina_inicial": 1,
        "calidad": "equilibrada",
        "versiones": {"escritorio": True, "movil": True, "ligera": True},
        "botones": {b: True for b in BOTONES},
        "redes": list(REDES),
        "url_publica": "",
        "credito": True,
        "salida": "carpeta",       # carpeta · archivo · ambas
        "texto": True,             # capa de texto (buscar, copiar, Google)
    }


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def nombre_carpeta(texto):
    """Nombre seguro para carpeta o URL: «Informe anual 2026» → «informe-anual-2026»."""
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-").lower()
    return (t or "revista")[:60]


def _nombre_pdf(texto):
    t = re.sub(r'[\\/:*?"<>|]+', " ", texto or "").strip() or "documento"
    return t[:80] + ".pdf"


def _r(v):
    return round(float(v), 4)


def _render(page, lado):
    """Dibuja la página con su lado largo en `lado` px (con anotaciones y giro)."""
    r = page.rect
    z = lado / max(r.width, r.height, 1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False, annots=True)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _webp(img, calidad):
    b = io.BytesIO()
    img.save(b, "WEBP", quality=calidad, method=4)
    return b.getvalue()


def _escalar(img, lado):
    w, h = img.size
    f = lado / max(w, h)
    if f >= 1:
        return img
    return img.resize((max(1, round(w * f)), max(1, round(h * f))), Image.LANCZOS)


def texto_pagina(page):
    """Palabras con su caja en fracciones de la página tal como se ve (con giro)."""
    r = page.rect
    W, H = r.width or 1, r.height or 1
    m = page.rotation_matrix
    out = []
    for w in page.get_text("words", sort=True):
        q = pymupdf.Rect(w[:4]) * m
        q.normalize()
        t = w[4].strip()
        if not t or q.width <= 0 or q.height <= 0:
            continue
        out.append([_r(q.x0 / W), _r(q.y0 / H), _r(q.width / W), _r(q.height / H), t])
    return out


def enlaces_pagina(page, n_paginas):
    r = page.rect
    W, H = r.width or 1, r.height or 1
    m = page.rotation_matrix
    out = []
    for ln in page.get_links():
        q = pymupdf.Rect(ln["from"]) * m
        q.normalize()
        caja = [_r(q.x0 / W), _r(q.y0 / H), _r(q.width / W), _r(q.height / H)]
        if ln.get("kind") == pymupdf.LINK_GOTO and 0 <= ln.get("page", -1) < n_paginas:
            out.append(caja + ["p", ln["page"] + 1])
        elif ln.get("kind") == pymupdf.LINK_URI and ln.get("uri"):
            uri = ln["uri"].strip()
            if re.match(r"^(https?:|mailto:|tel:)", uri, re.I):
                out.append(caja + ["u", uri])
    return out


def _versiones(opc):
    v = [k for k in VERSIONES if opc.get("versiones", {}).get(k)]
    return v or ["movil"]


# ---------------------------------------------------------------------------
# Estimar el peso antes de exportar
# ---------------------------------------------------------------------------
def estimar(pdf_bytes, opc, muestras=3, pdf_descarga=None):
    """Peso aproximado por versión (bytes), con unas pocas páginas de muestra."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        n = doc.page_count
        idx = sorted({0, n // 2, n - 1})[:muestras]
        cal = CALIDADES[opc.get("calidad", "equilibrada")]
        vers = _versiones(opc)
        suma = {v: 0 for v in vers}
        for i in idx:
            base = _render(doc[i], max(cal[v][0] for v in vers))
            for v in vers:
                suma[v] += len(_webp(_escalar(base, cal[v][0]), cal[v][1]))
        res = {v: int(suma[v] / len(idx) * n) for v in vers}
        res["otros"] = 120_000 + (len(pdf_descarga) if (pdf_descarga and opc["botones"].get("descargar")) else 0)
        res["paginas"] = n
        return res
    finally:
        doc.close()


# ---------------------------------------------------------------------------
# Visor
# ---------------------------------------------------------------------------
def _leer_visor(nombre):
    with open(os.path.join(RECURSOS, "assets", "revista", nombre), encoding="utf-8") as f:
        return f.read()


def configuracion_publica(opc, pdf_nombre, logo_nombre):
    """Lo que va en configuracion.js (se puede editar a mano después)."""
    return {
        "titulo": opc.get("titulo") or "Revista",
        "autor": opc.get("autor", ""),
        "descripcion": opc.get("descripcion", ""),
        "tema": opc.get("tema", "auto"),
        "acento": opc.get("acento") or ACENTO,
        "fondo": opc.get("fondo", ""),
        "modo": opc.get("modo", "auto"),
        "portada_sola": bool(opc.get("portada_sola", True)),
        "pagina_inicial": int(opc.get("pagina_inicial", 1) or 1),
        "botones": {b: bool(opc.get("botones", {}).get(b, True)) for b in BOTONES},
        "redes": [r for r in opc.get("redes", REDES) if r in REDES],
        "url_publica": opc.get("url_publica", ""),
        "pdf": pdf_nombre if opc.get("botones", {}).get("descargar") else None,
        "logo": logo_nombre,
        "credito": bool(opc.get("credito", True)),
    }


def _js_llamada(funcion, datos, sangria=None):
    txt = json.dumps(datos, ensure_ascii=False, indent=sangria, separators=None if sangria else (",", ":"))
    txt = txt.replace("</", "<\\/")   # que nunca cierre un <script>
    return f"{funcion}({txt});\n"


_CABECERA_CONFIG = """/*  ᓚᘏᗢ  Configuración de la revista (Olivia 2.4)
    Puedes cambiar estos valores con el Bloc de notas y volver a subir solo este archivo.
    - tema: "auto" (según el equipo de quien la ve), "claro" u "oscuro"
    - acento y fondo: colores en formato #RRGGBB (fondo vacío = el del tema)
    - modo: "auto", "una" (una página) o "doble" (revista abierta, solo en pantallas anchas)
    - botones: true para mostrar, false para ocultar
    - redes: dónde se puede compartir (whatsapp, facebook, x, linkedin, telegram, correo, copiar)
    - url_publica: la dirección donde quedó la revista (para compartir y para la vista previa del enlace)
    Hecha con Olivia · MIGUEL CODE · the empire */
"""


def _html(cfg, meta, paginas_info, texto_plano, archivo_unico=False, incrustado=None):
    """index.html. En archivo único, todo va adentro."""
    t = html.escape(cfg["titulo"])
    d = html.escape(cfg["descripcion"] or f"{cfg['titulo']} · revista digital")
    url = cfg.get("url_publica", "").strip()
    og_img = (url.rstrip("/") + "/portada.jpg") if url else "portada.jpg"
    acento = html.escape(cfg["acento"])
    if archivo_unico:
        cabeza_css = "<style>\n" + _leer_visor("revista.css") + "\n</style>"
        scripts = ("<script>\n" + _leer_visor("revista.js") + "\n</script>\n<script>\n" + incrustado + "</script>")
    else:
        cabeza_css = '<link rel="stylesheet" href="visor/revista.css">'
        scripts = ('<script src="visor/revista.js"></script>\n'
                   '<script src="configuracion.js"></script>\n'
                   '<script src="datos/paginas.js"></script>')
    sin_js = "\n".join(
        f'<section><h2>Página {i}</h2><p>{html.escape(tx)}</p></section>'
        for i, tx in enumerate(texto_plano, 1) if tx.strip())
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t}</title>
<meta name="description" content="{d}">
<meta name="theme-color" content="{acento}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect x='5' y='3' width='22' height='26' rx='3' fill='{acento.replace("#", "%23")}'/%3E%3Cpath d='M16 5v22' stroke='%23fff' stroke-opacity='.5'/%3E%3C/svg%3E">
<meta name="generator" content="Olivia {meta['version_olivia']} · the empire">
<meta property="og:type" content="article">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{html.escape(og_img)}">
{f'<meta property="og:url" content="{html.escape(url)}">' if url else ''}
<meta name="twitter:card" content="summary_large_image">
{cabeza_css}
</head>
<!--
        /\\_/\\      {t}
       ( ◒.◒ )     revista hecha con Olivia
        > ▾ <      ᓚᘏᗢ MIGUEL CODE · Miguel Ángel Rincón León · @mianrile · the empire
-->
<body>
<div id="revista" class="cargando" aria-live="polite">
  <div class="carga"><span class="carga-gata">ᓚᘏᗢ</span><span class="carga-texto">Abriendo la revista…</span></div>
</div>
<noscript><div class="sin-js"><h1>{t}</h1>
<p>Para ver la revista activa JavaScript en tu navegador.</p>
{sin_js}
</div></noscript>
{scripts}
</body>
</html>
"""


def _portada(img):
    """Imagen 1200×630 para la vista previa del enlace (portada sobre fondo)."""
    lienzo = Image.new("RGB", (1200, 630), (244, 239, 231))
    p = img.copy()
    p.thumbnail((560, 590), Image.LANCZOS)
    lienzo.paste(p, ((1200 - p.width) // 2, (630 - p.height) // 2))
    b = io.BytesIO()
    lienzo.save(b, "JPEG", quality=86)
    return b.getvalue()


def _limpiar_carpeta(dest):
    for sub in ("paginas", "datos", "visor"):
        p = os.path.join(dest, sub)
        if os.path.isdir(p):
            shutil.rmtree(p)


# ---------------------------------------------------------------------------
# Exportar
# ---------------------------------------------------------------------------
def exportar(pdf_bytes, carpeta_padre, nombre, opc, progreso=None, pdf_descarga=None,
             nombre_pdf=None, logo=None, version_olivia="2.4"):
    """Exporta la revista. Devuelve un dict con rutas, pesos y avisos.

    pdf_bytes     el documento a mostrar (tal como está en Olivia)
    carpeta_padre dónde crear la carpeta / el archivo
    nombre        nombre de la carpeta (y del .html único)
    pdf_descarga  bytes del PDF que se ofrece para descargar (si el botón está activo)
    logo          ruta de una imagen (PNG / JPG / SVG / WEBP) o None
    """
    prog = progreso or (lambda *_: None)
    opc = {**opciones_base(), **(opc or {})}
    salida = opc.get("salida", "carpeta")
    vers = _versiones(opc)
    cal = CALIDADES.get(opc.get("calidad"), CALIDADES["equilibrada"])
    lado_max = max(cal[v][0] for v in vers)
    slug = nombre_carpeta(nombre)
    dest = os.path.join(carpeta_padre, slug)
    hacer_carpeta = salida in ("carpeta", "ambas")
    hacer_unico = salida in ("archivo", "ambas")

    if hacer_carpeta:
        os.makedirs(dest, exist_ok=True)
        _limpiar_carpeta(dest)
        for v in vers:
            os.makedirs(os.path.join(dest, "paginas", v), exist_ok=True)
        os.makedirs(os.path.join(dest, "datos"), exist_ok=True)
        os.makedirs(os.path.join(dest, "visor"), exist_ok=True)

    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    n = doc.page_count
    if n == 0:
        raise ValueError("El documento no tiene páginas.")
    pesos = {v: 0 for v in vers}
    unico = {v: [] for v in vers} if hacer_unico else None
    paginas_info, textos, texto_plano = [], [], []
    portada = None
    try:
        for i in range(n):
            prog(f"Preparando la página {i + 1} de {n}…")
            page = doc[i]
            base = _render(page, lado_max)
            if i == 0:
                portada = _portada(base)
            for v in vers:
                lado, q = cal[v]
                data = _webp(_escalar(base, lado), q)
                pesos[v] += len(data)
                if hacer_carpeta:
                    with open(os.path.join(dest, "paginas", v, f"{i + 1:03d}.webp"), "wb") as f:
                        f.write(data)
                if hacer_unico:
                    unico[v].append("data:image/webp;base64," + base64.b64encode(data).decode())
            r = page.rect
            paginas_info.append({"w": _r(r.width), "h": _r(r.height), "e": enlaces_pagina(page, n)})
            pal = texto_pagina(page) if opc.get("texto", True) else []
            textos.append(pal)
            texto_plano.append(" ".join(p[4] for p in pal))
        indice = [[lvl, tit, pg] for lvl, tit, pg in doc.get_toc(simple=True) if 1 <= pg <= n]
    finally:
        doc.close()

    prog("Armando el visor…")
    pdf_nombre = None
    if opc["botones"].get("descargar") and pdf_descarga:
        pdf_nombre = _nombre_pdf(nombre_pdf or opc.get("titulo"))
    else:
        opc["botones"]["descargar"] = False
    logo_nombre, logo_bytes = None, None
    if logo and os.path.isfile(logo):
        ext = os.path.splitext(logo)[1].lower()
        if ext in (".png", ".jpg", ".jpeg", ".svg", ".webp"):
            logo_nombre = "logo" + (".jpg" if ext == ".jpeg" else ext)
            with open(logo, "rb") as f:
                logo_bytes = f.read()
    cfg = configuracion_publica(opc, pdf_nombre, logo_nombre)
    meta = {"version_olivia": version_olivia}
    datos = {
        "formato": "olivia-revista", "version": VERSION_FORMATO,
        "generador": f"Olivia {version_olivia}", "fecha": datetime.date.today().isoformat(),
        "versiones": {v: {"carpeta": f"paginas/{v}", "lado": cal[v][0]} for v in vers},
        "paginas": paginas_info, "indice": indice,
        "texto": "datos/texto.js" if opc.get("texto", True) else None,
    }
    res = {"carpeta": None, "index": None, "unico": None, "pesos": pesos, "paginas": n,
           "versiones": vers, "slug": slug, "avisos": []}

    if hacer_carpeta:
        visor = os.path.join(dest, "visor")
        with open(os.path.join(visor, "revista.css"), "w", encoding="utf-8") as f:
            f.write(_leer_visor("revista.css"))
        with open(os.path.join(visor, "revista.js"), "w", encoding="utf-8") as f:
            f.write(_leer_visor("revista.js"))
        with open(os.path.join(dest, "configuracion.js"), "w", encoding="utf-8") as f:
            f.write(_CABECERA_CONFIG + _js_llamada("OliviaConfig", cfg, sangria=2))
        with open(os.path.join(dest, "datos", "paginas.js"), "w", encoding="utf-8") as f:
            f.write(_js_llamada("OliviaPaginas", datos))
        if opc.get("texto", True):
            with open(os.path.join(dest, "datos", "texto.js"), "w", encoding="utf-8") as f:
                f.write(_js_llamada("OliviaTexto", textos))
        with open(os.path.join(dest, "portada.jpg"), "wb") as f:
            f.write(portada)
        if pdf_nombre:
            with open(os.path.join(dest, pdf_nombre), "wb") as f:
                f.write(pdf_descarga)
        if logo_bytes:
            with open(os.path.join(dest, logo_nombre), "wb") as f:
                f.write(logo_bytes)
        index = os.path.join(dest, "index.html")
        with open(index, "w", encoding="utf-8") as f:
            f.write(_html(cfg, meta, paginas_info, texto_plano))
        with open(os.path.join(dest, "insertar.html"), "w", encoding="utf-8") as f:
            f.write(codigo_insertar_html(cfg))
        with open(os.path.join(dest, "LEEME.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
            f.write(leeme(cfg, slug, vers, pesos))
        res["carpeta"], res["index"] = dest, index

    if hacer_unico:
        prog("Juntando todo en un solo archivo…")
        cfg_u = dict(cfg)
        if logo_bytes:
            mime = {".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml",
                    ".webp": "image/webp"}[os.path.splitext(logo_nombre)[1]]
            cfg_u["logo"] = f"data:{mime};base64," + base64.b64encode(logo_bytes).decode()
        if pdf_nombre:
            cfg_u["pdf"] = pdf_nombre
            cfg_u["pdf_datos"] = base64.b64encode(pdf_descarga).decode()
        d_u = dict(datos)
        d_u["versiones"] = {v: {"lado": cal[v][0], "datos": unico[v]} for v in vers}
        d_u["texto"] = None
        incrustado = (_js_llamada("OliviaConfig", cfg_u) + _js_llamada("OliviaTexto", textos)
                      + _js_llamada("OliviaPaginas", d_u))
        nombre_unico = f"{slug}.html" if not hacer_carpeta else f"{slug} (un solo archivo).html"
        ruta_u = os.path.join(dest if hacer_carpeta else carpeta_padre, nombre_unico)
        with open(ruta_u, "w", encoding="utf-8") as f:
            f.write(_html(cfg, meta, paginas_info, texto_plano, archivo_unico=True, incrustado=incrustado))
        res["unico"] = ruta_u
        if os.path.getsize(ruta_u) > 60 * 1024 * 1024:
            res["avisos"].append("El archivo único pesa más de 60 MB: algunos navegadores de celular "
                                 "pueden tardar o no abrirlo. Para internet usa la carpeta.")
    return res


def codigo_insertar(cfg, url=None):
    u = (url or cfg.get("url_publica") or "https://tusitio.com/revista/").strip()
    t = html.escape(cfg.get("titulo") or "Revista")
    return (f'<iframe src="{html.escape(u)}" title="{t}" loading="lazy" '
            f'style="width:100%;aspect-ratio:4/3;min-height:480px;border:0;border-radius:12px" '
            f'allow="fullscreen; clipboard-write; web-share" allowfullscreen></iframe>')


def codigo_insertar_html(cfg):
    cod = codigo_insertar(cfg)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Insertar la revista</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 20px;color:#1C191A;background:#F4EFE7}}
pre{{white-space:pre-wrap;background:#fff;border:1px solid #D3C8BB;border-radius:10px;padding:16px}}h1{{color:#9E2A3A}}</style></head>
<body><h1>ᓚᘏᗢ Insertar «{html.escape(cfg.get('titulo') or 'Revista')}» en otra página</h1>
<ol><li>Sube la carpeta completa a tu servidor (por ejemplo a <code>tusitio.com/revista/</code>).</li>
<li>Copia este código y pégalo en la página donde quieres que aparezca. Cambia la dirección por la tuya.</li></ol>
<pre>{html.escape(cod)}</pre>
<p>La revista se adapta sola al tamaño del espacio: en celular muestra una página por vez y en pantallas anchas la revista abierta.</p>
</body></html>
"""


def leeme(cfg, slug, vers, pesos):
    def mb(b):
        return f"{b / 1048576:.1f} MB"
    lineas = [
        f"ᓚᘏᗢ  {cfg['titulo']} · revista web hecha con Olivia",
        "",
        "CÓMO PUBLICARLA",
        f"1. Sube la carpeta «{slug}» completa a tu servidor (FTP, el administrador de archivos del hosting, etc.).",
        f"   Quedará en una dirección como https://tusitio.com/{slug}/",
        "2. Abre esa dirección: la revista arranca sola. No necesita base de datos ni nada instalado.",
        "3. Para meterla dentro de otra página, abre «insertar.html» y copia el código.",
        "",
        "TAMBIÉN FUNCIONA SIN INTERNET: abre index.html con doble clic.",
        "",
        "VERSIONES QUE TRAE (el visor elige sola según la pantalla y la conexión)",
    ]
    for v in vers:
        lineas.append(f"  · {NOMBRES_VERSION[v]}: {mb(pesos[v])}")
    lineas += [
        "Quien la ve puede cambiar la calidad en el botón de ajustes (⚙).",
        "",
        "CAMBIAR COSAS DESPUÉS",
        "Abre «configuracion.js» con el Bloc de notas: título, colores, tema claro u oscuro, qué botones",
        "se muestran (compartir, descargar, imprimir…), dónde se puede compartir y la dirección pública.",
        "Guarda y vuelve a subir solo ese archivo. Para cambiar las páginas, exporta de nuevo desde Olivia.",
        "",
        "CONSEJO: escribe en «url_publica» la dirección donde quedó la revista. Así, al compartir el enlace",
        "en WhatsApp o redes, sale la portada como vista previa.",
        "",
        "Hecha con Olivia · MIGUEL CODE (Miguel Ángel Rincón León · @mianrile) · the empire",
    ]
    return "\n".join(lineas) + "\n"
