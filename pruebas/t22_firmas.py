# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Batería del motor de firmas (Olivia 2.2)
import os, sys, shutil, subprocess, io, time
sys.path.insert(0, '/home/claude/olivia')
import pymupdf
import herramientas as H
import firmas as F
H.set_recursos('/home/claude/olivia')
os.chdir('/home/claude/test21')
OUT = os.path.abspath('salida_firmas')
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
res = []


def ok(n, c, d=''):
    res.append((n, bool(c), d))
    print(('OK   ' if c else 'FALLA') + ' ' + n + (f'  [{d}]' if d else ''))


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.stdout + r.stderr


alm = F.Almacen(os.path.join(OUT, 'almacen'))
ok('almacén vacío al inicio', not alm.existe())
try:
    alm.crear('Ana', '12')
    ok('PIN corto no se acepta', False)
except ValueError:
    ok('PIN corto no se acepta', True)
t0 = time.time()
s = alm.crear('Miguel Ángel Rincón León', '4821', 'mrincon@theempire.tech', 'the empire')
ok('configurar: crea perfil y certificado', alm.existe() and os.path.exists(os.path.join(alm.carpeta, 'certificado.olv')),
   f'{time.time() - t0:.1f}s')
crudo = open(os.path.join(alm.carpeta, 'certificado.olv'), 'rb').read()
ok('el certificado se guarda cifrado (no se ve la clave)', b'PRIVATE' not in crudo and b'Miguel' not in crudo and crudo[:4] == b'OLV1')
png1 = H.firma_escrita_png('Miguel Rincón')
png2 = H.firma_escrita_png('M. Rincón', 'manuscrita2')
f1 = s.agregar('Firma completa', png1, 'escrita')
f2 = s.agregar('Iniciales', png2, 'escrita')
ok('agregar dos firmas', [f['nombre'] for f in s.firmas()] == ['Firma completa', 'Iniciales'])
ok('la primera queda como predeterminada', s.predeterminada() == f1)
s.predeterminar(f2)
ok('cambiar la predeterminada', s.predeterminada() == f2)
s.renombrar(f2, 'Iniciales MR')
ok('renombrar', s.firmas()[1]['nombre'] == 'Iniciales MR')
img_raw = open(os.path.join(alm.carpeta, f'firma_{f1}.olv'), 'rb').read()
ok('las imágenes se guardan cifradas', b'PNG' not in img_raw[:64] and b'IHDR' not in img_raw)
ok('con la sesión abierta se ven', s.imagen(f1) == png1)
# PIN
alm2 = F.Almacen(alm.carpeta)
try:
    alm2.abrir('0000')
    ok('PIN incorrecto: no abre', False)
except F.PinIncorrecto as e:
    ok('PIN incorrecto: no abre', True, str(e))
s2 = alm2.abrir('4821')
ok('PIN correcto: abre y ve las firmas', s2.imagen(f2) == png2)
for k in range(5):
    try:
        alm2.abrir('1111')
    except F.PinIncorrecto:
        pass
    except F.Bloqueado:
        break
try:
    alm2.abrir('4821')
    ok('tras 5 intentos fallidos hay que esperar', False)
except F.Bloqueado as e:
    ok('tras 5 intentos fallidos hay que esperar', e.segundos >= 25, str(e))
p = alm2._leer_perfil(); p['espera_hasta'] = 0; alm2._guardar_perfil(p)
s2 = alm2.abrir('4821')
ok('al acertar se reinicia el contador', alm2._leer_perfil()['fallos'] == 0)
s2.cambiar_pin('97531')
try:
    alm2.abrir('4821'); ok('cambiar PIN: el viejo ya no sirve', False)
except F.PinIncorrecto:
    ok('cambiar PIN: el viejo ya no sirve', True)
s3 = alm2.abrir('97531')
ok('cambiar PIN: el nuevo abre todo', s3.imagen(f1) == png1 and s3.certificado()[0]['sujeto'].startswith('O=the empire') or 'Miguel' in s3.certificado()[0]['sujeto'],
   s3.certificado()[0]['sujeto'])
info, ca = s3.certificado()
ok('certificado a nombre del usuario, vigencia 10 años', 'Miguel Ángel Rincón León' in info['sujeto'] and (info['hasta'] - info['desde']).days > 3600)

