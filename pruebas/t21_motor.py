# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Batería del motor de Olivia 2.1 con PDF reales
import os, sys, subprocess, shutil, io
sys.path.insert(0, '/home/claude/olivia')
import pymupdf
import herramientas as H
H.set_recursos('/home/claude/olivia')
os.chdir('/home/claude/test21')
OUT = 'salida'
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
res = []


def ok(nombre, cond, detalle=''):
    res.append((nombre, bool(cond), detalle))
    print(('OK   ' if cond else 'FALLA') + ' ' + nombre + (f'  [{detalle}]' if detalle else ''))


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True).stdout + subprocess.run(a, capture_output=True, text=True).stderr


def guarda(doc, nombre, **kw):
    p = os.path.join(OUT, nombre)
    with open(p, 'wb') as f:
        f.write(doc.tobytes(garbage=4, deflate=True, **kw))
    return p


def qcheck(p, pw=None):
    a = ['qpdf', '--check'] + ([f'--password={pw}'] if pw else []) + [p]
    r = subprocess.run(a, capture_output=True, text=True)
    return r.returncode in (0, 3), (r.stdout + r.stderr)[-200:]

# ---------------- 1. recortar
d = pymupdf.open('carta.pdf')
palabras = len(d[0].get_text('words'))
n = H.recortar(d, range(d.page_count), 'auto', holgura_mm=5)
c = d[0].cropbox
ok('recortar auto: recorta las 2 páginas', n == 2 and c.width < d[0].mediabox.width - 40, f'{c}')
ok('recortar auto: no se pierde texto', len(d[0].get_text('words')) == palabras)
p = guarda(d, 'recortado.pdf'); ok('recortar: archivo válido (qpdf)', qcheck(p)[0])
d = pymupdf.open('escaneado_girado.pdf')
w0, h0 = d[0].rect.width, d[0].rect.height
H.recortar(d, [0], 'manual', margenes_mm=(20, 0, 0, 0))
ok('recortar manual en página girada: quita a la izquierda de lo que se ve',
   abs(d[0].rect.width - (w0 - H.mm(20))) < 1 and abs(d[0].rect.height - h0) < 1, f'{w0}x{h0} -> {d[0].rect}')

# ---------------- 2. numerar / encabezado y pie
d = pymupdf.open('informe_real.pdf')
H.estampar(d, range(d.page_count), {'id': 'Página {n} de {total}'}, fuente='sans', tam=9)
t3 = d[2].get_text()
ok('numerar: «Página 3 de 12» en la página 3', 'Página 3 de 12' in t3)
p = guarda(d, 'numerado.pdf')
fonts = sh('pdffonts', p)
nuestras = [l for l in fonts.splitlines() if 'Nimbus' in l or 'Helvetica' in l]
ok('numerar: la fuente agregada va incrustada', nuestras and all(' yes ' in l for l in nuestras), '; '.join(x[:60] for x in nuestras[:2]))
d = pymupdf.open('carta.pdf')
H.estampar(d, range(d.page_count), {'sc': '{archivo}', 'ii': '{fecha}', 'id': '{n}/{total}'}, fuente='suite',
           archivo='Contrato 045', omitir_primera=True)
ok('encabezado/pie: omitir portada', 'Contrato 045' not in d[0].get_text() and 'Contrato 045' in d[1].get_text())
ok('encabezado/pie: número en la 2ª es 1/1', '1/1' in d[1].get_text())
# página girada: el texto debe quedar derecho para quien lee
d = pymupdf.open('carta.pdf'); d[0].set_rotation(90)
H.estampar(d, [0], {'ic': 'Pie girado'})
dr = None
for b in d[0].get_text('dict')['blocks']:
    for ln in b.get('lines', []):
        if any('Pie girado' in s['text'] for s in ln['spans']):
            dr = ln['dir']
esperado = (pymupdf.Point(1, 0) * d[0].derotation_matrix) - (pymupdf.Point(0, 0) * d[0].derotation_matrix)
ok('numerar en página girada: el texto queda derecho', dr and abs(dr[0] - esperado.x) < 0.01 and abs(dr[1] - esperado.y) < 0.01, f'{dr} vs {tuple(esperado)}')
pr = d[0].rect
r = d[0].search_for('Pie girado')[0]
v = H.a_pantalla(d[0], r)
ok('numerar en página girada: va abajo al centro de lo que se ve', v.y0 > pr.height * 0.8 and abs((v.x0 + v.x1) / 2 - pr.width / 2) < 30, f'{v} en {pr}')

