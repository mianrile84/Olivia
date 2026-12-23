# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Olivia 2.4 — revista web: motor, ventana real dentro de Olivia y la revista en un navegador (escritorio y celular)
import os, sys, shutil, time, json, re, asyncio, threading, http.server, functools
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path.insert(0, '/home/claude/olivia')
os.chdir('/home/claude/test21')
import pymupdf
from PIL import Image
import revista as RV

OUT = os.path.abspath('salida_revista'); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
SHOTS = os.path.abspath('shots24'); shutil.rmtree(SHOTS, ignore_errors=True); os.makedirs(SHOTS)
REV = '/home/claude/test24/revista_prueba.pdf'
res = []


def ok(n, c, d=''):
    res.append((n, bool(c), d))
    print(('OK   ' if c else 'FALLA') + ' ' + n + (f'  [{d}]' if d else ''))


def leer_js(path, fn):
    s = open(path, encoding='utf-8').read()
    m = re.search(fn + r'\((.*)\);\s*$', s, re.S)
    return json.loads(m.group(1))


# ---------------- motor
data = open(REV, 'rb').read()
ok('nombre de carpeta sin tildes ni espacios', RV.nombre_carpeta('Informe Anual · Año 2026!') == 'informe-anual-ano-2026')
o = RV.opciones_base('Revista Olivia')
ok('opciones por defecto: 3 versiones y todos los botones', all(o['versiones'].values()) and all(o['botones'].values()))
est = RV.estimar(data, o, pdf_descarga=data)
r = RV.exportar(data, OUT, 'Revista Olivia', o, pdf_descarga=data, nombre_pdf='Revista Olivia')
C = r['carpeta']
ok('exporta la carpeta con index.html', os.path.isfile(os.path.join(C, 'index.html')))
for v in RV.VERSIONES:
    n = len([f for f in os.listdir(os.path.join(C, 'paginas', v)) if f.endswith('.webp')])
    ok(f'versión {v}: una imagen WebP por página', n == 12, str(n))
lados = {v: max(Image.open(os.path.join(C, 'paginas', v, '001.webp')).size) for v in RV.VERSIONES}
ok('tamaños: escritorio > celular > ligera', lados['escritorio'] > lados['movil'] > lados['ligera'], str(lados))
ok('pesos: escritorio > celular > ligera', r['pesos']['escritorio'] > r['pesos']['movil'] > r['pesos']['ligera'], str(r['pesos']))
ok('la versión celular pesa menos de 2/3 de la de escritorio', r['pesos']['movil'] < r['pesos']['escritorio'] * 0.67)
ok('el peso estimado se acerca al real (±40 %)',
   all(abs(est[v] - r['pesos'][v]) / r['pesos'][v] < 0.4 for v in RV.VERSIONES), f"{est} vs {r['pesos']}")
D = leer_js(os.path.join(C, 'datos', 'paginas.js'), 'OliviaPaginas')
ok('datos: 12 páginas con su tamaño', len(D['paginas']) == 12 and D['paginas'][0]['w'] == 595)
enl = D['paginas'][1]['e']
ok('enlace interno a la página 8', any(e[4] == 'p' and e[5] == 8 for e in enl), str(enl))
ok('enlace a mianrile.com', any(e[4] == 'u' and 'mianrile.com' in e[5] for e in enl))
ok('índice (marcadores) del PDF', len(D['indice']) == 12 and D['indice'][0][1] == 'Portada')
T = leer_js(os.path.join(C, 'datos', 'texto.js'), 'OliviaTexto')
ok('texto: palabras con su posición dentro de la página', len(T[2]) > 50 and all(0 <= w[0] <= 1 and 0 <= w[1] <= 1 for w in T[2]))
ok('texto: «Bogotá» aparece en la página 2', any(w[4].startswith('Bogotá') for w in T[1]))
CFG = leer_js(os.path.join(C, 'configuracion.js'), 'OliviaConfig')
ok('configuración: título, PDF para descargar y redes', CFG['titulo'] == 'Revista Olivia' and CFG['pdf'] == 'Revista Olivia.pdf'
   and 'whatsapp' in CFG['redes'])
