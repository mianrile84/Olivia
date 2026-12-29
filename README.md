<p align="center">
  <img src="assets/olivia.png" alt="Olivia" width="220">
</p>

<h1 align="center">OLIVIA <sub><i>pdf</i></sub></h1>

<p align="center"><b>Tus páginas, en orden.</b><br>
Complemento independiente de Corto Suite · un producto de the empire</p>

> **Código abierto.** El código está bajo AGPL-3.0; el personaje y las ilustraciones, bajo CC BY 4.0
> (libres, mencionando al autor). Ver [LICENCIA.md](LICENCIA.md).
>
> **Descargar para Windows:** [Instalar-Olivia-Windows.exe](https://github.com/mianrile84/Olivia/releases/latest/download/Instalar-Olivia-Windows.exe)
> (siempre la última versión). También están el `.zip` del instalador y la versión portable en [Releases](../../releases).
> macOS, iOS y más plataformas: próximamente.

---

## Qué es

Olivia es una aplicación de escritorio para Windows que organiza, edita, firma y escanea documentos PDF.
Todo pasa en el equipo: sin nube, sin cuentas y sin inteligencia artificial.

Funciona sola o como complemento de **Corto Suite**: si la suite está instalada, Olivia aparece en su barra
flotante. Su personaje es Olivia, una gata tuxedo kunoichi, con el look de la suite (papel washi, tinta sumi,
bermellón, oro y cerezo profundo), en modo claro y oscuro.

## Qué hace (versión 2.4.1)

| Área | Funciones |
|---|---|
| **Páginas** | Miniaturas, quitar, insertar, girar, reordenar, duplicar, dividir, buscar, exportar la selección, copiar y pegar entre pestañas, «Enviar a» · recortar márgenes, numerar, encabezado y pie |
| **Documentos** | Word y Excel a PDF (también carpetas), unir una carpeta en un solo PDF, comparar dos versiones lado a lado |
| **Conversión** | Comprimir con tres niveles y peso estimado, PDF a imágenes, reconocer texto (OCR) en español e inglés |
| **Edición** | Resaltar, subrayar, tachar, notas, comentarios, dibujo, recuadros, texto nuevo, corregir una línea, llenar formularios |
| **Firmas** | Mis firmas (protegidas con PIN y con la cuenta de Windows), certificado propio, firma digital del documento, ver firmas |
| **Seguridad** | Contraseña y permisos (AES de 256 bits), quitar metadatos, tachar datos sensibles de verdad |
| **Escanear** | Escáneres de Windows (probado con el modelo de Canon PIXMA G2160 en simulación), vista previa, áreas, varias páginas, a PDF (sigue en Olivia) o a JPG / PNG / TIFF / BMP |
| **Revista web** | Exportar como revista para internet: revista abierta con páginas que giran en computador, página por página con el dedo en celular, versiones escritorio / celular / ligera que se eligen solas según pantalla y conexión, buscar, índice, lupa, compartir y descargar configurables; carpeta para el servidor o un solo .html |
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
revista.py           Revista web: páginas en tres calidades, texto, enlaces y el paquete para publicar
assets/revista/      El visor de la revista (HTML, CSS y JavaScript hechos a mano, sin librerías)
assets/              Ilustraciones de Olivia, logo, tipografías y datos del OCR
instalador/          Instalador de Windows (NSIS) e imágenes de la barra de Corto Suite
pruebas/             Baterías de pruebas automáticas
pdf-de-prueba/       PDF reales para probar cada función a mano
Olivia PDF.spec      Receta para armar el .exe (PyInstaller)
version.txt          Datos de versión del .exe
```

## Cómo compilar

En Windows 10 u 11 de 64 bits, con Python 3.12:

1. Instalar lo necesario (versiones con las que se probó): `pip install -r requirements.txt`
2. Probar sin compilar: `python olivia_pdf.py`
3. Armar el programa: `pyinstaller --noconfirm --clean "Olivia PDF.spec"` → queda en `dist\Olivia PDF.exe`
4. Armar el instalador (NSIS 3): `makensis instalador\olivia.nsi` → `Instalar Olivia 2.4.1.exe`

Los ejecutables no se guardan en el repositorio (pesan mucho). GitHub los arma solo con cada cambio
(ver `.github/workflows/compilar.yml`). Al publicar una versión con una etiqueta `v…`, los sube a Releases en `.zip`.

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

## Si Windows muestra un aviso al instalar

Mientras la firma de código queda activa, Windows puede mostrar «Windows protegió su PC». Es normal en programas
nuevos: toca **Más información** y luego **Ejecutar de todas formas**. Para comprobar que el archivo es el original,
compara su huella con la de `SHA256.txt` (en PowerShell: `Get-FileHash .\Instalar-Olivia-Windows.exe`).

## Política de firma de código

Los programas de Windows que se publican en Releases se compilan desde este repositorio con GitHub Actions.
La firma de código es gratuita, la provee [SignPath.io](https://about.signpath.io) y el certificado lo emite
[SignPath Foundation](https://signpath.org). Los detalles están en [FIRMA-DE-CODIGO.md](FIRMA-DE-CODIGO.md).

- **Autor y aprobador de las versiones:** Miguel Ángel Rincón León ([@mianrile84](https://github.com/mianrile84)).
- **Privacidad:** Olivia no envía información a ninguna parte. No se conecta a internet, no tiene cuentas
  y no recoge datos de uso. Todo pasa en el equipo de quien la usa.

## Las huellas

En varios archivos del código hay dibujos de Olivia en ASCII y marcas `ᓚᘏᗢ` con la firma del autor.
Son parte de la obra: la licencia pide conservarlas (ver [LICENCIA.md](LICENCIA.md)).

## Palabras que aparecen aquí

- **Repositorio:** la carpeta del proyecto guardada en GitHub, con todo su historial de cambios.
- **Compilar:** convertir el código en el programa `.exe` que se instala.
- **OCR:** reconocer el texto de una imagen para poder buscarlo y copiarlo.
- **PDF/A:** versión de PDF pensada para guardar documentos durante muchos años.
- **WIA:** la forma estándar en que Windows habla con escáneres.
- **Firma digital:** sello matemático sobre el documento; si cambia una letra, deja de coincidir.
- **Firma de código:** el mismo sello, pero sobre el programa: Windows muestra quién lo publicó y que nadie lo alteró.
- **AGPL / CC BY:** licencias abiertas. La primera es para el código; la segunda, para el arte y exige mencionar al autor.
- **Release:** una versión publicada en GitHub, con sus archivos para descargar.

---

<p align="center">ᓚᘏᗢ<br>
Olivia · hecha a mano por <b>MIGUEL CODE</b> · Miguel Ángel Rincón León · @mianrile<br>
© 2026 · código AGPL-3.0 · arte CC BY 4.0 · un producto de the empire</p>
