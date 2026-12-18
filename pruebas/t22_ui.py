# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Interfaz de firmas (Olivia 2.2) con la ventana real
import os, sys, shutil, subprocess, time
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
ALM = '/tmp/olivia_firmas_ui'
shutil.rmtree(ALM, ignore_errors=True)
os.environ['OLIVIA_FIRMAS'] = ALM
sys.path.insert(0, '/home/claude/olivia')
os.chdir('/home/claude/test21')
import pymupdf
import olivia_pdf as P
import firmas as F
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog, QDialog, QInputDialog
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest

app = QApplication(sys.argv)
P.setup_app(app)
OUT = os.path.abspath('salida_firmas_ui'); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
SHOTS = os.path.abspath('shots22'); shutil.rmtree(SHOTS, ignore_errors=True); os.makedirs(SHOTS)
res = []
PREG = []


def ok(n, c, d=''):
    res.append((n, bool(c), d))
    print(('OK   ' if c else 'FALLA') + ' ' + n + (f'  [{d}]' if d else ''))


def pump(n=30):
    for _ in range(n):
        app.processEvents()


def wait_task(w, timeout=120):
    t0 = time.time()
    while getattr(w, '_task', None) is not None and time.time() - t0 < timeout:
        app.processEvents(); time.sleep(0.01)
    pump(20)


respuesta = {'v': QMessageBox.Yes}
QMessageBox.question = staticmethod(lambda *a, **k: (PREG.append(a[1]), respuesta['v'])[1])
QMessageBox.warning = staticmethod(lambda *a, **k: (print('  aviso:', a[1:3]), QMessageBox.Ok)[1])
QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.Ok)
QMessageBox.critical = staticmethod(lambda *a, **k: (print('  ERROR:', a[1:3]), QMessageBox.Ok)[1])
save_path = {'p': None}
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (save_path['p'], ''))


def patch(cls, name, before=None, result=QDialog.Accepted, custom=None):
    def ex(self):
        self.show(); pump(25)
        if before:
            before(self); pump(10)
        self.grab().save(os.path.join(SHOTS, name + '.png'))
        self.hide()
        if custom:
            return custom(self)
        return result
    cls.exec = ex


w = P.MainWindow(); w.resize(1600, 960); w.show(); pump()
w.open_paths([os.path.abspath('carta.pdf')]); pump(60)
t = w.cur


def conf(self):
    self.nombre.setText('Miguel Ángel Rincón León'); self.correo.setText('mrincon@theempire.tech')
    self.cargo.setText('the empire'); self.pin1.setText('2580'); self.pin2.setText('2580'); self.entiendo.setChecked(True)
patch(P.ConfigurarFirmaDialog, 'd_configurar', before=conf, custom=lambda self: (self._ok(), self.result())[1])
patch(P.FirmaDialog, 'd_nueva_firma', before=lambda s: (s.tabs.setCurrentIndex(1), s.nombre.setText('Miguel Rincón'),
                                                         s.nombre_f.setText('Firma completa')),
      custom=lambda self: (self._aceptar(), self.result())[1])