ok('PDF para descargar dentro de la carpeta', os.path.isfile(os.path.join(C, 'Revista Olivia.pdf')))
ok('portada para compartir 1200×630', Image.open(os.path.join(C, 'portada.jpg')).size == (1200, 630))
ok('LEEME e insertar.html', os.path.isfile(os.path.join(C, 'LEEME.txt')) and '<iframe' in open(os.path.join(C, 'insertar.html'), encoding='utf-8').read().replace('&lt;', '<'))
idx = open(os.path.join(C, 'index.html'), encoding='utf-8').read()
ok('index: etiquetas para compartir (og) y texto para buscadores', 'og:image' in idx and 'Bogotá' in idx and '<noscript>' in idx)
ok('huella de MIGUEL CODE en el visor', 'MIGUEL CODE' in open(os.path.join(C, 'visor', 'revista.js'), encoding='utf-8').read()
   and 'MIGUEL CODE' in idx)

o2 = RV.opciones_base('<script>alert(1)</script> Revista')
o2['botones']['descargar'] = False
o2['botones']['imprimir'] = False
o2['redes'] = ['whatsapp', 'copiar']
o2['versiones'] = {'escritorio': False, 'movil': True, 'ligera': False}
o2['salida'] = 'archivo'
o2['url_publica'] = 'https://ejemplo.com/rev/'
r2 = RV.exportar(data, OUT, 'solo celular', o2, pdf_descarga=data)
u = open(r2['unico'], encoding='utf-8').read()
ok('archivo único: un solo .html con todo adentro', r2['carpeta'] is None and 'data:image/webp;base64' in u and 'visor/revista.js' not in u)
ok('archivo único: solo la versión elegida', u.count('data:image/webp;base64') == 12, str(u.count('data:image/webp;base64')))
ok('título con código queda escapado', '<script>alert(1)</script> Revista' not in u.split('<script>\n')[0] and '&lt;script&gt;' in u)
ok('sin «descargar»: no incluye el PDF', '"pdf":null' in u and '"pdf_datos"' not in u and 'JVBERi' not in u)
ok('código para insertar usa la dirección pública', 'https://ejemplo.com/rev/' in RV.codigo_insertar(RV.configuracion_publica(o2, None, None)))

o3 = RV.opciones_base('Girado'); o3['salida'] = 'carpeta'
r3 = RV.exportar(open('escaneado_girado.pdf', 'rb').read(), OUT, 'girado', o3)
D3 = leer_js(os.path.join(r3['carpeta'], 'datos', 'paginas.js'), 'OliviaPaginas')
T3 = leer_js(os.path.join(r3['carpeta'], 'datos', 'texto.js'), 'OliviaTexto')
gd = pymupdf.open('escaneado_girado.pdf')
ok('página girada: tamaño como se ve', abs(D3['paginas'][0]['w'] - gd[0].rect.width) < 1)
ok('página girada: texto dentro de la página', all(0 <= w[0] <= 1.001 and 0 <= w[1] <= 1.001 for p in T3 for w in p))
logo = os.path.join(OUT, 'logo.png'); Image.new('RGB', (200, 60), (158, 42, 58)).save(logo)
o4 = RV.opciones_base('Con logo'); o4['salida'] = 'ambas'
r4 = RV.exportar(data, OUT, 'con logo', o4, logo=logo, pdf_descarga=data)
ok('logo copiado y en la configuración', os.path.isfile(os.path.join(r4['carpeta'], 'logo.png'))
   and leer_js(os.path.join(r4['carpeta'], 'configuracion.js'), 'OliviaConfig')['logo'] == 'logo.png')