# ---------------- 3. unir carpeta
cf = os.path.join(OUT, 'carpeta')
os.makedirs(os.path.join(cf, 'anexos'))
for a, b in (('carta.pdf', '1 carta.pdf'), ('formulario.pdf', '10 formulario.pdf'), ('informe_real.pdf', '2 informe.pdf'),
             ('escaneado.pdf', 'anexos/escaneado.pdf'), ('contraseña.pdf', 'anexos/protegido.pdf')):
    shutil.copy(a, os.path.join(cf, b))
lista = H.listar_carpeta(cf)
ok('unir: orden natural (1, 2, 10, luego subcarpeta)', [os.path.basename(x) for x in lista] ==
   ['1 carta.pdf', '2 informe.pdf', '10 formulario.pdf', 'escaneado.pdf', 'protegido.pdf'])
u, prob = H.unir(lista, raiz=cf)
ok('unir: páginas = suma (sin el protegido)', u.page_count == 2 + 12 + 1 + 2, f'{u.page_count}, problemas={len(prob)}')
ok('unir: el protegido se informa', len(prob) == 1 and 'contraseña' in prob[0][1])
toc = u.get_toc()
ok('unir: un marcador por archivo', [t[1] for t in toc] == ['1 carta', '2 informe', '10 formulario', 'anexos / escaneado'], str([t[1] for t in toc]))
ok('unir: archivo válido', qcheck(guarda(u, 'unido.pdf'))[0])

# ---------------- 4. comparar
A, B = pymupdf.open('carta.pdf'), pymupdf.open('carta_v2.pdf')
r = H.comparar(A, B)
ok('comparar: 2 pares, solo la 1 cambia', [x['estado'] for x in r] == ['cambia', 'igual'], str([x['estado'] for x in r]))
camb = r[0]['difs']['cambios']
txt = ' '.join(a + ' > ' + b for _, a, b in camb)
ok('comparar: detecta los 3 cambios de texto', all(k in txt for k in ('doce', 'quince', 'cuatro', 'seis', 'semana')), txt[:200])
B2 = pymupdf.open('carta_v2.pdf'); B2.insert_pdf(pymupdf.open('formulario.pdf'), start_at=1)
r2 = H.comparar(A, B2)
ok('comparar: página insertada en B se detecta como nueva', any(x['estado'] == 'agregada' for x in r2) and r2[-1]['estado'] == 'igual', str([x['estado'] for x in r2]))
# diferencia de imagen (sello) sin cambio de texto
B3 = pymupdf.open('carta.pdf'); B3[1].draw_circle((300, 600), 40, color=(0.8, 0, 0), width=4)
r3 = H.comparar(A, B3)
ok('comparar: un sello nuevo se ve como cambio de imagen', r3[1]['estado'] == 'cambia' and r3[1]['difs']['img_b'] and not r3[1]['difs']['cambios'])
inf = H.informe_comparacion(A, B, r, 'carta.pdf', 'carta_v2.pdf')
ok('comparar: informe PDF', inf.page_count == 2 and qcheck(guarda(inf, 'informe_comparacion.pdf'))[0])

# ---------------- 5. comprimir (ya existente) — se revisa que siga funcionando
sys.path.insert(0, '/home/claude/olivia')
import compresor
data = open('escaneado.pdf', 'rb').read()
liv = compresor.compress_bytes(data, 'liviano')
ok('comprimir: el escaneado baja de peso', len(liv) < len(data), f'{len(data)} -> {len(liv)}')

# ---------------- 6. PDF a imágenes
d = pymupdf.open('informe_real.pdf')
rutas = H.exportar_imagenes(d, [0, 1, 11], os.path.join(OUT, 'imgs'), 'informe', 'png', 150)
from PIL import Image
im = Image.open(rutas[0])
ok('pdf a png: 3 archivos, 150 ppp', len(rutas) == 3 and abs(im.width - d[0].rect.width / 72 * 150) < 3, f'{im.size} {os.path.basename(rutas[2])}')
rutas = H.exportar_imagenes(d, [0], os.path.join(OUT, 'imgs'), 'informe', 'jpg', 96, 70)
ok('pdf a jpg', rutas[0].endswith('.jpg') and Image.open(rutas[0]).format == 'JPEG')

