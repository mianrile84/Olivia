# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Olivia 2.3 — escanear: motor y ventana real con el escáner de prueba
import os, sys, shutil, time
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['OLIVIA_ESCANER_PRUEBA'] = '/home/claude/test21/carta.pdf'
sys.path.insert(0, '/home/claude/olivia')
os.chdir('/home/claude/test21')
import pymupdf
from PIL import Image
import escaner as E
import olivia_pdf as P
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog, QDialog
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest

OUT = os.path.abspath('salida_escaner'); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
SHOTS = os.path.abspath('shots23'); shutil.rmtree(SHOTS, ignore_errors=True); os.makedirs(SHOTS)
res = []


def ok(n, c, d=''):
    res.append((n, bool(c), d))
    print(('OK   ' if c else 'FALLA') + ' ' + n + (f'  [{d}]' if d else ''))


# ---------------- motor
l = E.listar()
ok('listar: aparece el escáner', len(l) == 1)
img, info = E.escanear('prueba', 150, 'color', None)
ok('escanear todo el vidrio a 150 ppp: 21,6 × 29,7 cm', abs(img.width / 150 * 25.4 - 216) < 2 and abs(img.height / 150 * 25.4 - 297) < 2, f'{img.size}')
img, _ = E.escanear('prueba', 300, 'gris', (0, 0, 215.9, 279.4))
ok('área carta a 300 ppp en gris', img.mode == 'L' and abs(img.width - 2550) < 4 and abs(img.height - 3300) < 4, f'{img.size} {img.mode}')
img, _ = E.escanear('prueba', 200, 'bn', (20, 20, 100, 50))
ok('área marcada en blanco y negro', img.mode == '1' and abs(img.width - 100 / 25.4 * 200) < 3, f'{img.size} {img.mode}')
claro, _ = E.escanear('prueba', 75, 'gris', None, brillo=40)
normal, _ = E.escanear('prueba', 75, 'gris', None)
from PIL import ImageStat
ok('el brillo aclara', ImageStat.Stat(claro).mean[0] > ImageStat.Stat(normal).mean[0])
borde = Image.new('RGB', (1000, 1400), 'white'); borde.paste(Image.new('RGB', (400, 500), (40, 40, 40)), (300, 300))
rec = E.recorte_automatico(borde)
ok('quitar el borde vacío', rec.size[0] < 450 and rec.size[1] < 550, f'{rec.size}')
pags = [(E.escanear('prueba', 300, 'color', (0, 0, 215.9, 279.4))[0], 300), (E.escanear('prueba', 300, 'gris', (0, 0, 215.9, 279.4))[0], 300)]
pdf = E.a_pdf(pags, 'equilibrado')
d = pymupdf.open(stream=pdf, filetype='pdf')
ok('a PDF: 2 páginas tamaño carta (612 × 792 pt)', d.page_count == 2 and abs(d[0].rect.width - 612) < 1 and abs(d[0].rect.height - 792) < 1, f'{d[0].rect}')
tam = {n: len(E.a_pdf(pags, n)) for n in ('alta', 'equilibrado', 'liviano')}
ok('a PDF: alta > equilibrado > liviano', tam['alta'] > tam['equilibrado'] > tam['liviano'], str(tam))
bn = [(E.escanear('prueba', 300, 'bn', (0, 0, 215.9, 279.4))[0], 300)]
ok('blanco y negro en PDF queda liviano', len(E.a_pdf(bn)) < 150_000, str(len(E.a_pdf(bn))))
for fmt in ('jpg', 'png', 'bmp'):
    r = E.guardar_imagenes(pags, os.path.join(OUT, f'prueba.{fmt}'), fmt)
    ok(f'guardar {fmt.upper()}: un archivo por página, con su resolución', len(r) == 2 and r[0].endswith(f' - 1.{fmt}')
       and abs(Image.open(r[0]).info.get('dpi', (0,))[0] - 300) < 1, str([os.path.basename(x) for x in r]))
r = E.guardar_imagenes(pags, os.path.join(OUT, 'varias.tif'), 'tif')
ok('TIFF de varias páginas en un solo archivo', len(r) == 1 and Image.open(r[0]).n_frames == 2)
r = E.guardar_imagenes(pags[:1], os.path.join(OUT, 'una.jpg'), 'jpg')
ok('una sola página: usa el nombre tal cual', r == [os.path.join(OUT, 'una.jpg')])
r = E.guardar_imagenes(bn, os.path.join(OUT, 'bn.jpg'), 'jpg')
ok('blanco y negro a JPG funciona', Image.open(r[0]).mode == 'L')
ok('mensaje de error del escáner en español', 'ocupado' in str(E._error('ERR\t80210006\tbusy')))

# ---------------- ventana
app = QApplication(sys.argv)
P.setup_app(app)


def pump(n=30):
    for _ in range(n):
        app.processEvents()


def esperar(dlg, t=60):
    t0 = time.time()
    while dlg._hilo is not None and time.time() - t0 < t:
        app.processEvents(); time.sleep(0.01)
    pump(10)


QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
QMessageBox.warning = staticmethod(lambda *a, **k: (print('  aviso:', a[1:3]), QMessageBox.Ok)[1])
guardar = {'p': None}
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (guardar['p'], ''))
w = P.MainWindow(); w.resize(1600, 960); w.show(); pump()
w.grab().save(os.path.join(SHOTS, 'w_inicio.png'))
ok('botón Escanear en la pantalla de inicio', w.welcome.b_scan.isVisible())
ok('botón Escanear en la barra (sin documento abierto)', w.a_scan.isEnabled() and not w.a_scan_add.isEnabled())
plan = {}


