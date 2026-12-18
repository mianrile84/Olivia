# -*- coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           ✿                  ___       E S C A N E R
#              .-.  .-.       |   |      lo que pones en el vidrio, Olivia lo trae
#             (   )(   )   ___|___|___
#          .-. '-'  '-' .-.  (◒  ◒)      (vigila que no levantes la tapa)
#         (   )  .---. (   )  ) ▾ (
#          '-'  (     ) '-'  (▓▓▓▓▓)     MIGUEL CODE
#                '---'                   Miguel Ángel Rincón León · @mianrile · 2026
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
Olivia 2.3 — escanear (sin interfaz).

Habla con el escáner por WIA, la forma estándar de Windows. Los controladores de Canon (por ejemplo la
PIXMA G2160) instalan su controlador WIA, así que no hace falta nada más. Cada escaneo corre en un
PowerShell aparte (como la conversión de Word), para que un escáner trabado nunca congele a Olivia.

Para probar sin escáner: variable de entorno OLIVIA_ESCANER_PRUEBA=1 (o la ruta de un PDF que haga de
«papel» sobre el vidrio). Aparece un «Escáner de prueba» que se comporta como uno real.
"""
import io
import os
import subprocess
import sys
import tempfile
import threading
import time

from PIL import Image, ImageEnhance, ImageOps

MM_POR_PULGADA = 25.4
VIDRIO_CARTA_MM = (216.0, 297.0)   # la G2160 tiene vidrio A4 / carta

TAMANOS = [  # nombre, (ancho, alto) en mm o None = todo el vidrio
    ("Todo el vidrio", None),
    ("Carta (21,6 × 27,9 cm)", (215.9, 279.4)),
    ("A4 (21 × 29,7 cm)", (210.0, 297.0)),
    ("Oficio (21,6 × 33 cm)", (215.9, 330.2)),
    ("Media carta (14 × 21,6 cm)", (139.7, 215.9)),
    ("A5 (14,8 × 21 cm)", (148.0, 210.0)),
    ("Foto 10 × 15 cm", (101.6, 152.4)),
    ("Foto 13 × 18 cm", (127.0, 177.8)),
    ("Cédula / tarjeta (8,6 × 5,4 cm)", (85.6, 54.0)),
]
RESOLUCIONES = [75, 150, 200, 300, 600, 1200]
MODOS = [("Color", "color"), ("Escala de grises", "gris"), ("Blanco y negro (texto)", "bn")]

_ERRORES = {
    0x80210001: "El escáner tuvo un error general. Apágalo, préndelo y vuelve a intentar.",
    0x80210002: "Hay un atasco de papel.",
    0x80210003: "No hay papel en el alimentador.",
    0x80210005: "El escáner está apagado o desconectado.",
    0x80210006: "El escáner está ocupado (¿otro programa lo está usando?). Ciérralo e intenta de nuevo.",
    0x80210007: "El escáner se está calentando. Espera unos segundos e intenta de nuevo.",
    0x80210008: "El escáner pide atención: revisa la pantalla o las luces de la impresora.",
    0x8021000A: "Se perdió la conexión con el escáner. Revisa el cable USB o el Wi-Fi.",
    0x80210015: "No se encontró ningún escáner conectado.",
    0x80210016: "La tapa del escáner está abierta.",
    0x80210017: "La lámpara del escáner está apagada.",
    0x80210064: "Se canceló el escaneo.",
}


class ErrorEscaner(Exception):
    pass


def es_prueba():
    return bool(os.environ.get("OLIVIA_ESCANER_PRUEBA"))


def disponible():
    return sys.platform.startswith("win") or es_prueba()


# ---------------------------------------------------------------------------
# PowerShell + WIA
# ---------------------------------------------------------------------------
_PS_COMUN = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
function GetP($obj, $id) { foreach ($p in $obj.Properties) { if ($p.PropertyID -eq $id) { return $p } }; return $null }
function SetP($obj, $id, $val) {
  $p = GetP $obj $id
  if ($p -eq $null) { return $false }
  try { $p.Value = $val; return $true } catch { return $false }
}
function Falla($e) {
  $h = $e.Exception.HResult
  if ($e.Exception.InnerException) { $h = $e.Exception.InnerException.HResult }
  Write-Output ("ERR`t" + ('{0:X8}' -f $h) + "`t" + $e.Exception.Message)
}
"""

