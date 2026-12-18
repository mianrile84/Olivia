# Componentes de terceros

Olivia usa estos componentes. Cada uno conserva su licencia; si en algún momento Olivia se distribuye fuera de
las pruebas, hay que revisar y cumplir estas condiciones (en especial la de PyMuPDF).

| Componente | Para qué | Licencia |
|---|---|---|
| PyMuPDF / MuPDF (incluye Tesseract) | Leer, editar y guardar PDF; OCR | AGPL 3.0 o licencia comercial de Artifex |
| Datos de Tesseract (tessdata_fast: spa, eng) | Reconocer texto en español e inglés | Apache 2.0 |
| Qt / PySide6 | Ventanas e interfaz | LGPL 3.0 |
| Pillow | Imágenes | MIT-CMU (HPND) |
| pyHanko, pyhanko-certvalidator | Firma digital PAdES y verificación | MIT |
| cryptography | Cifrado del almacén de firmas y certificados | Apache 2.0 / BSD |
| mammoth | Word a HTML (conversor integrado) | BSD 2 |
| openpyxl | Excel (conversor integrado) | MIT |
| PyInstaller | Armar el .exe | GPL 2.0 con excepción para programas empaquetados |
| NSIS | Instalador de Windows | zlib/libpng |
| Zen Kaku Gothic New, Shippori Mincho B1 | Tipografías de la suite | SIL Open Font License 1.1 |
| Great Vibes, Allura | Letra manuscrita de la firma escrita | SIL Open Font License 1.1 |

**Ojo con PyMuPDF:** su licencia gratuita es AGPL. Mientras Olivia sea privada y de uso interno no hay problema,
pero si se va a entregar a otras personas hay que elegir entre publicar el código bajo AGPL o comprar la licencia
comercial a Artifex.
