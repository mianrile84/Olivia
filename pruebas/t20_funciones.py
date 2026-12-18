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
import pymupdf
app=QApplication(sys.argv); P.setup_app(app)
QMessageBox.question=staticmethod(lambda *a,**k: QMessageBox.Yes)
saved=[]
_ns=P.MainWindow.notify_saved
P.MainWindow.notify_saved=lambda self,p,n: (saved.append((p,n)), _ns(self,p,n))
out=os.path.abspath('exp_out.pdf')
QFileDialog.getSaveFileName=staticmethod(lambda *a,**k:(out,''))
QFileDialog.getOpenFileNames=staticmethod(lambda *a,**k:([os.path.abspath('prueba.pdf')],''))
w=P.MainWindow(); w.resize(1440,860); w.show()
def pump(n=60):
    for _ in range(n): app.processEvents()
pump(); w.grab().save('a0_welcome.png')
# big doc 300 pages
d=pymupdf.open('prueba.pdf'); big=pymupdf.open()
for k in range(13): big.insert_pdf(d)
big.save('grande.pdf'); print('big', big.page_count)
w.open_paths(['grande.pdf']); t=w.cur
for _ in range(10): pump()
t.sel_edit.setText("120-122, 150"); t.select_from_text(); assert t.selected_rows()==[119,120,121,149]
pump(); w.update_ui(); pump(); w.grab().save('a1_selected.png')
p=t.export_selection(); assert p==out and pymupdf.open(out).page_count==4, p
print('export ok', saved); pump(20); w.grab().save('a5_toast.png')
tp=t.temp_pdf_for([0,5]); print('temp', tp, pymupdf.open(tp).page_count)
n0=t.doc.page_count
t.insert_pdf_at([os.path.abspath('prueba.pdf')], 2); assert t.doc.page_count==n0+24
t.undo(); assert t.doc.page_count==n0
t.select_rows([0]); t.insert_from_dialog(); assert t.doc.page_count==n0+24 and t.selected_rows()[0]==1
t.undo()
t.select_rows([1,2]); t.delete_selected(); assert t.doc.page_count==n0-2; t.undo()
t.move_pages([0,1],6); t.undo()
w.search_box.setText("confidencial"); w.run_search(); pump(40); print('hits', len(t.hits))
w.grab().save('a2_search.png')
t.clear_search()
w.resize(900,640); pump(30); w.grab().save('a3_small.png')
w.resize(1920,1080); pump(30); w.grab().save('a4_big.png')
print('ok all')
import os; os._exit(0)
