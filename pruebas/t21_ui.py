# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Batería de interfaz de Olivia 2.1: la ventana real, con clics y arrastres sobre la página
import os, sys, shutil, subprocess, time
sys.path.insert(0, '/home/claude/olivia')
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.chdir('/home/claude/test21')
import pymupdf, faulthandler, signal
faulthandler.register(signal.SIGUSR1, all_threads=True)
import olivia_pdf as P
import herramientas as H
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog, QDialog, QInputDialog, QLineEdit
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest

app = QApplication(sys.argv)
P.setup_app(app)
OUT = os.path.abspath('salida_ui')
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
SHOTS = os.path.abspath('shots')
os.makedirs(SHOTS, exist_ok=True)
res = []


def ok(n, c, d=''):
    res.append((n, bool(c), d))
    print(('OK   ' if c else 'FALLA') + ' ' + n + (f'  [{d}]' if d else ''))


def pump(n=30):
    for _ in range(n):
        app.processEvents()


def wait_task(w, timeout=120):
    t0 = time.time()
    while getattr(w, '_task', None) is not None and time.time() - t0 < timeout:
        app.processEvents()
        time.sleep(0.01)
    pump(20)


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.stdout + r.stderr


def shot_dialog(cls, name, before=None, result=QDialog.Accepted):
    """Reemplaza exec del diálogo: lo muestra, toma foto y lo acepta."""
    def ex(self):
        self.show()
        pump(25)
        if before:
            before(self)
            pump(10)
        self.grab().save(os.path.join(SHOTS, name + '.png'))
        self.hide()
        return result
    cls.exec = ex


QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
AVISOS = []
QMessageBox.warning = staticmethod(lambda *a, **k: (AVISOS.append(a[1:3]), print('  aviso:', a[1:3]), QMessageBox.Ok)[-1])
QMessageBox.information = staticmethod(lambda *a, **k: (AVISOS.append(a[1:3]), print('  info:', a[1:3]), QMessageBox.Ok)[-1])
QMessageBox.critical = staticmethod(lambda *a, **k: (AVISOS.append(a[1:3]), print('  ERROR:', a[1:3]), QMessageBox.Ok)[-1])
save_path = {'p': None}
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (save_path['p'], ''))

w = P.MainWindow()
w.resize(1600, 960)
w.show()
pump()

# ---------------- línea de comandos (camino de Anina) sigue abriendo como pestaña
sys.argv = ['Olivia PDF.exe', os.path.abspath('carta.pdf')]
args = P._file_args()
w.open_paths(args)
pump(60)
t = w.cur
ok('línea de comandos: el PDF se abre como pestaña', t is not None and t.name == 'carta.pdf' and t.doc.page_count == 2)

# ---------------- recortar
shot_dialog(P.RecortarDialog, 'd_recortar')
mb = t.doc[0].cropbox
t.crop_dialog(); pump()
ok('recortar desde la interfaz', t.doc[0].cropbox.width < mb.width - 20, str(t.doc[0].cropbox))
t.undo(); pump()
ok('recortar: se deshace', abs(t.doc[0].cropbox.width - mb.width) < 0.5)

# ---------------- numerar y encabezado
shot_dialog(P.EstamparDialog, 'd_numerar')
t.stamp_dialog('numerar'); pump()
ok('numerar desde la interfaz', 'Página 2 de 2' in t.doc[1].get_text())


def enc(self):
    self.campos['sc'].setText('Contrato {archivo}')
    self.campos['ii'].setText('Confidencial')
    self._tick.start(0)
    pump(10)
shot_dialog(P.EstamparDialog, 'd_encabezado', before=enc)
t.stamp_dialog('encabezado'); pump()
ok('encabezado y pie desde la interfaz', 'Contrato carta' in t.doc[0].get_text() and 'Confidencial' in t.doc[1].get_text())
t.undo(); t.undo(); pump()
ok('deshacer encabezado y número', 'Página 2 de 2' not in t.doc[1].get_text())