ok('«las dos»: carpeta y archivo único dentro', r4['unico'] and os.path.dirname(r4['unico']) == r4['carpeta'])
r5 = RV.exportar(data, OUT, 'con logo', o4, pdf_descarga=data)
ok('volver a exportar reemplaza sin dejar basura', len(os.listdir(os.path.join(r5['carpeta'], 'paginas', 'movil'))) == 12)

# ---------------- ventana dentro de Olivia
import olivia_pdf as P
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog, QDialog, QInputDialog
from PySide6.QtCore import QSettings
app = QApplication(sys.argv)
P.setup_app(app)
QSettings("the empire", "Olivia").remove("revista/opciones")


def pump(n=30):
    for _ in range(n):
        app.processEvents()


def esperar_tarea(w, t=120):
    t0 = time.time()
    while getattr(w, '_task', None) is not None and time.time() - t0 < t:
        app.processEvents(); time.sleep(0.02)
    pump(10)


preguntas = []
QMessageBox.question = staticmethod(lambda *a, **k: (preguntas.append(a[1]), QMessageBox.Yes)[1])
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: os.path.join(OUT, 'ui'))
os.makedirs(os.path.join(OUT, 'ui'), exist_ok=True)
w = P.MainWindow(); w.resize(1600, 960); w.show(); pump()
ok('sin documento, «revista web» está apagado', not w.a_revista.isEnabled())
w.open_paths([REV]); pump(40)
ok('con documento, «revista web» se activa', w.a_revista.isEnabled())
textos_menu = []
for b in w.findChildren(P.QToolButton):
    if b.menu():
        textos_menu += [a.text() for a in b.menu().actions()]
ok('aparece en Convertir ▸ y en Guardar ▸', textos_menu.count('Exportar como revista web…') == 2)

visto = {}


def dlg_exec(self):
    self.show(); pump(10)
    t0 = time.time()
    while 'aproximado' not in self.lb_peso.text() and time.time() - t0 < 60:
        app.processEvents(); time.sleep(0.02)
    visto['peso'] = self.lb_peso.text()
    visto['titulo'] = self.titulo.text()
    visto['indice_tip'] = self.chk_b['indice'].toolTip()
    self.grab().save(os.path.join(SHOTS, 'd_revista.png'))
    self.chk_b['imprimir'].setChecked(False)
    self.chk_r['telegram'].setChecked(False)
    self.autor.setText('the empire')
    self.url.setText('https://mianrile.com/revista/')
    self.chk_v['ligera'].setChecked(True)
    self.r_ambas.setChecked(True)
    self.tema.setCurrentIndex(self.tema.findData('oscuro'))
    self._poner_color('#1E55FF')
    self.logo = logo
    return QDialog.Accepted


P.RevistaDialog.exec = dlg_exec
lista = {}


def lista_exec(self):
    lista['res'] = self.res
    self.show(); pump(10)
    self.grab().save(os.path.join(SHOTS, 'd_lista.png'))
    return QDialog.Accepted


P.RevistaLista.exec = lista_exec
w.export_magazine(); esperar_tarea(w)
ok('la ventana calcula el peso por versión', 'Escritorio' in visto.get('peso', '') and 'Celular' in visto.get('peso', ''), visto.get('peso', '')[:90])
ok('el título viene del documento', visto.get('titulo') == 'revista prueba', visto.get('titulo'))
ok('exporta y muestra el resumen', 'res' in lista and os.path.isfile(lista['res']['index']))
CU = leer_js(os.path.join(lista['res']['carpeta'], 'configuracion.js'), 'OliviaConfig')
ok('respeta los botones elegidos (sin imprimir)', CU['botones']['imprimir'] is False and CU['botones']['compartir'] is True)
ok('respeta redes, tema, color, autor y dirección', 'telegram' not in CU['redes'] and CU['tema'] == 'oscuro'
   and CU['acento'] == '#1E55FF' and CU['autor'] == 'the empire' and CU['url_publica'] == 'https://mianrile.com/revista/')