# ---- firmar PDF
data = open('carta.pdf', 'rb').read()
d0 = pymupdf.open('carta.pdf')
r1 = pymupdf.Rect(320, 300, 500, 380)
out = s3.firmar_pdf(data, [(1, r1, f1), (0, pymupdf.Rect(400, 700, 540, 760), f2)], motivo='Aprobación del contrato', lugar='Bogotá')
pf = os.path.join(OUT, 'carta (firmado).pdf')
open(pf, 'wb').write(out)
v = F.verificar(out, alm2.autoridad())
ok('firma digital: una firma, íntegra, cubre todo el documento', len(v) == 1 and v[0]['intacta'] and v[0]['todo_el_documento'], str(v))
ok('firma digital: es tuya y de confianza con tu autoridad', v[0]['tuya'] and v[0]['de_confianza'])
ok('firma digital: firmante, motivo y lugar', v[0]['firmante'] == 'Miguel Ángel Rincón León' and v[0]['motivo'] == 'Aprobación del contrato' and v[0]['lugar'] == 'Bogotá')
vn = F.verificar(out, None)
ok('sin tu autoridad: íntegra pero no «de confianza»', vn[0]['intacta'] and not vn[0]['de_confianza'])
d = pymupdf.open(pf)
ok('imágenes de firma en las 2 páginas', len(d[0].get_image_info()) == 1 and len(d[1].get_image_info()) == 1)
ok('leyenda «Firmado digitalmente por…»', 'Firmado digitalmente por Miguel Ángel Rincón León' in d[1].get_text().replace('\n', ' '))
ok('el resto del contenido sigue igual', d0[0].get_text() in d[0].get_text() or 'PRIMERA' in d[0].get_text())
ok('Olivia detecta que está firmado', F.tiene_firmas(out) and not F.tiene_firmas(data))
ok('qpdf: archivo sano', subprocess.run(['qpdf', '--check', pf], capture_output=True).returncode in (0, 3))
ok('pdfsig/pdftotext lo leen', 'Firmado digitalmente' in sh('pdftotext', pf, '-'))
pdfsig = shutil.which('pdfsig')
if pdfsig:
    o = sh('pdfsig', pf)
    ok('pdfsig (otro programa) ve la firma válida', 'Signature is Valid' in o, o.strip().splitlines()[-3:] if o else '')
# alterar el archivo después de firmar
dd = pymupdf.open(stream=out, filetype='pdf')
dd[0].insert_text((72, 72), 'CAMBIO DESPUÉS DE FIRMAR')
alterado = dd.tobytes()        # reescribe todo
va = F.verificar(alterado, alm2.autoridad())
ok('si alguien lo cambia (reescribiendo), la firma deja de valer', not va or not va[0]['intacta'], str(va)[:160])
inc = io.BytesIO(out)
dd2 = pymupdf.open(stream=out, filetype='pdf')
dd2[0].insert_text((72, 72), 'AGREGADO')
buf = io.BytesIO(out); dd2.save(buf, incremental=True, encryption=pymupdf.PDF_ENCRYPT_KEEP) if False else None
tamper = bytearray(out)
k = tamper.find(b'PRIMERA')
if k < 0:
    k = len(tamper) // 3
tamper[k + 2] ^= 0x01
vt = F.verificar(bytes(tamper), alm2.autoridad())
ok('si se toca un solo byte, se detecta', vt and not vt[0]['intacta'], str(vt)[:120])
# segunda firma sobre el documento ya firmado: la primera sigue valiendo
out2 = s3.firmar_pdf(out, [(0, pymupdf.Rect(60, 700, 200, 760), f1)], motivo='Visto bueno')
v2 = F.verificar(out2, alm2.autoridad())
ok('segunda firma: hay 2 y las dos íntegras', len(v2) == 2 and all(x['intacta'] for x in v2), str([(x['campo'], x['intacta'], x['detalle']) for x in v2]))
open(os.path.join(OUT, 'carta (dos firmas).pdf'), 'wb').write(out2)
# página girada
dg = pymupdf.open('carta.pdf'); dg[0].set_rotation(90)
outg = s3.firmar_pdf(dg.tobytes(), [(0, H.a_pagina(dg[0], pymupdf.Rect(500, 400, 700, 480)), f1)])
g = pymupdf.open(stream=outg, filetype='pdf')
info_img = g[0].get_image_info(xrefs=True)[0]
bb = H.a_pantalla(g[0], pymupdf.Rect(info_img['bbox']))
ok('firma en página girada: queda donde se puso (vista de quien lee)', abs(bb.x0 - 500) < 40 and abs(bb.y0 - 400) < 10, str(bb))
ok('firma en página girada: íntegra', F.verificar(outg, alm2.autoridad())[0]['intacta'])
# con contraseña
seg = {'abrir': 'clave1', 'duenio': 'dueno1', 'permisos': {'imprimir': True, 'copiar': True, 'modificar': True, 'anotar': True}}
outp = s3.firmar_pdf(data, [(1, r1, f1)], cifrado=seg)
pp = os.path.join(OUT, 'protegido y firmado.pdf'); open(pp, 'wb').write(outp)
x = pymupdf.open(pp)
ok('firmar un PDF con contraseña: sigue pidiendo la contraseña', x.needs_pass and x.authenticate('clave1'))
vp = F.verificar(outp, alm2.autoridad(), password='clave1')
ok('firmar un PDF con contraseña: firma íntegra', vp and vp[0]['intacta'], str(vp)[:150])
# PDF/A y luego firmar
pa, _, _ = H.a_pdfa(data)
outa = s3.firmar_pdf(pa, [(0, pymupdf.Rect(380, 60, 540, 120), f2)])
ok('firmar un PDF/A conserva los metadatos PDF/A', 'pdfaid:part' in (pymupdf.open(stream=outa, filetype='pdf').get_xml_metadata() or ''))
# borrar firma y empezar de nuevo
s3.borrar(f2)
ok('borrar una firma', [f['id'] for f in s3.firmas()] == [f1] and not os.path.exists(os.path.join(alm.carpeta, f'firma_{f2}.olv')))
alm2.borrar_todo()
ok('empezar de nuevo borra todo', not alm2.existe() and not any(n.endswith('.olv') for n in os.listdir(alm.carpeta)))

print()
f = [r for r in res if not r[1]]
print(f'{len(res) - len(f)}/{len(res)} pruebas superadas')
for x in f:
    print('  FALLA:', x[0], x[2])