# ---------------- modo editar con el mouse sobre la página
w.set_edit_mode(True); pump(30)
v = t.viewer
t.list.setCurrentRow(0); t.refresh_viewer(); pump(30)
canvas = v.label
page = t.doc[0]
r = page.search_for('Objeto')[0]
sr = canvas.to_screen(r)
v.set_tool('resaltar'); pump()
a_ = QPoint(int(sr.left()) - 2, int(sr.center().y()))
b_ = QPoint(int(sr.right()) + 2, int(sr.center().y()) + 2)
QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, a_)
QTest.mouseMove(canvas, b_)
QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, b_)
pump(30)
page = t.doc[0]
hl = [a.rect for a in page.annots() if a.type[1] == 'Highlight']
ok('resaltar arrastrando con el mouse: cae sobre la palabra', hl and abs(hl[0] & r) > 0.8 * abs(r), f'{hl} vs {r}')
w.grab().save(os.path.join(SHOTS, 'w_resaltado.png'))
# nota con clic
P.TextoDialog.exec = lambda self: QDialog.Accepted
P.TextoDialog.texto = lambda self: 'Revisar este punto'
v.set_tool('nota')
pt = canvas.to_screen(pymupdf.Rect(500, 300, 500, 300)).topLeft().toPoint()
QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, pt)
pump(20)
page = t.doc[0]
notas = [pymupdf.Rect(a.rect) for a in page.annots() if a.type[1] == 'Text']
ok('nota con un clic, en el lugar del clic', notas and abs(notas[0].x0 - 500) < 25 and abs(notas[0].y0 - 300) < 25,
   str(notas[0] if notas else None))
# comentario, dibujo y recuadro
v.set_tool('comentario')
QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, canvas.to_screen(pymupdf.Rect(80, 500, 80, 500)).topLeft().toPoint())
v.set_tool('dibujar')
p0 = canvas.to_screen(pymupdf.Rect(100, 650, 100, 650)).topLeft().toPoint()
QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, p0)
for k in range(1, 12):
    QTest.mouseMove(canvas, p0 + QPoint(k * 8, (k % 3) * 6))
QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, p0 + QPoint(96, 0))
v.set_tool('recuadro')
q0 = canvas.to_screen(pymupdf.Rect(300, 600, 300, 600)).topLeft().toPoint()
QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, q0)
QTest.mouseMove(canvas, q0 + QPoint(80, 40))
QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, q0 + QPoint(80, 40))
pump(20)
page = t.doc[0]
tipos = sorted(a.type[1] for a in page.annots())
ok('comentario, dibujo y recuadro', tipos == sorted(['Highlight', 'Text', 'FreeText', 'Ink', 'Square']), str(tipos))
# elegir una anotación y borrarla con Supr: no se borran páginas
v.set_tool('mano')
n_pag = t.doc.page_count
QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, canvas.to_screen(notas[0]).center().toPoint())
pump(10)
ok('elegir anotación con un clic', v.sel_annot is not None)
w.grab().save(os.path.join(SHOTS, 'w_elegida.png'))
t.delete_key(); pump(10)
page = t.doc[0]
ok('Supr borra la nota elegida, no las páginas', t.doc.page_count == n_pag and not [a for a in page.annots() if a.type[1] == 'Text'])
# editar texto
P.TextoDialog.texto = lambda self: 'SEGUNDA. Valor: el valor total del contrato es de trece millones de pesos ($13.000.000),'
v.set_tool('editar')
rr = t.doc[0].search_for('SEGUNDA')[0]
QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, canvas.to_screen(rr).center().toPoint())
pump(20)
tx = t.doc[0].get_text()
ok('editar texto con clic', 'trece millones' in tx and 'doce millones' not in tx)
# texto nuevo
P.TextoDialog.texto = lambda self: 'Aprobado — Gerencia'
v.set_tool('texto')
QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, canvas.to_screen(pymupdf.Rect(380, 60, 380, 60)).topLeft().toPoint())
pump(20)
ok('texto nuevo con clic', 'Aprobado' in t.doc[0].get_text())
t.list.setCurrentRow(1); t.refresh_viewer(); pump(30)
# tachar zona a mano + aplicar
v.set_tool('redactar')
rr = t.doc[1].search_for('alta resolución')[0]
sr = canvas.to_screen(rr)
QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, sr.topLeft().toPoint() - QPoint(1, 1))
QTest.mouseMove(canvas, sr.bottomRight().toPoint() + QPoint(1, 1))
QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, sr.bottomRight().toPoint() + QPoint(1, 1))
pump(20)
ok('tachar zona: queda pendiente y se ve el botón Aplicar', H.tachados_pendientes(t.doc) == 1 and v.edit_bar.b_apply.isVisible())
w.grab().save(os.path.join(SHOTS, 'w_tachado_pendiente.png'))
t.apply_redactions(preguntar=False); pump(20)
ok('tachar zona: aplicado y borrado', 'alta resolución' not in t.doc[1].get_text() and H.tachados_pendientes(t.doc) == 0)
# Esc
t.escape(); pump(); t.escape(); pump()
ok('Esc: suelta la herramienta y luego sale de Editar', not v.editing)
# deshacer en cadena
n_undo = len(t.undo_stack)
ok('cada cambio se puede deshacer', n_undo >= 9, str(n_undo))