patch(P.MisFirmasDialog, 'd_elegir', custom=lambda self: (self._usar(), self.result())[1] if self.elegir else QDialog.Accepted)
w.start_signing(); pump(30)
alm = F.Almacen(ALM)
ok('primera vez: crea certificado y PIN', alm.existe() and alm.perfil()['nombre'] == 'Miguel Ángel Rincón León')
ok('agrega la primera firma y queda elegida', w.firma_elegida and len(w.sesion_firma.firmas()) == 1)
ok('modo Editar con la herramienta Firmar', t.viewer.editing and t.viewer.tool == 'firma')
v = t.viewer; c = v.label
t.list.setCurrentRow(1); t.refresh_viewer(); pump(30)
QTest.mouseClick(c, Qt.LeftButton, Qt.NoModifier, c.to_screen(pymupdf.Rect(420, 330, 420, 330)).topLeft().toPoint())
pump(20)
ok('clic: firma puesta (pendiente, sin tocar el documento)', len(t.firmas_pendientes) == 1 and not t.doc[1].get_image_info())
ok('aparece «Guardar firmado (1)»', v.edit_bar.b_signed.isVisible() and '(1)' in v.edit_bar.b_signed.text())
w.grab().save(os.path.join(SHOTS, 'w_pendiente.png'))
t.list.setCurrentRow(0); t.refresh_viewer(); pump(30)
a_ = c.to_screen(pymupdf.Rect(380, 690, 380, 690)).topLeft().toPoint()
QTest.mousePress(c, Qt.LeftButton, Qt.NoModifier, a_)
QTest.mouseMove(c, a_ + QPoint(120, 30))
QTest.mouseRelease(c, Qt.LeftButton, Qt.NoModifier, a_ + QPoint(120, 30))
pump(20)
ok('arrastrar: segunda firma pendiente en la página 1', len(t.firmas_pendientes) == 2 and t.firmas_pendientes[1][0] == 0)
v.set_tool('mano')
QTest.mouseClick(c, Qt.LeftButton, Qt.NoModifier, c.to_screen(t.firmas_pendientes[1][1]).center().toPoint()); pump(10)
ok('elegir una firma pendiente', v.sel_pend == 1)
n_pag = t.doc.page_count
t.delete_key(); pump(10)
ok('Supr quita la firma pendiente (no páginas)', len(t.firmas_pendientes) == 1 and t.doc.page_count == n_pag)
v.set_tool('firma')
QTest.mouseClick(c, Qt.LeftButton, Qt.NoModifier, c.to_screen(pymupdf.Rect(450, 720, 450, 720)).topLeft().toPoint()); pump(20)
# guardar normal con firmas pendientes: avisa
PREG.clear(); respuesta['v'] = QMessageBox.No
save_path['p'] = os.path.join(OUT, 'normal.pdf')
r_ = w._write(t, save_path['p'])
ok('guardar normal avisa que hay firmas sin aplicar', r_ is False and any('Firmas sin aplicar' in x for x in PREG))
respuesta['v'] = QMessageBox.Yes
# guardar firmado
patch(P.ConfirmarFirmaDialog, 'd_confirmar', before=lambda s: s.lugar.setText('Bogotá'), custom=lambda self: (self._ok(), self.result())[1])
save_path['p'] = os.path.join(OUT, 'carta (firmado).pdf')
w.save_signed(); wait_task(w)
data = open(save_path['p'], 'rb').read()
vr = F.verificar(data, alm.autoridad())
ok('Guardar firmado: archivo con firma digital íntegra y tuya', len(vr) == 1 and vr[0]['intacta'] and vr[0]['tuya'] and vr[0]['lugar'] == 'Bogotá', str(vr)[:200])
d = pymupdf.open(save_path['p'])
ok('las dos firmas visibles en sus páginas', len(d[0].get_image_info()) == 1 and len(d[1].get_image_info()) == 1)
ok('pdfsig confirma la firma', 'Signature is Valid' in subprocess.run(['pdfsig', save_path['p']], capture_output=True, text=True).stdout)
ok('la pestaña queda como firmada y sin pendientes', t.firmado and not t.firmas_pendientes and not t.modified and t.name == 'carta (firmado).pdf')
w.update_ui(); pump()
ok('título con ✍', '✍' in w.tabs.tabText(w.tabs.indexOf(t)))
w.grab().save(os.path.join(SHOTS, 'w_firmado.png'))
patch(P.VerFirmasDialog, 'd_ver_firmas')
w.verify_signatures()
# cambiar un documento firmado y guardar: avisa
t.select_rows([0]); t.rotate(90); pump()
PREG.clear(); respuesta['v'] = QMessageBox.No
ok('guardar cambios en un firmado avisa que la firma deja de valer', w._write(t, os.path.join(OUT, 'x.pdf')) is False and any('Documento firmado' in x for x in PREG))
respuesta['v'] = QMessageBox.Yes
t.undo(); t.modified = False
# reabrir el firmado y firmar de nuevo: se conserva la primera firma; ahora pide PIN
w.close_tab(w.tabs.indexOf(t)); pump()
w.open_paths([save_path['p']]); pump(50)
t = w.cur
ok('al abrir un PDF firmado, Olivia lo reconoce', t.firmado)
w.sesion_firma = None