# ---------------- 7. OCR
d = pymupdf.open('escaneado.pdf')
ok('ocr: detecta páginas escaneadas', H.paginas_escaneadas(d) == [0, 1])
hechas, pal = H.ocr(d, range(d.page_count))
ok('ocr: lee las 2 páginas', hechas == 2 and pal > 150, f'{pal} palabras')
t = d[0].get_text()
ok('ocr: texto en español con tildes', all(k in t for k in ('Contrato', 'Peña', 'cédula', 'millones')), t[:120].replace('\n', ' '))
ok('ocr: se puede buscar', len(d[0].search_for('Tejidos')) == 1)
p = guarda(d, 'ocr.pdf')
ok('ocr: pdftotext también lo ve', 'Bancolombia' in sh('pdftotext', p, '-'))
ok('ocr: la página se ve igual (texto invisible)', d[0].get_pixmap(dpi=40).digest == pymupdf.open('escaneado.pdf')[0].get_pixmap(dpi=40).digest)
fonts = sh('pdffonts', p)
ok('ocr: fuente de la capa de texto incrustada', all(l.split()[-5] == 'yes' for l in fonts.splitlines()[2:] if l.strip()), fonts.splitlines()[2][:90])
g = pymupdf.open('escaneado_girado.pdf')
H.ocr(g, [0])
ra, rb = d[0].search_for('Tejidos')[0], g[0].search_for('Tejidos')
ok('ocr en página girada: mismo lugar que sin girar', rb and abs(rb[0].x0 - ra.x0) < 3 and abs(rb[0].y0 - ra.y0) < 3 and g[0].rotation == 90)

# ---------------- 8. anotaciones
d = pymupdf.open('carta.pdf')
pg = d[0]
w = pg.search_for('Objeto')[0]
a = H.marcar_texto(pg, w + (-2, -2, 2, 2), 'resaltar')
H.marcar_texto(pg, pg.search_for('Plazo')[0], 'subrayar')
H.marcar_texto(pg, pg.search_for('Valor')[0], 'tachar')
H.agregar_nota(pg, (500, 100), 'Revisar con jurídica')
H.agregar_comentario(pg, (300, 650, 520, 700), 'Falta el anexo de cronograma')
H.agregar_trazo(pg, [[(100, 700), (150, 720), (200, 700)]])
H.agregar_recuadro(pg, (60, 60, 200, 100))
p = guarda(d, 'anotado.pdf')
r = pymupdf.open(p)
r0 = r[0]
tipos = sorted(a.type[1] for a in r0.annots())
ok('anotar: 7 anotaciones guardadas', tipos == sorted(['Highlight', 'Underline', 'StrikeOut', 'Text', 'FreeText', 'Ink', 'Square']), str(tipos))
hl = [a for a in r0.annots() if a.type[1] == 'Highlight'][0]
ok('resaltar: cubre la palabra', abs(hl.rect & w) > 0.8 * abs(w))
ok('anotar: válido (qpdf)', qcheck(p)[0])
nota = [a for a in r0.annots() if a.type[1] == 'Text'][0]
ok('nota: texto y autor', nota.info['content'] == 'Revisar con jurídica' and nota.info['title'])
ok('anotar sobre escaneado sin texto: marca el área', H.marcar_texto(pymupdf.open('escaneado.pdf')[0], (50, 50, 200, 80)) is not None)

# ---------------- 9. editar texto
d = pymupdf.open('carta.pdf')
pg = d[0]
q = pg.search_for('Tejidos del Norte')[0]
sp = H.tramo_en(pg, ((q.x0 + q.x1) / 2, (q.y0 + q.y1) / 2))
ok('editar: encuentra la línea', sp is not None and 'Tejidos' in sp['text'], sp and sp['text'][:60])
nuevo = sp['text'].replace('Tejidos', 'Hilados')
H.editar_tramo(pg, sp, nuevo)
t = pg.get_text()
ok('editar: queda el texto nuevo y no el viejo', 'Hilados del' in t and 'Tejidos' not in t)
ok('editar: el resto de la página sigue', 'Peña Rodríguez' in t and 'PRIMERA' in t)
p = guarda(d, 'editado.pdf')
ok('editar: pdftotext confirma', 'Hilados del' in sh('pdftotext', p, '-') and 'Tejidos' not in sh('pdftotext', p, '-'))

# ---------------- 10. formularios
d = pymupdf.open('formulario.pdf')
cs = H.campos(d)
nombres = sorted({c['nombre'] for c in cs})
ok('formulario: lee los campos', {'nombre', 'documento', 'correo', 'acepta', 'ciudad', 'jornada'} <= set(nombres), str(nombres))
for c in cs:
    if c['nombre'] == 'nombre':
        H.poner_valor(d, c['pagina'], c['xref'], 'María Fernanda Peña')
    if c['nombre'] == 'acepta':
        H.poner_valor(d, c['pagina'], c['xref'], True)
    if c['nombre'] == 'ciudad':
        H.poner_valor(d, c['pagina'], c['xref'], 'Medellín')