# ---------------- guardar con contraseña y permisos
def seg(self):
    self.pw1.setText('Olivia2026'); self.pw2.setText('Olivia2026')
    self.chk['copiar'].setChecked(False)
    self._ok()
    return QDialog.Accepted
P.SeguridadDialog.exec = lambda self: (self.show(), pump(20), self.grab().save(os.path.join(SHOTS, 'd_seguridad.png')), seg(self))[-1]
t.security_dialog(); pump()
w.update_ui(); pump()
ok('pestaña muestra el candado', w.tabs.tabText(w.tabs.indexOf(t)).startswith('🔒'))
dest = os.path.join(OUT, 'carta editada.pdf')
ok('guardar como', w._write(t, dest))
e = sh('qpdf', '--show-encryption', '--password=Olivia2026', dest)
ok('guardado con AES-256 y sin copiar', 'R = 6' in e and 'extract for any purpose: not allowed' in e)
ok('el documento sigue abierto y editable tras guardar cifrado', t.doc.page_count == 2 and not t.doc.needs_pass and 'trece millones' in t.doc[0].get_text())
t.modified = False
ok('las anotaciones viajaron al archivo', (lambda d: (d.authenticate('Olivia2026'), sum(1 for p in d for a in p.annots()))[1])(pymupdf.open(dest)) >= 4)
# reabrir protegido: pide contraseña y la conserva al guardar
w.close_tab(w.tabs.indexOf(t)); pump()
QInputDialog.getText = staticmethod(lambda *a, **k: ('Olivia2026', True))
w.open_paths([dest]); pump(40)
t = w.cur
ok('reabrir protegido: pide la contraseña y abre', t is not None and t.doc.page_count == 2)
ok('reabrir protegido: conserva la protección', t.seguridad and t.seguridad['abrir'] == 'Olivia2026' and t.seguridad['permisos']['copiar'] is False)
t.modified = True
w._write(t, dest)
e = sh('qpdf', '--show-encryption', '--password=Olivia2026', dest)
ok('al volver a guardar sigue protegido', 'R = 6' in e)
# quitar protección
P.SeguridadDialog.exec = lambda self: (setattr(self, 'quitar', True), QDialog.Accepted)[1]
t.security_dialog()
w._write(t, os.path.join(OUT, 'sin proteccion.pdf'))
ok('quitar la protección', 'not encrypted' in sh('qpdf', '--show-encryption', os.path.join(OUT, 'sin proteccion.pdf')))

