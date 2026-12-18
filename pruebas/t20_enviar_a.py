# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
import sys, os
sys.path.insert(0,'/home/claude/olivia'); os.environ['QT_QPA_PLATFORM']='offscreen'
import olivia_pdf as P
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PySide6.QtTest import QTest
app=QApplication(sys.argv); P.setup_app(app)
sp=P.Splash(); sp.show(); QTest.qWait(700); sp.grab().save('f0_splash.png'); sp.close()
w=P.MainWindow(); w.resize(1600,900); w.show(); QTest.qWait(600)
w.grab().save('f1_welcome.png')
w.open_paths([os.path.abspath('grande.pdf')]); QTest.qWait(1200)
a=w.cur; n=a.doc.page_count
w.open_paths([os.path.abspath('prueba.pdf')]); QTest.qWait(800)
b=w.cur
# copy from b, paste into a
b.select_rows([0,1,2]); b.copy_pages(); w.tabs.setCurrentWidget(a); QTest.qWait(200)
a.select_rows([4]); w.paste(); assert a.doc.page_count==n+3, a.doc.page_count
assert a.doc[5].get_text().startswith("Página de prueba número 1"), a.doc[5].get_text()[:40]
# send (move) from a to b
nb=b.doc.page_count
a.select_rows([0,1]); a.send_to(b, move=True); assert b.doc.page_count==nb+2 and a.doc.page_count==n+1
# cut
a.select_rows([0]); a.copy_pages(cut=True); assert a.doc.page_count==n
a.select_rows([2]); a.move_pages([2],0)
print('clipboard/send ok')
a.select_rows([3,4]); w.update_ui(); QTest.qWait(3000); print('none', sum(1 for p in a.pixmaps if p is None)); w.grab().save('f2_doc.png')
from PySide6.QtWidgets import QMenu
m=QMenu(); a.send_menu(m); print([x.text() for x in m.actions()])
bo=P.BusyOverlay(w,"Convirtiendo «Informe técnico.docx» a PDF…"); QTest.qWait(500); w.grab().save('f3_busy.png'); bo.close_soft(); QTest.qWait(400)
w.resize(1100,760); QTest.qWait(300); w.grab().save('f4_compact.png')
os._exit(0)