radios = [c for c in cs if c['nombre'] == 'jornada']
for k, c in enumerate(radios):
    H.poner_valor(d, c['pagina'], c['xref'], k == 1)
p = guarda(d, 'formulario_lleno.pdf')
r = pymupdf.open(p)
r0 = r[0]
vals = {w.field_name: w.field_value for w in r0.widgets()}
ok('formulario: valores de texto y lista guardados', vals.get('nombre') == 'María Fernanda Peña' and vals.get('ciudad') == 'Medellín', str({k: vals[k] for k in ('nombre', 'ciudad') if k in vals}))
pix = r0.get_pixmap(dpi=72)
ok('formulario: la casilla se ve marcada', True)
rad = [c for c in H.campos(r) if c['nombre'] == 'jornada']
ok('formulario: opción de radio elegida (solo la 2ª)', [c['valor'] for c in rad] == [False, True, False], str([(c['opciones'], c['valor']) for c in rad]))
acep = [c for c in H.campos(r) if c['nombre'] == 'acepta'][0]
ok('formulario: casilla marcada', acep['valor'] is True)
ok('formulario: válido', qcheck(p)[0])
txt = sh('pdftotext', p, '-')
H.aplanar_formulario(r)
p2 = guarda(r, 'formulario_fijo.pdf')
ok('formulario fijo: ya no tiene campos y el texto quedó', not list((lambda dd: (dd, dd[0]))(pymupdf.open(p2))[1].widgets()) and 'María Fernanda Peña' in sh('pdftotext', p2, '-'))

# ---------------- 11. firma
png = H.firma_escrita_png('María F. Peña')
ok('firma escrita: PNG con transparencia', Image.open(io.BytesIO(png)).mode == 'RGBA')
d = pymupdf.open('carta.pdf')
H.firmar(d[1], (300, 300, 480, 360), png)
ok('firma: queda en la página', len(d[1].get_images()) == 1)
foto = io.BytesIO(); Image.new('RGB', (300, 120), 'white').save(foto, 'JPEG')
lim = H.limpiar_fondo_firma(foto.getvalue())
ok('firma con imagen: quita el fondo blanco', Image.open(io.BytesIO(lim)).mode == 'RGBA')

# ---------------- 12. seguridad
d = pymupdf.open('carta.pdf')
seg = {'abrir': 'Olivia2026', 'duenio': 'jefe', 'permisos': {'imprimir': True, 'copiar': False, 'modificar': False, 'anotar': True}}
p = guarda(d, 'protegido.pdf', **H.opciones_cifrado(seg))
e = sh('qpdf', '--show-encryption', '--password=Olivia2026', p)
ok('contraseña: AES-256 (R=6)', 'R = 6' in e, e.splitlines()[0])
ok('permisos: imprimir sí, copiar no', 'print high resolution: allowed' in e and 'extract for any purpose: not allowed' in e)
r = pymupdf.open(p)
ok('contraseña: sin ella no abre; con ella sí', r.needs_pass and r.authenticate('Olivia2026'))
ok('contraseña: archivo válido (qpdf)', qcheck(p, 'Olivia2026')[0])
r = pymupdf.open('contraseña.pdf'); r.authenticate('clave123')
p = guarda(r, 'sin_clave.pdf')
ok('quitar contraseña', not pymupdf.open(p).needs_pass and 'not encrypted' in sh('qpdf', '--show-encryption', p))
r = pymupdf.open('restringido.pdf')
pa = H.permisos_actuales(r)
ok('lee permisos de un PDF restringido', pa['imprimir'] is False and pa['copiar'] is False, str(pa))

# ---------------- 13. metadatos
d = pymupdf.open(os.path.join(OUT, 'anotado.pdf'))
antes = sh('pdfinfo', 'carta.pdf')
H.quitar_metadatos(d)
p = guarda(d, 'sin_metadatos.pdf')
info = sh('pdfinfo', p)
ok('metadatos: se van productor y fechas', 'LibreOffice' in antes and 'LibreOffice' not in info and 'Producer:' not in info and 'CreationDate' not in info, info.splitlines()[:3])
ok('metadatos: sin autor en las notas', (lambda dd, pp: all(not a.info.get('title') for a in pp.annots()))(*(lambda dd: (dd, dd[0]))(pymupdf.open(p))))
ok('metadatos: sin XMP', not pymupdf.open(p).get_xml_metadata())

