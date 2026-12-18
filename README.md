<p align="center">
  <img src="assets/olivia.png" alt="Olivia" width="220">
</p>

<h1 align="center">OLIVIA <sub><i>pdf</i></sub></h1>

<p align="center"><b>Tus páginas, en orden.</b><br>
Complemento independiente de Corto Suite · un producto de the empire</p>

> **🔒 Repositorio privado — en pruebas.**
> Este código es propiedad de the empire y está aquí solo para desarrollo y pruebas internas.
> No está publicado ni autorizado para uso, copia o distribución. Ver [LICENCIA.md](LICENCIA.md).

---

## Qué es

Olivia es una aplicación de escritorio para Windows que organiza, edita, firma y escanea documentos PDF.
Todo pasa en el equipo: sin nube, sin cuentas y sin inteligencia artificial.

Funciona sola o como complemento de **Corto Suite**: si la suite está instalada, Olivia aparece en su barra
flotante. Su personaje es Olivia, una gata tuxedo kunoichi, con el look de la suite (papel washi, tinta sumi,
bermellón, oro y cerezo profundo), en modo claro y oscuro.

## Qué hace (versión 2.3)

| Área | Funciones |
|---|---|
| **Páginas** | Miniaturas, quitar, insertar, girar, reordenar, duplicar, dividir, buscar, exportar la selección, copiar y pegar entre pestañas, «Enviar a» · recortar márgenes, numerar, encabezado y pie |
| **Documentos** | Word y Excel a PDF (también carpetas), unir una carpeta en un solo PDF, comparar dos versiones lado a lado |
| **Conversión** | Comprimir con tres niveles y peso estimado, PDF a imágenes, reconocer texto (OCR) en español e inglés |
| **Edición** | Resaltar, subrayar, tachar, notas, comentarios, dibujo, recuadros, texto nuevo, corregir una línea, llenar formularios |
| **Firmas** | Mis firmas (protegidas con PIN y con la cuenta de Windows), certificado propio, firma digital del documento, ver firmas |
| **Seguridad** | Contraseña y permisos (AES de 256 bits), quitar metadatos, tachar datos sensibles de verdad |
| **Escanear** | Escáneres de Windows (probado con el modelo de Canon PIXMA G2160 en simulación), vista previa, áreas, varias páginas, a PDF (sigue en Olivia) o a JPG / PNG / TIFF / BMP |
| **Salida** | Imprimir, guardar como PDF/A para archivo |
| **Suite** | Una sola ventana, registro para la barra de Corto Suite, «Abrir con» |

## Cómo está organizado

```
olivia_pdf.py        La aplicación: ventana, temas, páginas, modo Editar y diálogos
herramientas.py      Motor de la 2.1: recortar, numerar, unir, comparar, OCR, anotaciones,
                     formularios, cifrado, metadatos, tachado real, PDF/A
firmas.py            Mis firmas, PIN, certificado propio y firma digital (pyHanko)
escaner.py           Escanear por WIA de Windows, tratamiento de imagen, PDF e imágenes
conversor.py         Word y Excel a PDF (Office, LibreOffice o conversor integrado)
compresor.py         Reducción de peso
assets/              Ilustraciones de Olivia, logo, tipografías y datos del OCR
instalador/          Instalador de Windows (NSIS) e imágenes de la barra de Corto Suite
pruebas/             Baterías de pruebas automáticas
pdf-de-prueba/       PDF reales para probar cada función a mano
Olivia PDF.spec      Receta para armar el .exe (PyInstaller)
version.txt          Datos de versión del .exe
```

## Cómo compilar

En Windows 10 u 11 de 64 bits, con Python 3.12:

1. Instalar lo necesario (versiones con las que se probó):
   ```
   pip install pymupdf==2.2 pyside6-essentials==6.12.1 pyinstaller==6.22.3 mammoth==1.13.1 openpyxl==3.1.5 pillow==13.0.0 pyhanko==0.38.2 pyhanko-certvalidator==0.33.1 tzdata
   ```
2. Probar sin compilar: `python olivia_pdf.py`
3. Armar el programa: `pyinstaller --noconfirm --clean "Olivia PDF.spec"` → queda en `dist\Olivia PDF.exe`
4. Armar el instalador (NSIS 3): `makensis instalador\olivia.nsi` → `Instalar Olivia 2.3.exe`

Los ejecutables no se guardan en el repositorio (pesan mucho); se arman con los pasos de arriba.

**Prueba rápida del .exe sin abrir ventanas** (PowerShell):
```powershell
$env:OLIVIA_SELFTEST="C:\prueba"; $env:OLIVIA_SELFTEST_21="C:\un escaneado.pdf"
& ".\dist\Olivia PDF.exe" "C:\un pdf de 4 páginas o más.pdf"
```
Deja el resultado en `C:\prueba.txt`.

**Para probar el escáner sin escáner:** `OLIVIA_ESCANER_PRUEBA=1` hace aparecer un escáner simulado.

## Integración con Corto Suite

Al instalarse, Olivia se registra en
`HKLM\Software\the empire\Corto Suite\Complementos\olivia` y en
`C:\ProgramData\the empire\Corto Suite\complementos\olivia.json`, con el ejecutable, el proceso, las imágenes para
la barra, los tipos de archivo que abre y el orden. Al desinstalarla, ambos se borran.

## Palabras que aparecen aquí

- **Repositorio:** la carpeta del proyecto guardada en GitHub, con todo su historial de cambios.
- **Compilar:** convertir el código en el programa `.exe` que se instala.
- **OCR:** reconocer el texto de una imagen para poder buscarlo y copiarlo.
- **PDF/A:** versión de PDF pensada para guardar documentos durante muchos años.
- **WIA:** la forma estándar en que Windows habla con escáneres.
- **Firma digital:** sello matemático sobre el documento; si cambia una letra, deja de coincidir.

---

<p align="center">© 2026 the empire · Todos los derechos reservados<br>
Concepto: Miguel Rincón · Desarrollo: the empire Labs</p>