ok('incluye el logo y el archivo único', CU['logo'] == 'logo.png' and lista['res']['unico'] and os.path.isfile(lista['res']['unico']))
ok('PDF para descargar con el nombre del documento', CU['pdf'] == 'revista_prueba.pdf')
pr = json.loads(QSettings("the empire", "Olivia").value("revista/opciones"))
ok('recuerda las opciones para la próxima vez', pr['botones']['imprimir'] is False and pr['acento'] == '#1E55FF')

# la segunda vez abre con lo que se eligió
visto2 = {}


def dlg_exec2(self):
    visto2['imprimir'] = self.chk_b['imprimir'].isChecked()
    visto2['acento'] = self.acento
    return QDialog.Rejected


P.RevistaDialog.exec = dlg_exec2
w.export_magazine(); pump()
ok('la segunda vez trae lo elegido antes', visto2 == {'imprimir': False, 'acento': '#1E55FF'}, str(visto2))

# documento con contraseña: avisa y el PDF de descarga la conserva
preguntas.clear()
QInputDialog.getText = staticmethod(lambda *a, **k: ('clave123', True))
w.open_paths([os.path.abspath('contraseña.pdf')]); pump(40)
t = w.cur
if t.doc.needs_pass:
    t.doc.authenticate('clave123')
print('  seguridad:', bool(t.seguridad))
P.RevistaDialog.exec = lambda self: (self.r_carpeta.setChecked(True), self.titulo.setText('Con clave'), QDialog.Accepted)[2]
lista.clear()
w.export_magazine(); esperar_tarea(w)
ok('documento con contraseña: avisa antes', any('contraseña' in (p or '').lower() for p in preguntas), str(preguntas))
pdfs = [f for f in os.listdir(lista['res']['carpeta']) if f.endswith('.pdf')] if 'res' in lista else []
ok('el PDF para descargar conserva la contraseña', pdfs and pymupdf.open(os.path.join(lista['res']['carpeta'], pdfs[0])).needs_pass, str(pdfs))

w.toggle_theme(); pump(10)
P.RevistaDialog.exec = lambda self: (self.show(), pump(10), self.grab().save(os.path.join(SHOTS, 'd_revista_oscuro.png')), QDialog.Rejected)[3]
w.tabs.setCurrentIndex(0); pump(); w.export_magazine(); pump()
w.toggle_theme(); pump(10)

# ---------------- deshacer y rehacer a la vista
w.open_paths([REV]); pump(40)
t = w.cur
v = t.viewer
n0 = t.doc.page_count
ok('Deshacer y Rehacer a la vista junto a la página', v.undo_btn.isVisible() and v.redo_btn.isVisible()
   and 'Deshacer' in v.undo_btn.text() and 'Rehacer' in v.redo_btn.text())
ok('sin cambios, Deshacer y Rehacer están apagados', not v.undo_btn.isEnabled() and not v.redo_btn.isEnabled())
t.delete_rows([3]); pump()
t.move_pages([0], 5); pump()
t.delete_rows([0]); pump()
pasos = len(t.undo_stack)
ok('borrar y mover quedan en el historial', pasos >= 2 and v.undo_btn.isEnabled(), str([l for l, _ in t.undo_stack]))
v.undo_btn.click(); pump()
ok('Deshacer devuelve la página borrada', t.doc.page_count == n0 - 1 and v.redo_btn.isEnabled())
v.redo_btn.click(); pump()
ok('Rehacer vuelve a aplicar el cambio', t.doc.page_count == n0 - 2)
m = v.undo_btn.menu(); v._llenar_historia(m, False)
acts = [a for a in m.actions() if a.isEnabled()]
ok('la flechita muestra el historial de pasos', len(acts) == len(t.undo_stack), str([a.text() for a in acts]))
acts[-1].trigger(); pump()
ok('elegir un paso viejo deshace todo hasta ahí', t.doc.page_count == n0 and not t.undo_stack and len(t.redo_stack) == pasos)
v.grab().save(os.path.join(SHOTS, 'd_historia.png'))
w.close_tab(w.tabs.currentIndex()) if hasattr(w, 'close_tab') else None; pump()