def pin(self):
    self.pin.setText('1111'); self._ok()
    err = self.error.text()
    self.pin.setText('2580'); self._ok()
    PREG.append('pin:' + err)
    return self.result()
patch(P.PinDialog, 'd_pin', custom=pin)
w.start_signing(); pump(30)
ok('pide el PIN y rechaza uno equivocado', any(x.startswith('pin:PIN incorrecto') for x in PREG) and w.sesion_firma is not None)
t.list.setCurrentRow(0); t.refresh_viewer(); pump(30)
QTest.mouseClick(t.viewer.label, Qt.LeftButton, Qt.NoModifier, t.viewer.label.to_screen(pymupdf.Rect(120, 720, 120, 720)).topLeft().toPoint()); pump(20)
save_path['p'] = os.path.join(OUT, 'carta (dos firmas).pdf')
w.save_signed(); wait_task(w)
vr2 = F.verificar(open(save_path['p'], 'rb').read(), alm.autoridad())
ok('segunda firma sobre el firmado: las dos íntegras', len(vr2) == 2 and all(x['intacta'] for x in vr2), str([(x['campo'], x['intacta'], x['detalle']) for x in vr2]))
o = subprocess.run(['pdfsig', save_path['p']], capture_output=True, text=True).stdout
ok('pdfsig: dos firmas válidas', o.count('Signature is Valid') == 2)
# firmar un PDF con contraseña
from PySide6.QtWidgets import QInputDialog
QInputDialog.getText = staticmethod(lambda *a, **k: ('clave123', True))
w.open_paths([os.path.abspath('contraseña.pdf')]); pump(50)
t = w.cur
w.firma_elegida = w.sesion_firma.predeterminada()
w.set_edit_mode(True); t.viewer.set_tool('firma'); t.list.setCurrentRow(1); t.refresh_viewer(); pump(30)
QTest.mouseClick(t.viewer.label, Qt.LeftButton, Qt.NoModifier, t.viewer.label.to_screen(pymupdf.Rect(400, 300, 400, 300)).topLeft().toPoint()); pump(20)
save_path['p'] = os.path.join(OUT, 'protegido (firmado).pdf')
w.save_signed(); wait_task(w)
x = pymupdf.open(save_path['p'])
vp = F.verificar(open(save_path['p'], 'rb').read(), alm.autoridad(), password='clave123')
ok('PDF con contraseña: firmado y sigue pidiendo la clave', x.needs_pass and vp and vp[0]['intacta'], str(vp)[:120])
# administrar
patch(P.MisFirmasDialog, 'd_mis_firmas')
w.manage_signatures()
s = w.sesion_firma
fid2 = s.agregar('Iniciales', P.herramientas.firma_escrita_png('MR', 'manuscrita2'))
patch(P.MisFirmasDialog, 'd_mis_firmas2')
w.manage_signatures()
ok('administrar: dos firmas guardadas', len(s.firmas()) == 2)
# modo oscuro
w.toggle_theme(); pump(20)
patch(P.PinDialog, 'd_pin_oscuro', result=QDialog.Rejected)
w.sesion_firma = None
w.manage_signatures()
w.toggle_theme(); pump()

print()
f = [r for r in res if not r[1]]
print(f'{len(res) - len(f)}/{len(res)} pruebas superadas')
for x in f:
    print('  FALLA:', x[0], x[2])
os._exit(0)