# ---------------- metadatos y tachar datos sensibles
shot_dialog(P.MetadatosDialog, 'd_metadatos')
t.metadata_dialog(); pump()
ok('quitar metadatos', not (t.doc.metadata or {}).get('producer'))
t.modified = False
w.close_tab(w.tabs.indexOf(t)); pump()
w.open_paths([os.path.abspath('carta.pdf')]); pump(40)
t = w.cur


def tach(self):
    self.terminos.setText('Peña Rodríguez, Tejidos del Norte')
    for c in self.pat.values():
        c.setChecked(True)
    self.buscar()
shot_dialog(P.TacharDialog, 'd_tachar', before=tach)
t.redact_dialog(); pump()
txt = t.doc[0].get_text()
ok('tachar datos sensibles desde la interfaz', all(k not in txt for k in ('Peña Rodríguez', '52.345.678', 'maria.pena', '555 1234'))
   and 'PRIMERA' in txt and '12.000.000' in txt)
ok('tachar: un solo paso de deshacer', (t.undo(), 'Peña Rodríguez' in t.doc[0].get_text())[1])
t.redo()

# ---------------- PDF/A
save_path['p'] = os.path.join(OUT, 'carta (PDF-A).pdf')
P.PdfaInforme.exec = lambda self: (self.show(), pump(20), self.grab().save(os.path.join(SHOTS, 'd_pdfa.png')), QDialog.Accepted)[-1]
w.save_pdfa(); wait_task(w)
d = pymupdf.open(save_path['p'])
ok('guardar como PDF/A', 'pdfaid:part>2' in d.get_xml_metadata() and not H.revisar_pdfa(d))

# ---------------- OCR desde la interfaz
w.open_paths([os.path.abspath('escaneado.pdf')]); pump(40)
t = w.cur
shot_dialog(P.OcrDialog, 'd_ocr')
t.ocr_dialog(); wait_task(w, 200)
ok('OCR desde la interfaz', len(t.doc[0].search_for('Tejidos')) == 1 and t.modified)
w.search_box.setText('Bancolombia'); w.run_search(); pump(40)
ok('después del OCR la búsqueda de Olivia encuentra', len(t.hits) >= 1)
t.clear_search()

# ---------------- PDF a imágenes
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: os.path.join(OUT, 'imagenes'))
os.makedirs(os.path.join(OUT, 'imagenes'), exist_ok=True)
shot_dialog(P.ImagenesDialog, 'd_imagenes')
t.images_dialog(); wait_task(w)
ok('PDF a imágenes', len(os.listdir(os.path.join(OUT, 'imagenes'))) == 2)

# ---------------- formulario
w.open_paths([os.path.abspath('formulario.pdf')]); pump(40)
t = w.cur


def llenar(self):
    for tipo, c, ed in self.editores:
        if tipo == 'texto' and c['nombre'] == 'nombre':
            ed.setText('Andrés Gómez')
        if tipo == 'casilla':
            ed.setChecked(True)
        if tipo == 'lista':
            ed.setCurrentText('Cali')
        if tipo == 'opción':
            ed.setCurrentIndex(3)
shot_dialog(P.FormularioDialog, 'd_formulario', before=llenar)
t.fill_form(); pump()
cs = {c['nombre'] + str(k): c['valor'] for k, c in enumerate(H.campos(t.doc))}
vals = [c for c in H.campos(t.doc)]
ok('formulario desde la interfaz', any(c['nombre'] == 'nombre' and c['valor'] == 'Andrés Gómez' for c in vals)
   and any(c['nombre'] == 'ciudad' and c['valor'] == 'Cali' for c in vals)
   and [c['valor'] for c in vals if c['nombre'] == 'jornada'] == [False, False, True]
   and [c['valor'] for c in vals if c['nombre'] == 'acepta'] == [True], str([(c['nombre'], c['valor']) for c in vals]))
