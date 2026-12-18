# Pruebas automáticas

Baterías con las que se probó cada versión antes de entregarla.

| Archivo | Qué revisa | Pruebas |
|---|---|---|
| `t20_funciones.py`, `t20_una_ventana.py`, `t20_enviar_a.py` | Lo de la 2.0: exportar, insertar, deshacer, buscar, copiar y enviar entre pestañas, una sola ventana | — |
| `t21_motor.py` | Motor de la 2.1 con PDF reales (verifica con qpdf, pdftotext y pdffonts) | 83 |
| `t21_ui.py` | La ventana real de la 2.1: clics y arrastres sobre la página, diálogos, guardar | 40 |
| `t22_firmas.py` | Motor de firmas: PIN, cifrado, firma digital (también con pdfsig) | 38 |
| `t22_ui.py` | Firmas en la ventana real | 21 |
| `t23_escaner.py` | Escanear con el escáner simulado, motor y ventana | 30 |

Están escritas para el equipo donde se compila Olivia: al inicio de cada archivo hay rutas
(`/home/claude/olivia`, `/home/claude/test21`) que se cambian por las de este repositorio y la carpeta de PDF de
prueba. Se corren con `python pruebas/t21_motor.py` y sin pantalla (`QT_QPA_PLATFORM=offscreen`).