_PS_LISTAR = _PS_COMUN + r"""
try {
  $dm = New-Object -ComObject WIA.DeviceManager
  foreach ($d in $dm.DeviceInfos) {
    if ($d.Type -eq 1) {
      $n = ''; try { $n = $d.Properties.Item('Name').Value } catch {}
      $f = ''; try { $f = $d.Properties.Item('Manufacturer').Value } catch {}
      Write-Output ("DEV`t" + $d.DeviceID + "`t" + $n + "`t" + $f)
    }
  }
  Write-Output "FIN"
} catch { Falla $_ }
"""

_PS_ESCANEAR = _PS_COMUN + r"""
try {
  $dm = New-Object -ComObject WIA.DeviceManager
  $info = $null
  foreach ($d in $dm.DeviceInfos) { if ($d.Type -eq 1 -and $d.DeviceID -eq $env:OLV_ID) { $info = $d } }
  if ($info -eq $null) { foreach ($d in $dm.DeviceInfos) { if ($d.Type -eq 1) { $info = $d; break } } }
  if ($info -eq $null) { Write-Output "ERR`t80210015`tsin escaner"; exit }
  $dev = $info.Connect()
  $item = $dev.Items.Item(1)
  $dpi = [int]$env:OLV_DPI
  [void](SetP $item 6146 ([int]$env:OLV_INTENT))
  [void](SetP $item 4103 ([int]$env:OLV_DATATYPE))
  [void](SetP $item 6147 $dpi)
  [void](SetP $item 6148 $dpi)
  # area: posicion y tamano en pixeles a esta resolucion, sin pasarse del vidrio
  $px = GetP $item 6151; $py = GetP $item 6152
  $maxw = 0; $maxh = 0
  if ($px -ne $null) { try { $maxw = [int]$px.SubTypeMax } catch { $maxw = [int]$px.Value } }
  if ($py -ne $null) { try { $maxh = [int]$py.SubTypeMax } catch { $maxh = [int]$py.Value } }
  $bw = GetP $dev 3074; $bh = GetP $dev 3075
  if ($bw -ne $null -and $bh -ne $null) { Write-Output ("BED`t" + $bw.Value + "`t" + $bh.Value) }
  $x = [int]([double]$env:OLV_X * $dpi / 25.4); $y = [int]([double]$env:OLV_Y * $dpi / 25.4)
  $w = [int]([double]$env:OLV_W * $dpi / 25.4); $h = [int]([double]$env:OLV_H * $dpi / 25.4)
  if ($maxw -gt 0) { if ($x -gt $maxw - 16) { $x = 0 }; if ($x + $w -gt $maxw -or $w -le 0) { $w = $maxw - $x } }
  if ($maxh -gt 0) { if ($y -gt $maxh - 16) { $y = 0 }; if ($y + $h -gt $maxh -or $h -le 0) { $h = $maxh - $y } }
  [void](SetP $item 6149 $x)
  [void](SetP $item 6150 $y)
  [void](SetP $item 6151 $w)
  [void](SetP $item 6152 $h)
  foreach ($par in @(@(6154, [int]$env:OLV_BRILLO), @(6155, [int]$env:OLV_CONTRASTE))) {
    $p = GetP $item $par[0]
    if ($p -ne $null -and $par[1] -ne 0) {
      try {
        $min = [int]$p.SubTypeMin; $max = [int]$p.SubTypeMax
        $v = [int](($min + $max) / 2 + $par[1] * ($max - $min) / 200)
        $p.Value = $v
      } catch {}
    }
  }
  Write-Output ("AREA`t" + $x + "`t" + $y + "`t" + $w + "`t" + $h + "`t" + $maxw + "`t" + $maxh)
  $bmp = '{B96B3CAB-0728-11D3-9D7B-0000F81EF32E}'
  $img = $null
  if ($env:OLV_PROGRESO -eq '1') {
    try { $cd = New-Object -ComObject WIA.CommonDialog; $img = $cd.ShowTransfer($item, $bmp, $true) } catch {
      if ($_.Exception.HResult -eq -2145320860) { throw }
      $img = $null
    }
  }
  if ($img -eq $null) { $img = $item.Transfer($bmp) }
  if (Test-Path $env:OLV_SALIDA) { Remove-Item $env:OLV_SALIDA -Force }
  $img.SaveFile($env:OLV_SALIDA)
  Write-Output ("OK`t" + $img.Width + "`t" + $img.Height + "`t" + $img.HorizontalResolution)
} catch { Falla $_ }
"""

