# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#           /\_/\
#          ( ◒.◒ )__      Olivia revisa que todo funcione
#           > ▾ <  (o)    MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#                   \
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
import sys, os, subprocess, time
sys.path.insert(0,'/home/claude/olivia'); os.environ['QT_QPA_PLATFORM']='offscreen'
import olivia_pdf as P
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
app=QApplication(sys.argv); P.setup_app(app)
lock=P._hand_to_running_instance([]); print('primera instancia', lock is not None)
w=P.MainWindow(); w.show(); P._watch_inbox(w); QTest.qWait(300)
# segunda instancia (otro proceso) con un PDF y un Word
code=("import sys,os;sys.path.insert(0,'/home/claude/olivia');os.environ['QT_QPA_PLATFORM']='offscreen';"
      "import olivia_pdf as P;sys.argv=['x',os.path.abspath('prueba.pdf')];r=P._hand_to_running_instance(P._file_args());print('segunda devolvió',r)")
print(subprocess.run([sys.executable,'-c',code],capture_output=True,text=True).stdout.strip())
for _ in range(30):
    QTest.qWait(200)
    if w.tabs.count(): break
print('pestañas', w.tabs.count(), w.cur and w.cur.name)
os._exit(0)