w.set_edit_mode(True); t.viewer.set_tool('campo'); pump()
ok('herramienta Formulario disponible con campos', t.viewer.tool == 'campo')
w.set_edit_mode(False)
t.list.setCurrentRow(0); t.refresh_viewer(); pump(30)
w.grab().save(os.path.join(SHOTS, 'w_formulario.png'))

# ---------------- unir carpeta (con un Word que se convierte)
cf = os.path.join(OUT, 'para unir')
os.makedirs(cf)
for a, b in (('carta.pdf', '01 carta.pdf'), ('formulario.pdf', '02 formulario.pdf'), ('carta.docx', '03 carta en Word.docx')):
    shutil.copy(a, os.path.join(cf, b))
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: cf)
shot_dialog(P.UnirDialog, 'd_unir')
n_tabs = w.tabs.count()
w.merge_folder_dialog()
t0 = time.time()
while (getattr(w, '_worker', None) is not None or w.tabs.count() == n_tabs) and time.time() - t0 < 180:
    app.processEvents(); time.sleep(0.02)
pump(40)
t = w.cur
ok('unir carpeta (incluye el Word convertido)', t.name == 'para unir (unido).pdf' and t.doc.page_count >= 2 + 1 + 2,
   f'{t.name} {t.doc.page_count}')
ok('unir: marcadores con los nombres originales', [e[1] for e in t.doc.get_toc()] == ['01 carta', '02 formulario', '03 carta en Word'],
   str(t.doc.get_toc()))

# ---------------- comparar
for i in range(w.tabs.count() - 1, -1, -1):
    w.tabs.widget(i).modified = False
    w.close_tab(i)
pump()
seq = [os.path.abspath('carta.pdf'), os.path.abspath('carta_v2.pdf')]
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (seq.pop(0), ''))
cap = {}


def cw(self):
    self.show(); pump(40)
    self.lista.setCurrentRow(0); pump(20)
    self.grab().save(os.path.join(SHOTS, 'd_comparar.png'))
    cap['n'] = self.lista.count()
    cap['txt'] = self.cambios.text()
    save_path['p'] = os.path.join(OUT, 'informe comparacion.pdf')
    self.guardar_informe()
    self.hide()
    return QDialog.Accepted
P.CompareWindow.exec = cw
w.compare_dialog(); wait_task(w)
ok('comparar desde la interfaz', cap.get('n') == 1 and 'quince' in cap.get('txt', ''), str(cap)[:120])
ok('informe de la comparación guardado', os.path.exists(os.path.join(OUT, 'informe comparacion.pdf')))

# ---------------- comprimir un PDF (sin pestañas abiertas: lo pide)
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (os.path.abspath('informe_real.pdf'), ''))
called = {}
P.MainWindow.reduce_current = lambda self: called.setdefault('ok', self.cur.name)
w.compress_pdf(); pump()
ok('comprimir: abre el PDF y va al cálculo de tamaños', called.get('ok') == 'informe_real.pdf')

# ---------------- firma: diálogo
shot_dialog(P.FirmaDialog, 'd_firma', before=lambda s: (s.tabs.setCurrentIndex(1), s.nombre.setText('María F. Peña')), result=QDialog.Rejected)
P.FirmaDialog(w).exec()

# ---------------- modo oscuro con la barra de edición
w.toggle_theme(); pump(20)
w.set_edit_mode(True); pump(30)
w.grab().save(os.path.join(SHOTS, 'w_oscuro_editar.png'))
shot_dialog(P.EstamparDialog, 'd_encabezado_oscuro')
P.EstamparDialog(w.cur, 'encabezado').exec()
w.toggle_theme(); pump()

print()
f = [r for r in res if not r[1]]
print(f'{len(res) - len(f)}/{len(res)} pruebas superadas')
for x in f:
    print('  FALLA:', x[0], x[2])
os._exit(0)