def guion(self):
    self.show(); pump(20); time.sleep(0.1); pump(10)
    esperar(self)
    plan['escaner'] = self.cb_esc.currentText()
    self.vista_previa(); esperar(self)
    # marcar un área con el mouse
    r, z = self.previa._marco()
    a = QPoint(int(r.left() + 10 * z), int(r.top() + 10 * z)); b = QPoint(int(r.left() + 120 * z), int(r.top() + 90 * z))
    QTest.mousePress(self.previa, Qt.LeftButton, Qt.NoModifier, a)
    QTest.mouseMove(self.previa, b)
    QTest.mouseRelease(self.previa, Qt.LeftButton, Qt.NoModifier, b)
    pump(10)
    plan['area'] = self.previa.area
    plan['tam'] = self.cb_tam.currentData()
    self.grab().save(os.path.join(SHOTS, 'd_area.png'))
    self.cb_tam.setCurrentIndex(1)       # carta
    self.cb_dpi.setCurrentIndex(self.cb_dpi.findData(150))
    for k in range(3):
        self.escanear(); esperar(self)
    plan['n'] = len(self.paginas)
    self.lista.setCurrentRow(1); self._girar(90)
    plan['girada'] = self.paginas[1][0].width > self.paginas[1][0].height
    self.lista.setCurrentRow(2); self._quitar()
    plan['n2'] = len(self.paginas)
    self.grab().save(os.path.join(SHOTS, 'd_escanear.png'))
    return guion.siguiente(self)


def a_pdf_nuevo(self):
    self.r_pdf.setChecked(True)
    self.cb_dest.setCurrentIndex(self.cb_dest.findData('nuevo'))
    self.terminar()
    return self.result()
guion.siguiente = a_pdf_nuevo
P.EscanerDialog.exec = guion
w.scan_dialog('nuevo'); pump(40)
ok('encuentra el escáner', 'G2160' in plan.get('escaner', ''), plan.get('escaner'))
ok('vista previa + área marcada con el mouse', plan.get('tam') == 'marcado' and plan['area'] and abs(plan['area'][2] - 110) < 3, str(plan.get('area')))
ok('escanear 3 páginas seguidas', plan.get('n') == 3)
ok('girar y quitar páginas', plan.get('girada') and plan.get('n2') == 2)
t = w.cur
ok('PDF: se abre en Olivia como documento nuevo, sin guardar', t is not None and t.doc.page_count == 2 and t.modified and t.name.startswith('Escaneo'), t.name if t else None)
pump(40); t.refresh_viewer(); pump(20)
w.grab().save(os.path.join(SHOTS, 'w_escaneo_abierto.png'))
ok('se puede seguir editando (numerar)', (P.herramientas.estampar(t.doc, [0, 1], {'id': '{n}'}) == 2))

# agregar al documento abierto después de la página seleccionada
w.open_paths([os.path.abspath('carta.pdf')]); pump(50)
t = w.cur
t.select_rows([0]); pump()


def agregar(self):
    self.show(); pump(10); esperar(self)
    plan['destinos'] = [self.cb_dest.itemData(i) for i in range(self.cb_dest.count())]
    plan['dest0'] = self.cb_dest.currentData()
    self.escanear(); esperar(self)
    self.ck_ocr.setChecked(True)
    self.terminar()
    return self.result()
P.EscanerDialog.exec = agregar
w.scan_dialog(None)
t0 = time.time()
while getattr(w, '_task', None) is not None and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
pump(30)
ok('desde un documento abierto ofrece agregarlo ahí', plan['dest0'] == 'despues' and set(plan['destinos']) == {'nuevo', 'fin', 'despues', 'inicio'}, str(plan['destinos']))
ok('agregado después de la página 1 (ahora son 3)', t.doc.page_count == 3 and t.selected_rows() == [1], f'{t.doc.page_count} {t.selected_rows()}')
ok('con OCR: lo escaneado se puede buscar', len(t.doc[1].search_for('Tejidos')) >= 1)
t.undo(); pump()
ok('se deshace con Ctrl+Z', t.doc.page_count == 2)

# guardar como imagen JPG con «Guardar como»
def imagenes(self):
    self.show(); pump(10); esperar(self)
    self.escanear(); esperar(self); self.escanear(); esperar(self)
    self.r_img.setChecked(True)
    self.cb_fmt.setCurrentIndex(self.cb_fmt.findData('jpg'))
    plan['boton'] = self.b_listo.text()
    self.grab().save(os.path.join(SHOTS, 'd_imagen.png'))
    guardar['p'] = os.path.join(OUT, 'mi escaneo.jpg')
    self.terminar()
    return self.result()
P.EscanerDialog.exec = imagenes
n_tabs = w.tabs.count()
w.scan_dialog('nuevo'); pump(20)
ok('imagen: botón «Guardar imágenes…» y queda en la carpeta', plan['boton'].startswith('Guardar') and
   os.path.exists(os.path.join(OUT, 'mi escaneo - 1.jpg')) and os.path.exists(os.path.join(OUT, 'mi escaneo - 2.jpg')))
ok('imagen: no abre pestaña nueva', w.tabs.count() == n_tabs)

# modo oscuro
w.toggle_theme(); pump(10)


def oscuro(self):
    self.show(); pump(10); esperar(self); self.vista_previa(); esperar(self); self.escanear(); esperar(self)
    self.grab().save(os.path.join(SHOTS, 'd_oscuro.png'))
    self.paginas = []
    return QDialog.Rejected
P.EscanerDialog.exec = oscuro
w.scan_dialog('nuevo')
w.toggle_theme()

print()
f = [r for r in res if not r[1]]
print(f'{len(res) - len(f)}/{len(res)} pruebas superadas')
for x in f:
    print('  FALLA:', x[0], x[2])
os._exit(0)
