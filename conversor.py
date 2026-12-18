# -*- coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#              /\_/\
#             ( ◒_◒ )   «¿otra vez un Word?»
#             /  ▓  \
#            (_▓_▓_▓_)  C O N V E R S O R · Word y Excel a PDF
#                        MIGUEL CODE · Miguel Ángel Rincón León · @mianrile · the empire
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
Conversión de Word y Excel a PDF, sin editar el contenido.

Orden de intento:
  1. Microsoft Word / Excel instalados en el equipo (máxima fidelidad).
  2. LibreOffice, si está instalado.
  3. Conversor integrado (básico) para .docx, .xlsx, .xlsm y .csv.
"""
import csv
import html
import os
import shutil
import subprocess
import sys
import tempfile

import pymupdf

WORD_EXT = {".docx", ".doc", ".docm", ".rtf", ".odt"}
EXCEL_EXT = {".xlsx", ".xls", ".xlsm", ".ods", ".csv"}
CONVERTIBLE = WORD_EXT | EXCEL_EXT
BUILTIN_EXT = {".docx", ".xlsx", ".xlsm", ".csv"}

_PS_WORD = r"""
$ErrorActionPreference = 'Stop'
$in = $env:ANDREA_IN; $out = $env:ANDREA_OUT
$app = New-Object -ComObject Word.Application
try {
  $app.Visible = $false
  $app.DisplayAlerts = 0
  $doc = $app.Documents.Open($in, $false, $true, $false)
  $doc.ExportAsFixedFormat($out, 17)
  $doc.Close(0)
} finally {
  $app.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
"""

# Ajusta cada hoja al ancho de la página (sin guardar cambios en el original).
_PS_EXCEL = r"""
$ErrorActionPreference = 'Stop'
$in = $env:ANDREA_IN; $out = $env:ANDREA_OUT
$app = New-Object -ComObject Excel.Application
try {
  $app.Visible = $false
  $app.DisplayAlerts = $false
  $wb = $app.Workbooks.Open($in, 0, $true)
  foreach ($ws in $wb.Worksheets) {
    try {
      $ps = $ws.PageSetup
      $ps.Zoom = $false
      $ps.FitToPagesWide = 1
      $ps.FitToPagesTall = $false
      if ($ws.UsedRange.Columns.Count -gt 8) { $ps.Orientation = 2 }
    } catch {}
  }
  $wb.ExportAsFixedFormat(0, $out)
  $wb.Close($false)
} finally {
  $app.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
"""


def _run_hidden(args, env=None, timeout=240):
    kw = {}
    if sys.platform.startswith("win"):
        kw["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    return subprocess.run(args, env=env, timeout=timeout, capture_output=True, **kw)


def _via_office(src, out, ext):
    if not sys.platform.startswith("win"):
        raise RuntimeError("Microsoft Office solo está disponible en Windows")
    script = _PS_WORD if ext in WORD_EXT else _PS_EXCEL
    env = dict(os.environ, ANDREA_IN=os.path.abspath(src), ANDREA_OUT=os.path.abspath(out))
    r = _run_hidden(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                     "-Command", script], env=env)
    if r.returncode != 0 or not os.path.isfile(out) or os.path.getsize(out) == 0:
        msg = (r.stderr or b"").decode("utf-8", "ignore").strip().splitlines()
        raise RuntimeError(msg[-1] if msg else "Office no pudo convertir el archivo")
    return "Microsoft Word" if ext in WORD_EXT else "Microsoft Excel"


def _find_soffice():
    cands = [shutil.which("soffice"), shutil.which("libreoffice")]
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base:
            cands.append(os.path.join(base, "LibreOffice", "program", "soffice.exe"))
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


def _via_libreoffice(src, out, ext):
    exe = _find_soffice()
    if not exe:
        raise RuntimeError("LibreOffice no está instalado")
    tmp = tempfile.mkdtemp(prefix="andrea_lo_")
    try:
        _run_hidden([exe, "--headless", "--convert-to", "pdf", "--outdir", tmp, src])
        produced = os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + ".pdf")
        if not os.path.isfile(produced):
            raise RuntimeError("LibreOffice no pudo convertir el archivo")
        shutil.move(produced, out)
        return "LibreOffice"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- conversor integrado
_BASE_CSS = """
body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.35; color: #1b1b1b; }
h1 { font-size: 18pt; } h2 { font-size: 14pt; } h3 { font-size: 12pt; }
p { margin: 0 0 6pt 0; }
table { border-collapse: collapse; }
td, th { border: 0.5pt solid #9a9a9a; padding: 2pt 4pt; vertical-align: top; }
img { max-width: 100%; }
"""


def _write_story(html_text, out_writer, page_rect, css):
    story = pymupdf.Story(html_text, user_css=css)
    margin = 50
    where = pymupdf.Rect(margin, margin, page_rect.width - margin, page_rect.height - margin)
    more = True
    while more:
        dev = out_writer.begin_page(page_rect)
        more, _ = story.place(where)
        story.draw(dev)
        out_writer.end_page()


def _docx_builtin(src, out):
    import mammoth
    with open(src, "rb") as f:
        res = mammoth.convert_to_html(f, style_map="p[style-name='Title'] => h1:fresh\np[style-name='Subtitle'] => h2:fresh")
    writer = pymupdf.DocumentWriter(out)
    _write_story(f"<body>{res.value}</body>", writer, pymupdf.paper_rect("a4"), _BASE_CSS)
    writer.close()


def _fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:,.2f}".rstrip("0").rstrip(".") if v != int(v) else f"{int(v):,}"
    if hasattr(v, "strftime"):
        return v.strftime("%Y-%m-%d") if not getattr(v, "hour", 0) else v.strftime("%Y-%m-%d %H:%M")
    return str(v)


def _table_html(rows, styles=None):
    out = ["<table>"]
    for r, row in enumerate(rows):
        out.append("<tr>")
        for c, val in enumerate(row):
            st = (styles or {}).get((r, c), "")
            out.append(f"<td style='{st}'>{html.escape(_fmt(val))}</td>")
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)


def _sheet_pages(writer, title, rows, styles=None):
    rows = [r for r in rows]
    while rows and all(v in (None, "") for v in rows[-1]):
        rows.pop()
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    rows = [list(r) + [None] * (ncols - len(r)) for r in rows]
    # quita columnas vacías al final
    while ncols > 1 and all(r[ncols - 1] in (None, "") for r in rows):
        ncols -= 1
        rows = [r[:ncols] for r in rows]
    landscape = ncols > 7
    size = 9 if ncols <= 8 else (7.5 if ncols <= 14 else 6)
    rect = pymupdf.paper_rect("a4-l" if landscape else "a4")
    css = _BASE_CSS + f" body {{ font-size: {size}pt; }} td {{ padding: 1.5pt 3pt; }}"
    head = f"<h3>{html.escape(title)}</h3>" if title else ""
    _write_story(f"<body>{head}{_table_html(rows, styles)}</body>", writer, rect, css)


def _xlsx_builtin(src, out):
    import openpyxl
    wb = openpyxl.load_workbook(src, data_only=True, read_only=False)
    writer = pymupdf.DocumentWriter(out)
    wrote = False
    for ws in wb.worksheets:
        if ws.sheet_state != "visible":
            continue
        rows, styles = [], {}
        for r, row in enumerate(ws.iter_rows()):
            vals = []
            for c, cell in enumerate(row):
                vals.append(cell.value)
                st = []
                try:
                    if cell.font is not None and cell.font.b:
                        st.append("font-weight:bold")
                    fill = cell.fill
                    if fill is not None and fill.fill_type == "solid":
                        rgb = fill.fgColor.rgb if fill.fgColor is not None else None
                        if isinstance(rgb, str) and len(rgb) == 8 and rgb not in ("00000000", "FFFFFFFF"):
                            st.append(f"background-color:#{rgb[2:]}")
                    if cell.alignment is not None and cell.alignment.horizontal in ("center", "right"):
                        st.append(f"text-align:{cell.alignment.horizontal}")
                    elif isinstance(cell.value, (int, float)):
                        st.append("text-align:right")
                except Exception:
                    pass
                if st:
                    styles[(r, c)] = ";".join(st)
            rows.append(vals)
        if rows:
            _sheet_pages(writer, ws.title if len(wb.worksheets) > 1 else "", rows, styles)
            wrote = True
    if not wrote:
        page = pymupdf.paper_rect("a4")
        dev = writer.begin_page(page)
        writer.end_page()
    writer.close()


def _csv_builtin(src, out):
    with open(src, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except Exception:
            dialect = csv.excel
        rows = list(csv.reader(f, dialect))
    writer = pymupdf.DocumentWriter(out)
    _sheet_pages(writer, "", rows, {(0, c): "font-weight:bold" for c in range(len(rows[0]) if rows else 0)})
    writer.close()


def _via_builtin(src, out, ext):
    if ext not in BUILTIN_EXT:
        raise RuntimeError("Este formato necesita Microsoft Office o LibreOffice instalados")
    if ext == ".docx":
        _docx_builtin(src, out)
    elif ext == ".csv":
        _csv_builtin(src, out)
    else:
        _xlsx_builtin(src, out)
    d = pymupdf.open(out)
    if d.page_count == 0:
        raise RuntimeError("El archivo quedó vacío")
    d.close()
    return "el conversor integrado"



# ---------------------------------------------------------------- en lote (una sola sesión de Office)
_PS_BATCH_WORD = r"""
$ErrorActionPreference = 'Stop'
$list = Get-Content -LiteralPath $env:ANDREA_LIST -Encoding UTF8
$app = New-Object -ComObject Word.Application
try {
  $app.Visible = $false
  $app.DisplayAlerts = 0
  for ($i = 0; $i -lt $list.Count; $i++) {
    $p = $list[$i].Split("`t")
    if ($p.Count -lt 2) { continue }
    try {
      $d = $app.Documents.Open($p[0], $false, $true, $false, '~sin-clave~')
      $d.ExportAsFixedFormat($p[1], 17)
      $d.Close(0)
      [Console]::Out.WriteLine("OK`t$i")
    } catch {
      [Console]::Out.WriteLine("ERR`t$i`t" + $_.Exception.Message)
    }
    [Console]::Out.Flush()
  }
} finally {
  $app.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
"""

_PS_BATCH_EXCEL = r"""
$ErrorActionPreference = 'Stop'
$list = Get-Content -LiteralPath $env:ANDREA_LIST -Encoding UTF8
$app = New-Object -ComObject Excel.Application
try {
  $app.Visible = $false
  $app.DisplayAlerts = $false
  for ($i = 0; $i -lt $list.Count; $i++) {
    $p = $list[$i].Split("`t")
    if ($p.Count -lt 2) { continue }
    try {
      $wb = $app.Workbooks.Open($p[0], 0, $true, [Type]::Missing, '~sin-clave~')
      foreach ($ws in $wb.Worksheets) {
        try {
          $ps = $ws.PageSetup
          $ps.Zoom = $false
          $ps.FitToPagesWide = 1
          $ps.FitToPagesTall = $false
          if ($ws.UsedRange.Columns.Count -gt 8) { $ps.Orientation = 2 }
        } catch {}
      }
      $wb.ExportAsFixedFormat(0, $p[1])
      $wb.Close($false)
      [Console]::Out.WriteLine("OK`t$i")
    } catch {
      [Console]::Out.WriteLine("ERR`t$i`t" + $_.Exception.Message)
    }
    [Console]::Out.Flush()
  }
} finally {
  $app.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
"""


def _office_batch(jobs, kind, progress, per_file_timeout=150):
    """jobs: [(idx, src, out)]. Devuelve {idx: (ok, msg)} para los que Office procesó."""
    import threading, queue, time
    done = {}
    if not sys.platform.startswith("win") or not jobs:
        return done
    tmpdir = tempfile.mkdtemp(prefix="andrea_batch_")
    try:
        lst = os.path.join(tmpdir, "lista.txt")
        outs = []
        with open(lst, "w", encoding="utf-8-sig") as f:
            for _, src, out in jobs:
                o = out + ".parcial.pdf"
                outs.append(o)
                f.write(os.path.abspath(src) + "\t" + os.path.abspath(o) + "\n")
        script = _PS_BATCH_WORD if kind == "word" else _PS_BATCH_EXCEL
        env = dict(os.environ, ANDREA_LIST=lst)
        kw = {"creationflags": 0x08000000}
        proc = subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                 "-Command", script], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **kw)
        q = queue.Queue()

        def reader():
            for raw in proc.stdout:
                q.put(raw.decode("utf-8", "ignore").strip())
            q.put(None)
        threading.Thread(target=reader, daemon=True).start()
        last = time.time()
        while True:
            try:
                line = q.get(timeout=2)
            except queue.Empty:
                if time.time() - last > per_file_timeout:
                    proc.kill()
                    break
                continue
            if line is None:
                break
            last = time.time()
            parts = line.split("\t")
            if len(parts) >= 2 and parts[1].isdigit():
                k = int(parts[1])
                idx, src, out = jobs[k]
                if parts[0] == "OK" and os.path.isfile(outs[k]) and os.path.getsize(outs[k]) > 0:
                    os.replace(outs[k], out)
                    done[idx] = (True, "Microsoft Word" if kind == "word" else "Microsoft Excel")
                    if progress:
                        progress(idx)
                else:
                    done[idx] = (False, parts[2] if len(parts) > 2 else "Office no pudo convertirlo")
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        for o in outs:
            if os.path.exists(o):
                try:
                    os.remove(o)
                except OSError:
                    pass
    except Exception:
        pass
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return done


def convert_batch(jobs, progress=None):
    """jobs: [(src, out)]. progress(i, src) se llama al empezar/terminar cada uno.
    Devuelve [(src, out, how, error)] en el mismo orden."""
    results = [None] * len(jobs)
    for _, out in jobs:
        d = os.path.dirname(os.path.abspath(out))
        os.makedirs(d, exist_ok=True)
    groups = {"word": [], "excel": []}
    for i, (src, out) in enumerate(jobs):
        ext = os.path.splitext(src)[1].lower()
        if ext in WORD_EXT:
            groups["word"].append((i, src, out))
        elif ext in EXCEL_EXT:
            groups["excel"].append((i, src, out))
        else:
            results[i] = (src, out, None, "Formato no compatible")
    count = [0]

    def tick(i):
        count[0] += 1
        if progress:
            progress(count[0], jobs[i][0])
    for kind, g in groups.items():
        done = _office_batch(g, kind, tick)
        for i, (ok, msg) in done.items():
            if ok:
                results[i] = (jobs[i][0], jobs[i][1], msg, None)
    for i, (src, out) in enumerate(jobs):
        if results[i] is not None:
            continue
        if progress:
            progress(count[0] + 1, src)
        try:
            ext = os.path.splitext(src)[1].lower()
            tmp_out = out + ".parcial.pdf"
            how, err = None, []
            for step in (_via_libreoffice, _via_builtin):
                try:
                    how = step(src, tmp_out, ext)
                    os.replace(tmp_out, out)
                    break
                except Exception as ex:
                    err.append(str(ex))
                    how = None
            if os.path.exists(tmp_out):
                os.remove(tmp_out)
            results[i] = (src, out, how, None if how else "; ".join(err))
        except Exception as ex:
            results[i] = (src, out, None, str(ex))
        count[0] += 1
    return results


def scan_folder(folder, dest_root):
    """Recorre la carpeta: devuelve (jobs para convertir, pdfs para copiar) manteniendo la estructura."""
    jobs, copies = [], []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith((".", "~"))]
        rel = os.path.relpath(root, folder)
        target = dest_root if rel == "." else os.path.join(dest_root, rel)
        for fn in sorted(files):
            if fn.startswith(("~$", ".")):
                continue
            src = os.path.join(root, fn)
            ext = os.path.splitext(fn)[1].lower()
            if ext in CONVERTIBLE:
                out = os.path.join(target, os.path.splitext(fn)[0] + ".pdf")
                if any(o.lower() == out.lower() for _, o in jobs) or any(fn2.lower() == os.path.splitext(fn)[0].lower() + ".pdf" for fn2 in files):
                    out = os.path.join(target, f"{os.path.splitext(fn)[0]} ({ext[1:]}).pdf")
                jobs.append((src, out))
            elif ext == ".pdf":
                copies.append((src, os.path.join(target, fn)))
    return jobs, copies


def convert_to_pdf(src, out, prefer_builtin=False):
    """Convierte src (Word/Excel) a PDF en out. Devuelve con qué se convirtió."""
    ext = os.path.splitext(src)[1].lower()
    if ext not in CONVERTIBLE:
        raise RuntimeError("Formato no compatible")
    tmp_out = out + ".parcial.pdf"
    errors = []
    steps = [_via_builtin] if prefer_builtin else [_via_office, _via_libreoffice, _via_builtin]
    for step in steps:
        try:
            if os.path.exists(tmp_out):
                os.remove(tmp_out)
            how = step(src, tmp_out, ext)
            os.replace(tmp_out, out)
            return how
        except Exception as ex:
            errors.append(f"{step.__name__}: {ex}")
    if os.path.exists(tmp_out):
        try:
            os.remove(tmp_out)
        except OSError:
            pass
    raise RuntimeError("; ".join(errors))