_PS_DIALOGO = _PS_COMUN + r"""
try {
  $cd = New-Object -ComObject WIA.CommonDialog
  $img = $cd.ShowAcquireImage(1, 0, 131072, '{B96B3CAB-0728-11D3-9D7B-0000F81EF32E}', $false, $true, $false)
  if ($img -eq $null) { Write-Output "CANCELADO"; exit }
  if (Test-Path $env:OLV_SALIDA) { Remove-Item $env:OLV_SALIDA -Force }
  $img.SaveFile($env:OLV_SALIDA)
  Write-Output ("OK`t" + $img.Width + "`t" + $img.Height + "`t" + $img.HorizontalResolution)
} catch { Falla $_ }
"""


def _powershell(script, env_extra, timeout=300):
    env = dict(os.environ)
    env.update({k: str(v) for k, v in env_extra.items()})
    kw = {"creationflags": 0x08000000} if sys.platform.startswith("win") else {}
    try:
        import base64
        codificado = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass",
                            "-EncodedCommand", codificado], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           stdin=subprocess.DEVNULL, timeout=timeout, **kw)
    except FileNotFoundError:
        raise ErrorEscaner("Windows no dejó abrir PowerShell, que Olivia usa para hablar con el escáner.")
    except subprocess.TimeoutExpired:
        raise ErrorEscaner("El escáner no respondió a tiempo. Revisa que esté prendido y conectado.")
    lineas = p.stdout.decode("utf-8", "ignore").splitlines()
    return [l.strip("\ufeff").rstrip("\r") for l in lineas if l.strip()], p.stderr.decode("utf-8", "ignore")


def _error(linea):
    partes = linea.split("\t")
    try:
        h = int(partes[1], 16)
    except Exception:
        h = 0
    if h in _ERRORES:
        return ErrorEscaner(_ERRORES[h])
    det = partes[2] if len(partes) > 2 else ""
    return ErrorEscaner(f"El escáner respondió con un error ({partes[1] if len(partes) > 1 else '?'}). {det}".strip())


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
class Escaner:
    def __init__(self, id_, nombre, fabricante=""):
        self.id, self.nombre, self.fabricante = id_, nombre, fabricante

    def __repr__(self):
        return f"Escaner({self.nombre!r})"


def listar():
    if es_prueba():
        return [Escaner("prueba", "Escáner de prueba (como una Canon G2160)", "Olivia")]
    if not sys.platform.startswith("win"):
        return []
    lineas, err = _powershell(_PS_LISTAR, {}, timeout=60)
    out = []
    for l in lineas:
        if l.startswith("DEV\t"):
            p = l.split("\t") + ["", "", ""]
            out.append(Escaner(p[1], p[2] or "Escáner", p[3]))
        elif l.startswith("ERR"):
            raise _error(l)
    return out


# ᓚᘏᗢ  pon la hoja boca abajo · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
def escanear(escaner_id, dpi=300, modo="color", area_mm=None, brillo=0, contraste=0, progreso_windows=True):
    """Escanea una vez. area_mm = (x, y, ancho, alto) desde la esquina del vidrio, o None = todo.
    Devuelve (imagen PIL, info dict). La imagen ya viene en el modo pedido."""
    if es_prueba():
        img = _escanear_prueba(dpi, modo, area_mm, brillo, contraste)
        return img, {"dpi": dpi}
    if not sys.platform.startswith("win"):
        raise ErrorEscaner("Escanear necesita Windows.")
    x, y, w, h = area_mm if area_mm else (0, 0, 0, 0)
    fd, salida = tempfile.mkstemp(prefix="olivia_scan_", suffix=".bmp")
    os.close(fd)
    os.remove(salida)
    try:
        lineas, err = _powershell(_PS_ESCANEAR, {
            "OLV_ID": escaner_id or "", "OLV_DPI": int(dpi), "OLV_INTENT": 1 if modo == "color" else 2,
            "OLV_DATATYPE": 3 if modo == "color" else 2, "OLV_X": x, "OLV_Y": y, "OLV_W": w, "OLV_H": h,
            "OLV_BRILLO": int(brillo), "OLV_CONTRASTE": int(contraste),
            "OLV_PROGRESO": 1 if progreso_windows else 0, "OLV_SALIDA": salida})
        info = {"dpi": dpi}
        for l in lineas:
            if l.startswith("ERR"):
                raise _error(l)
            if l.startswith("AREA\t"):
                info["area_px"] = [int(v) for v in l.split("\t")[1:]]
            if l.startswith("BED\t"):
                info["vidrio_milesimas"] = [int(v) for v in l.split("\t")[1:3]]
        if not os.path.exists(salida):
            raise ErrorEscaner("El escáner no entregó la imagen. " + (err.strip()[:200] if err else ""))
        with Image.open(salida) as im:
            img = im.copy()
    finally:
        try:
            os.remove(salida)
        except OSError:
            pass
    return aplicar_modo(img, modo), info