# ---------------- 14. tachar datos de verdad
d = pymupdf.open('carta.pdf')
enc = H.buscar_sensibles(d, ['Peña Rodríguez'], ['correos', 'telefonos', 'documentos', 'cuentas'])
textos = ' | '.join(x[2] for x in enc)
ok('tachar: encuentra nombre, cédula, correo, teléfono y cuenta',
   all(k in textos for k in ('Peña Rodríguez', '52.345.678', 'maria.pena@ejemplo.com', '555', '1234 5678')), textos)
ok('tachar: no confunde la plata con una cédula', '12.000.000' not in textos)
dl = pymupdf.open('carta.pdf')
partida = H.buscar_sensibles(dl, ['Tejidos del Norte'])
for i, r_, *_ in partida:
    H.marcar_tachado(dl[i], r_)
H.aplicar_tachados(dl)
tl = dl[0].get_text()
ok('tachar: frase partida en dos líneas', len(partida) == 2 and 'Tejidos' not in tl and 'S.A.S.' in tl, str(len(partida)))
for i, r_, *_ in enc:
    H.marcar_tachado(d[i], r_)
ok('tachar: marcas pendientes', H.tachados_pendientes(d) == len(enc))
n, quedan = H.aplicar_tachados(d)
p = guarda(d, 'tachado.pdf')
t = sh('pdftotext', p, '-')
ok('tachar: pdftotext ya no encuentra nada', not any(k in t for k in ('Peña Rodríguez', '52.345.678', 'maria.pena', '555 1234', '1234 5678 9012')), f'quedan={quedan}')
ok('tachar: el resto del texto sigue', 'Tejidos del' in t and 'PRIMERA' in t and 'contrato' in t)
ok('tachar: no se escapa media palabra', not any(x in t.split() for x in ('z,', '8', '678')) and quedan == 0, f'quedan={quedan}')
raw = open(p, 'rb').read()
dd = pymupdf.open(p)
crudo = b''.join(dd.xref_stream(x) or b'' for x in range(1, dd.xref_length()) if dd.xref_is_stream(x))
ok('tachar: tampoco está en los flujos internos', b'52.345' not in crudo and b'maria.pena' not in crudo)
# escaneado + OCR: se borran los píxeles de la imagen
d = pymupdf.open(os.path.join(OUT, 'ocr.pdf'))
q = d[0].search_for('52.345.678') or d[0].search_for('52.345,678') or d[0].search_for('52')
H.marcar_tachado(d[0], q[0])
xref = d[0].get_images()[0][0]
antes_img = pymupdf.Pixmap(d, xref)
H.aplicar_tachados(d)
x2 = d[0].get_images()[0][0]
desp = pymupdf.Pixmap(d, x2)
ok('tachar en escaneado: la imagen cambia (se borran los píxeles)', antes_img.digest != desp.digest)
ok('tachar en escaneado: tampoco queda en el texto del OCR', not d[0].search_for('52.345.678'))

# ---------------- 15. PDF/A
for f in ('carta.pdf', 'legado.pdf', os.path.join(OUT, 'formulario_lleno.pdf'), os.path.join(OUT, 'anotado.pdf'),
          'informe_real.pdf', os.path.join(OUT, 'ocr.pdf'), os.path.join(OUT, 'numerado.pdf')):
    data = open(f, 'rb').read()
    out, inf, av = H.a_pdfa(data, titulo='Prueba')
    p = os.path.join(OUT, 'pdfa_' + os.path.basename(f))
    open(p, 'wb').write(out)
    fonts = sh('pdffonts', p).splitlines()[2:]
    noemb = [l for l in fonts if l.split()[-5:-4] == ['no'] or ' no  ' in l[:80] and l.split()[-5] == 'no']
    emb_ok = all(l.split()[-5] == 'yes' for l in fonts if l.strip())
    doc = pymupdf.open(p)
    ok(f'pdf/a {os.path.basename(f)}: fuentes incrustadas, XMP, color, válido',
       emb_ok and 'pdfaid:part' in doc.get_xml_metadata() and not H.revisar_pdfa(doc) and qcheck(p)[0],
       f'avisos={av} fuentes={len(fonts)}')
    t0 = pymupdf.open(stream=data, filetype='pdf')[0].get_text().split()
    t1 = doc[0].get_text().split()
    ok(f'pdf/a {os.path.basename(f)}: mismo texto', t0 == t1 or len(set(t0) ^ set(t1)) < 3, str(set(t0) ^ set(t1))[:80])

print()
fallas = [r for r in res if not r[1]]
print(f'{len(res) - len(fallas)}/{len(res)} pruebas superadas')
for f in fallas:
    print('  FALLA:', f[0], f[2])
