; Instalador de Olivia — complemento independiente de Corto Suite
; ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
;  huella · Olivia · hecha a mano por MIGUEL CODE
;         /\_/\       I N S T A L A D O R   D E   O L I V I A
;        ( -.- )      complemento de Corto Suite
;         > ^ <       MIGUEL CODE - Miguel Angel Rincon Leon - @mianrile
;        /|###|\      the empire - 2026
;       (_|###|_)~>
;  Miguel Ángel Rincón León · @mianrile · mianrile.com
;  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
; ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
; Un producto de the empire
Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "WordFunc.nsh"
!define SUITEKEY "Software\the empire\Corto Suite\Complementos\olivia"

!define APPNAME "Olivia"
!define APPFULL "Olivia PDF"
!define COMPANY "the empire"
!define VERSION "2.4.1"
!define EXE "Olivia PDF.exe"
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\OliviaPDF"

Name "${APPNAME} ${VERSION}"
OutFile "..\Instalar Olivia 2.4.1.exe"
InstallDir "$PROGRAMFILES64\the empire\Olivia"
InstallDirRegKey HKLM "Software\the empire\Olivia" "Ruta"
RequestExecutionLevel admin
BrandingText "Olivia · un producto de the empire"
SetCompressor /SOLID lzma

VIProductVersion "2.3.0.0"
VIAddVersionKey "ProductName" "Olivia"
VIAddVersionKey "CompanyName" "the empire"
VIAddVersionKey "FileDescription" "Instalador de Olivia (complemento de Corto Suite)"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "© 2026 Miguel Rincón y the empire. Código abierto AGPL-3.0."

!define MUI_ICON "..\olivia.ico"
!define MUI_UNICON "..\olivia.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "welcome.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "welcome.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "header.bmp"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Bienvenido a Olivia"
!define MUI_WELCOMEPAGE_TEXT "Olivia organiza las páginas de tus PDF: quita, pon, ordena, saca páginas a un PDF aparte, convierte Word y Excel, reduce el peso, imprime, firma, escanea y convierte tus PDF en revistas web.$\r$\n$\r$\nEs un complemento de Corto Suite: funciona por su cuenta y, si tienes la suite, aparece en su barra flotante.$\r$\n$\r$\nUn producto de the empire · concepto: Miguel Rincón · desarrollo: the empire Labs."
!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Abrir Olivia ahora"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"

Function .onInit
  SetRegView 64
FunctionEnd

Function un.onInit
  SetRegView 64
FunctionEnd

Section "Olivia (obligatorio)" SecMain
  SectionIn RO
  SetOutPath "$INSTDIR"
  File "..\dist\${EXE}"
  File /oname=olivia.ico "..\olivia.ico"
  ; Imágenes para la barra flotante de Corto Suite
  SetOutPath "$INSTDIR\barra"
  File /oname=olivia_cabeza.png "barra_cabeza.png"
  File /oname=olivia_cuerpo.png "barra_cuerpo.png"
  SetOutPath "$INSTDIR"
  ; ---- Registro como complemento de Corto Suite (la barra lo descubre aquí) ----
  ${WordReplace} "$INSTDIR" "\" "\\" "+" $R0
  WriteRegStr HKLM "${SUITEKEY}" "Id" "olivia"
  WriteRegStr HKLM "${SUITEKEY}" "Nombre" "Olivia"
  WriteRegStr HKLM "${SUITEKEY}" "Tipo" "complemento"
  WriteRegStr HKLM "${SUITEKEY}" "Descripcion" "Organizador de páginas PDF"
  WriteRegStr HKLM "${SUITEKEY}" "Version" "${VERSION}"
  WriteRegStr HKLM "${SUITEKEY}" "Ejecutable" "$INSTDIR\${EXE}"
  WriteRegStr HKLM "${SUITEKEY}" "Proceso" "${EXE}"
  WriteRegStr HKLM "${SUITEKEY}" "IconoBarra" "$INSTDIR\barra\olivia_cabeza.png"
  WriteRegStr HKLM "${SUITEKEY}" "ImagenPersonaje" "$INSTDIR\barra\olivia_cuerpo.png"
  WriteRegStr HKLM "${SUITEKEY}" "Ico" "$INSTDIR\olivia.ico"
  WriteRegStr HKLM "${SUITEKEY}" "Abre" ".pdf;.docx;.doc;.docm;.rtf;.odt;.xlsx;.xls;.xlsm;.ods;.csv"
  WriteRegStr HKLM "${SUITEKEY}" "Argumentos" '"%1"'
  WriteRegDWORD HKLM "${SUITEKEY}" "AceptaSoltar" 1
  WriteRegDWORD HKLM "${SUITEKEY}" "UnaVentana" 1
  WriteRegDWORD HKLM "${SUITEKEY}" "Orden" 8
  WriteRegStr HKLM "${SUITEKEY}" "Manifiesto" "$COMMONPROGRAMDATA\the empire\Corto Suite\complementos\olivia.json"
  ; Manifiesto JSON (misma información, para leerlo como archivo)
  CreateDirectory "$COMMONPROGRAMDATA\the empire\Corto Suite\complementos"
  FileOpen $9 "$COMMONPROGRAMDATA\the empire\Corto Suite\complementos\olivia.json" w
  FileWrite $9 '{$\r$\n'
  FileWrite $9 '  "id": "olivia",$\r$\n'
  FileWrite $9 '  "nombre": "Olivia",$\r$\n'
  FileWrite $9 '  "tipo": "complemento",$\r$\n'
  FileWrite $9 '  "descripcion": "Organizador de paginas PDF",$\r$\n'
  FileWrite $9 '  "version": "${VERSION}",$\r$\n'
  FileWrite $9 '  "ejecutable": "$R0\\${EXE}",$\r$\n'
  FileWrite $9 '  "proceso": "${EXE}",$\r$\n'
  FileWrite $9 '  "icono_barra": "$R0\\barra\\olivia_cabeza.png",$\r$\n'
  FileWrite $9 '  "imagen_personaje": "$R0\\barra\\olivia_cuerpo.png",$\r$\n'
  FileWrite $9 '  "ico": "$R0\\olivia.ico",$\r$\n'
  FileWrite $9 '  "abre": [".pdf", ".docx", ".doc", ".docm", ".rtf", ".odt", ".xlsx", ".xls", ".xlsm", ".ods", ".csv"],$\r$\n'
  FileWrite $9 '  "argumentos": "\"%1\"",$\r$\n'
  FileWrite $9 '  "acepta_soltar": true,$\r$\n'
  FileWrite $9 '  "una_ventana": true,$\r$\n'
  FileWrite $9 '  "orden": 8$\r$\n'
  FileWrite $9 '}$\r$\n'
  FileClose $9
  WriteRegStr HKLM "Software\the empire\Olivia" "Ruta" "$INSTDIR"
  WriteUninstaller "$INSTDIR\Desinstalar Olivia.exe"
  ; Menú Inicio (junto a Corto Suite, en la carpeta de the empire)
  CreateDirectory "$SMPROGRAMS\the empire"
  CreateShortcut "$SMPROGRAMS\the empire\Olivia.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\olivia.ico"
  CreateShortcut "$SMPROGRAMS\the empire\Desinstalar Olivia.lnk" "$INSTDIR\Desinstalar Olivia.exe"
  ; Agregar o quitar programas
  WriteRegStr HKLM "${REGKEY}" "DisplayName" "Olivia — organizador de PDF"
  WriteRegStr HKLM "${REGKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${REGKEY}" "Publisher" "${COMPANY}"
  WriteRegStr HKLM "${REGKEY}" "DisplayIcon" "$INSTDIR\olivia.ico"
  WriteRegStr HKLM "${REGKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${REGKEY}" "UninstallString" '"$INSTDIR\Desinstalar Olivia.exe"'
  WriteRegStr HKLM "${REGKEY}" "URLInfoAbout" "https://theempire.tech"
  WriteRegDWORD HKLM "${REGKEY}" "NoModify" 1
  WriteRegDWORD HKLM "${REGKEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKLM "${REGKEY}" "EstimatedSize" "$0"
  ; Aparece en «Abrir con» para PDF, Word y Excel (no cambia el programa predeterminado)
  WriteRegStr HKLM "Software\Classes\Applications\${EXE}\shell\open\command" "" '"$INSTDIR\${EXE}" "%1"'
  WriteRegStr HKLM "Software\Classes\Applications\${EXE}" "FriendlyAppName" "Olivia"
  WriteRegStr HKLM "Software\Classes\.pdf\OpenWithList\${EXE}" "" ""
  WriteRegStr HKLM "Software\Classes\.docx\OpenWithList\${EXE}" "" ""
  WriteRegStr HKLM "Software\Classes\.xlsx\OpenWithList\${EXE}" "" ""
SectionEnd

Section "Acceso directo en el escritorio" SecDesk
  CreateShortcut "$DESKTOP\Olivia.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\olivia.ico"
SectionEnd

LangString DESC_Main ${LANG_SPANISH} "El programa Olivia, el menú Inicio y la opción «Abrir con» para PDF, Word y Excel."
LangString DESC_Desk ${LANG_SPANISH} "Un acceso directo a Olivia en el escritorio."
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} $(DESC_Main)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesk} $(DESC_Desk)
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  Delete "$INSTDIR\${EXE}"
  Delete "$INSTDIR\olivia.ico"
  Delete "$INSTDIR\barra\olivia_cabeza.png"
  Delete "$INSTDIR\barra\olivia_cuerpo.png"
  RMDir "$INSTDIR\barra"
  ; deja de aparecer en la barra de Corto Suite
  DeleteRegKey HKLM "${SUITEKEY}"
  Delete "$COMMONPROGRAMDATA\the empire\Corto Suite\complementos\olivia.json"
  RMDir "$COMMONPROGRAMDATA\the empire\Corto Suite\complementos"
  Delete "$INSTDIR\Desinstalar Olivia.exe"
  RMDir "$INSTDIR"
  RMDir "$PROGRAMFILES64\the empire"
  Delete "$SMPROGRAMS\the empire\Olivia.lnk"
  Delete "$SMPROGRAMS\the empire\Desinstalar Olivia.lnk"
  RMDir "$SMPROGRAMS\the empire"
  Delete "$DESKTOP\Olivia.lnk"
  DeleteRegKey HKLM "${REGKEY}"
  DeleteRegKey HKLM "Software\the empire\Olivia"
  DeleteRegKey HKLM "Software\Classes\Applications\${EXE}"
  DeleteRegKey HKLM "Software\Classes\.pdf\OpenWithList\${EXE}"
  DeleteRegKey HKLM "Software\Classes\.docx\OpenWithList\${EXE}"
  DeleteRegKey HKLM "Software\Classes\.xlsx\OpenWithList\${EXE}"
SectionEnd