def dialogo_windows():
    """El cuadro de escaneo propio de Windows (plan B si el escáner no acepta los ajustes de Olivia)."""
    if es_prueba():
        return _escanear_prueba(200, "color", None, 0, 0), {"dpi": 200}
    fd, salida = tempfile.mkstemp(prefix="olivia_scan_", suffix=".bmp")
    os.close(fd)
    os.remove(salida)
    try:
        lineas, err = _powershell(_PS_DIALOGO, {"OLV_SALIDA": salida}, timeout=1800)
        dpi = 200
        for l in lineas:
            if l.startswith("CANCELADO"):
                return None, {}
            if l.startswith("ERR"):
                raise _error(l)
            if l.startswith("OK\t"):
                try:
                    dpi = int(float(l.split("\t")[3])) or 200
                except Exception:
                    pass
        if not os.path.exists(salida):
            return None, {}
        with Image.open(salida) as im:
            img = im.copy()
    finally:
        try:
            os.remove(salida)
        except OSError:
            pass
    return img, {"dpi": dpi}


# ---------------------------------------------------------------------------
# Tratamiento de la imagen
# ---------------------------------------------------------------------------
def aplicar_modo(img, modo, umbral=165):
    if modo == "color":
        return img.convert("RGB")
    g = img.convert("L")
    if modo == "gris":
        return g
    return g.point(lambda v: 255 if v >= umbral else 0, mode="1")


def mejorar_documento(img):
    """Fondo más blanco y texto más negro, como hacen los escáneres de oficina.
    El punto blanco sale del papel (la mitad más clara) y el negro nunca sube de un gris oscuro,
    así una hoja con poco texto no se oscurece."""
    if img.mode == "1":
        return img
    g = img.convert("L")
    hist = g.histogram()
    total = sum(hist) or 1

    def percentil(p):
        acum = 0
        for v, n in enumerate(hist):
            acum += n
            if acum >= total * p:
                return v
        return 255
    blanco = max(180, min(250, percentil(0.5) - 6))
    negro = min(60, percentil(0.005))
    if blanco - negro < 60:
        return img
    lut = [0 if v <= negro else 255 if v >= blanco else int((v - negro) * 255 / (blanco - negro)) for v in range(256)]
    if img.mode == "L":
        return img.point(lut)
    return img.convert("RGB").point(lut * 3)


def girar(img, grados):
    return img.rotate(-grados, expand=True)


def recorte_automatico(img, margen_px=8):
    """Recorta el borde vacío alrededor de lo escaneado (por ejemplo, cuando la hoja es más pequeña que el vidrio)."""
    g = img.convert("L")
    inv = ImageOps.invert(g).point(lambda v: 255 if v > 40 else 0)
    bbox = inv.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    x0, y0 = max(0, x0 - margen_px), max(0, y0 - margen_px)
    x1, y1 = min(img.width, x1 + margen_px), min(img.height, y1 + margen_px)
    if (x1 - x0) * (y1 - y0) < 0.05 * img.width * img.height:
        return img
    return img.crop((x0, y0, x1, y1))


# ---------------------------------------------------------------------------
# Guardar
# ---------------------------------------------------------------------------
CALIDAD_PDF = {"alta": (92, None), "equilibrado": (80, 200), "liviano": (62, 150)}