# ---------------- la revista en un navegador
CARPETA_UI = lista_res = None
CARPETA_UI = os.path.join(OUT, 'ui')
Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=CARPETA_UI)
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_address[1]}/revista-prueba/'
on = RV.opciones_base('Proceso de Retención y Expansión de Cuentas CREP v1 · versión extendida para comité directivo')
on['acento'] = '#000000'
RV.exportar(data, CARPETA_UI, 'negro', on, pdf_descarga=data)
BASE_NEGRO = f'http://127.0.0.1:{srv.server_address[1]}/negro/'


async def navegador():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        errores = []
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errores.append(str(e)))
        await pg.goto(BASE); await pg.wait_for_timeout(1500)
        e = await pg.evaluate('OliviaRevista.estado()')
        ok('escritorio: revista abierta con la versión de escritorio', e['modo'] == 'doble' and e['version'] == 'escritorio', str(e))
        ok('escritorio: tema oscuro elegido en Olivia', await pg.evaluate("document.getElementById('revista').dataset.tema") == 'oscuro')
        ok('escritorio: sin botón de imprimir (se quitó en Olivia)', await pg.locator(".btn[title='Imprimir']").count() == 0)
        ok('escritorio: color elegido', '#1E55FF' in (await pg.evaluate("document.getElementById('revista').style.getPropertyValue('--acento')")).upper())
        ok('escritorio: logo visible', await pg.locator('.marca .logo').count() == 1)
        await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(350)
        ok('escritorio: la hoja gira al pasar página', await pg.locator('.hoja').count() == 1)
        await pg.screenshot(path=os.path.join(SHOTS, 'b_girando.png'))
        await pg.wait_for_timeout(700)
        e = await pg.evaluate('OliviaRevista.estado()')
        ok('escritorio: después de la portada, páginas 2 y 3 juntas', e['paginas'] == [1, 2], str(e['paginas']))
        await pg.screenshot(path=os.path.join(SHOTS, 'b_escritorio.png'))
        await pg.click('.mitad.izq a.enlace[href="#p=8"]'); await pg.wait_for_timeout(900)
        e = await pg.evaluate('OliviaRevista.estado()')
        ok('escritorio: el enlace interno lleva a la página 8', 7 in e['paginas'], str(e['paginas']))
        ok('escritorio: la dirección guarda la página (#p=)', '#p=8' in pg.url, pg.url)
        ok('escritorio: acercar, alejar, restablecer, pantalla completa y compartir a la vista',
           all([await pg.locator(f".btn[title='{t}']").is_visible() for t in ('Acercar', 'Alejar', 'Restablecer', 'Pantalla completa', 'Compartir')]))
        await pg.click(".btn[title='Acercar']"); await pg.wait_for_timeout(300)
        z = await pg.evaluate('OliviaRevista.estado()')
        await pg.mouse.move(700, 450); await pg.mouse.down(); await pg.mouse.move(560, 380, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(300)
        ok('escritorio: ampliado, arrastrar mueve la página sin pasarla',
           'translate(' in await pg.evaluate("document.querySelector('.marco').style.transform") and (await pg.evaluate('OliviaRevista.estado()'))['paginas'] == z['paginas'])
        ok('escritorio: la etiqueta muestra el tamaño', (await pg.locator('.lb-zoom').text_content()).strip() == '135%')
        await pg.keyboard.press('0'); await pg.wait_for_timeout(300)
        ok('escritorio: la tecla 0 restablece', (await pg.evaluate('OliviaRevista.estado()'))['zoom'] == 1)
        ok('escritorio: busca sin importar tildes', await pg.evaluate("OliviaRevista.buscar('bogota')") > 10)
        await pg.click(".btn[title='Compartir']"); await pg.wait_for_timeout(400)
        hrefs = await pg.eval_on_selector_all('.red', 'els => els.map(e => e.href || e.textContent)')
        ok('compartir: usa la dirección pública', any('mianrile.com%2Frevista' in h or 'mianrile.com/revista' in h for h in hrefs), str(hrefs[:2]))
        ok('compartir: sin Telegram (se quitó en Olivia)', not any('t.me' in h for h in hrefs))
        await pg.keyboard.press('Escape')
        await pg.goto(BASE + '#p=5'); await pg.wait_for_timeout(1200)
        ok('abrir con #p=5 va a esa página', 4 in (await pg.evaluate('OliviaRevista.estado()'))['paginas'])
        await ctx.close()

        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errores.append(str(e)))
        await pg.goto(BASE); await pg.wait_for_timeout(1500)
        e = await pg.evaluate('OliviaRevista.estado()')
        ok('celular: una página a la vez con la versión de celular', e['modo'] == 'una' and e['version'] == 'movil', str(e))
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': 330, 'y': 420}]})
        for i in range(1, 11):
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': 330 - 22 * i, 'y': 420}]}); await pg.wait_for_timeout(16)
        sigue = await pg.evaluate("document.querySelector('.hoja-una.actual').style.transform")
        debajo = await pg.locator('.hoja-una.debajo').count()
        await pg.screenshot(path=os.path.join(SHOTS, 'b_celular_deslizando.png'))
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await pg.wait_for_timeout(600)
        ok('celular: la hoja se voltea siguiendo al dedo (3D)', 'rotateY(-' in sigue and debajo == 1, sigue)
        ok('celular: deslizar pasa a la página 2', (await pg.evaluate('OliviaRevista.estado()'))['paginas'] == [1])
        await pg.touchscreen.tap(370, 420); await pg.wait_for_timeout(900)
        ok('celular: tocar el borde derecho pasa de página', (await pg.evaluate('OliviaRevista.estado()'))['paginas'] == [2])
        await pg.touchscreen.tap(195, 420); await pg.wait_for_timeout(120); await pg.touchscreen.tap(195, 420); await pg.wait_for_timeout(400)
        ok('celular: tocar dos veces amplía', (await pg.evaluate('OliviaRevista.estado()'))['zoom'] > 1.5)
        await pg.click(".btn[title='Restablecer']"); await pg.wait_for_timeout(350)
        ok('celular: restablecer vuelve al 100 %', (await pg.evaluate('OliviaRevista.estado()'))['zoom'] == 1)
        ok('celular: acercar, alejar, restablecer y compartir a la vista',
           all([await pg.locator(f".btn[title='{t}']").is_visible() for t in ('Acercar', 'Alejar', 'Restablecer', 'Compartir')]))
        await pg.click(".btn[title='Acercar']"); await pg.wait_for_timeout(350)
        ok('celular: el botón Acercar amplía', (await pg.evaluate('OliviaRevista.estado()'))['zoom'] > 1.2)
        await pg.touchscreen.tap(370, 420); await pg.wait_for_timeout(500)
        ok('celular: ampliado, un toque no pasa de página', (await pg.evaluate('OliviaRevista.estado()'))['paginas'] == [2])
        await pg.wait_for_timeout(400)
        ok('celular: un toque esconde las barras para leer', await pg.evaluate("document.getElementById('revista').classList.contains('inmersivo')"))
        await pg.evaluate("document.getElementById('revista').classList.remove('inmersivo')"); await pg.wait_for_timeout(400)
        await pg.click(".btn[title='Restablecer']"); await pg.wait_for_timeout(350)
        ok('celular: los botones van en «Más opciones»', await pg.locator(".btn[title='Buscar']").is_hidden() and await pg.locator(".btn[title='Más opciones']").is_visible())
        await pg.screenshot(path=os.path.join(SHOTS, 'b_celular.png'))
        await ctx.close()

        # teléfono acostado: sigue en una página y esconde el título
        ctx = await b.new_context(viewport={'width': 915, 'height': 412}, device_scale_factor=2.6, is_mobile=True, has_touch=True,
                                  user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36')
        pg = await ctx.new_page(); await pg.goto(BASE); await pg.wait_for_timeout(1200)
        e = await pg.evaluate('OliviaRevista.estado()')
        ok('teléfono acostado: sigue una página a la vez', e['modo'] == 'una' and e['telefono'], str(e))
        ok('teléfono acostado: el título se esconde para dar espacio', await pg.locator('.titulo').is_hidden())
        await ctx.close()
        # tablet horizontal: revista abierta
        ctx = await b.new_context(viewport={'width': 1180, 'height': 820}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent='Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148')
        pg = await ctx.new_page(); await pg.goto(BASE); await pg.wait_for_timeout(1200)
        e = await pg.evaluate('OliviaRevista.estado()')
        ok('tablet horizontal: revista abierta', e['modo'] == 'doble' and not e['telefono'], str(e))
        await ctx.close()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        await ctx.add_init_script("Object.defineProperty(navigator,'connection',{value:{effectiveType:'3g',saveData:false,addEventListener(){}}})")
        pg = await ctx.new_page(); await pg.goto(BASE); await pg.wait_for_timeout(1200)
        ok('conexión lenta: usa la versión ligera', (await pg.evaluate('OliviaRevista.estado()'))['version'] == 'ligera')
        await ctx.close()
        ctx = await b.new_context(viewport={'width': 1366, 'height': 768})
        await ctx.add_init_script("Object.defineProperty(navigator,'connection',{value:{effectiveType:'4g',saveData:true,addEventListener(){}}})")
        pg = await ctx.new_page(); await pg.goto(BASE); await pg.wait_for_timeout(1200)
        ok('ahorro de datos en computador: también ligera', (await pg.evaluate('OliviaRevista.estado()'))['version'] == 'ligera')
        await ctx.close()

        # color negro y título largo (el caso de tesuto.dev)
        for oscuro in (False, True):
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                                      color_scheme='dark' if oscuro else 'light')
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errores.append(str(e)))
            await pg.goto(BASE_NEGRO); await pg.wait_for_timeout(1200)
            fondo = await pg.evaluate("getComputedStyle(document.querySelector('.btn.principal')).backgroundColor")
            barra = await pg.evaluate("getComputedStyle(document.querySelector('.barra')).backgroundColor")
            ok(f'color negro en tema {"oscuro" if oscuro else "claro"}: Compartir se distingue de la barra', fondo != barra and fondo != 'rgb(0, 0, 0)' if oscuro else fondo == 'rgb(0, 0, 0)', fondo)
            h = await pg.evaluate("document.querySelector('.titulo').getBoundingClientRect().height")
            ok(f'título largo en celular: máximo 2 líneas', h < 40, str(h))
            await pg.screenshot(path=os.path.join(SHOTS, f'b_negro_{"oscuro" if oscuro else "claro"}.png'))
            await ctx.close()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 800})
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errores.append(str(e)))
        unico = [f for f in os.listdir(os.path.join(CARPETA_UI, 'revista-prueba')) if f.endswith('(un solo archivo).html')][0]
        await pg.goto('file://' + os.path.join(CARPETA_UI, 'revista-prueba', unico)); await pg.wait_for_timeout(1500)
        ok('archivo único abre sin servidor', (await pg.evaluate('OliviaRevista.estado()'))['total'] == 12)
        await pg.goto('file://' + os.path.join(CARPETA_UI, 'revista-prueba', 'index.html')); await pg.wait_for_timeout(1500)
        ok('la carpeta también abre con doble clic (sin servidor)', (await pg.evaluate('OliviaRevista.buscar("museos")')) > 0)
        await ctx.close()
        ok('sin errores de JavaScript', not errores, str(errores[:2]))
        await b.close()

asyncio.run(navegador())
srv.shutdown()

print()
f = [r for r in res if not r[1]]
print(f'{len(res) - len(f)}/{len(res)} pruebas superadas')
for x in f:
    print('  FALLA:', x[0], x[2])
os._exit(0)