def a_pdf(paginas, nivel="equilibrado"):
    """paginas: [(imagen PIL, dpi)] → bytes de un PDF con una página por imagen, al tamaño real."""
    import pymupdf
    q, max_dpi = CALIDAD_PDF.get(nivel, CALIDAD_PDF["equilibrado"])
    doc = pymupdf.open()
    for img, dpi in paginas:
        dpi = dpi or 200
        ancho_pt, alto_pt = img.width / dpi * 72.0, img.height / dpi * 72.0
        im = img
        if max_dpi and dpi > max_dpi and im.mode != "1":
            f = max_dpi / dpi
            im = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))), Image.LANCZOS)
        buf = io.BytesIO()
        if im.mode == "1":
            im.save(buf, "PNG", optimize=True)
        else:
            im.convert("L" if im.mode == "L" else "RGB").save(buf, "JPEG", quality=q, optimize=True,
                                                               progressive=False, dpi=(dpi, dpi))
        pg = doc.new_page(width=ancho_pt, height=alto_pt)
        pg.insert_image(pg.rect, stream=buf.getvalue())
    return doc.tobytes(garbage=3, deflate=True)


FORMATOS_IMAGEN = [("JPG", "jpg"), ("PNG", "png"), ("TIFF", "tif"), ("BMP", "bmp")]


def guardar_imagenes(paginas, ruta, formato="jpg", calidad=90, tiff_un_archivo=True):
    """Guarda las imágenes. Con una sola página usa la ruta tal cual; con varias agrega « - 1», « - 2»…
    En TIFF puede ir todo en un solo archivo de varias páginas. Devuelve la lista de archivos."""
    base, ext = os.path.splitext(ruta)
    ext = "." + formato
    out = []

    def preparar(im):
        if formato == "jpg" and im.mode not in ("RGB", "L"):
            return im.convert("L" if im.mode == "1" else "RGB")
        return im
    if formato == "tif" and tiff_un_archivo and len(paginas) > 1:
        ims = [preparar(im) for im, _ in paginas]
        dpi = paginas[0][1] or 200
        ims[0].save(base + ext, save_all=True, append_images=ims[1:], compression="tiff_lzw", dpi=(dpi, dpi))
        return [base + ext]
    for k, (im, dpi) in enumerate(paginas):
        p = base + ext if len(paginas) == 1 else f"{base} - {k + 1}{ext}"
        im2 = preparar(im)
        kw = {"dpi": (dpi or 200, dpi or 200)}
        if formato == "jpg":
            kw.update(quality=calidad, optimize=True)
        elif formato == "tif":
            kw.update(compression="tiff_lzw")
        im2.save(p, **kw)
        out.append(p)
    return out


# ---------------------------------------------------------------------------
# Escáner de prueba
# ---------------------------------------------------------------------------
_contador = [0]


def _escanear_prueba(dpi, modo, area_mm, brillo, contraste):
    """Simula la G2160: vidrio de 216 × 297 mm con una hoja encima."""
    import pymupdf
    time.sleep(0.2)
    vw, vh = VIDRIO_CARTA_MM
    fuente = os.environ.get("OLIVIA_ESCANER_PRUEBA", "1")
    if os.path.isfile(fuente):
        src = pymupdf.open(fuente)
        pg = src[_contador[0] % src.page_count]
    else:
        src = pymupdf.open()
        pg = src.new_page(width=vw / 25.4 * 72, height=vh / 25.4 * 72)
        pg.insert_text((60, 90), f"Hoja de prueba {_contador[0] + 1}", fontsize=22)
        pg.insert_text((60, 130), "Escaneada por Olivia · the empire", fontsize=12)
        pg.draw_rect(pymupdf.Rect(60, 160, 300, 300), color=(0.62, 0.16, 0.23), fill=(0.95, 0.85, 0.82))
    _contador[0] += 1
    z = dpi / 72.0
    # el vidrio completo, con la hoja arriba a la izquierda (como se pone en la G2160)
    vid = Image.new("RGB", (int(vw / 25.4 * dpi), int(vh / 25.4 * dpi)), (250, 250, 248))
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
    hoja = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    vid.paste(hoja.crop((0, 0, min(hoja.width, vid.width), min(hoja.height, vid.height))), (0, 0))
    if area_mm:
        x, y, w, h = area_mm
        caja = (int(x / 25.4 * dpi), int(y / 25.4 * dpi), int((x + w) / 25.4 * dpi), int((y + h) / 25.4 * dpi))
        caja = (max(0, caja[0]), max(0, caja[1]), min(vid.width, caja[2]), min(vid.height, caja[3]))
        vid = vid.crop(caja)
    if brillo:
        vid = ImageEnhance.Brightness(vid).enhance(1 + brillo / 100)
    if contraste:
        vid = ImageEnhance.Contrast(vid).enhance(1 + contraste / 100)
    return aplicar_modo(vid, modo)
