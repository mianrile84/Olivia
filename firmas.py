# -*- coding: utf-8 -*-
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  huella · Olivia · hecha a mano por MIGUEL CODE
#                                    |
#               /\_/\        ✿       |        F I R M A S
#              ( ◒_◒ )  ______      _|_       mi firma, mi PIN, mi certificado
#            __/ >▾< \_/     /======| |======
#           / ▓▓▓▓▓▓▓▓▓▓▓▓▓▓/       |_|       una kunoichi no deja huellas…
#          |  ▓▓▓▓ ✿ ▓▓▓▓  |                  …salvo esta:
#           \ ▓▓▓▓▓▓▓▓▓▓▓▓ /
#            (__)      (__)                   MIGUEL CODE · Miguel Ángel Rincón León · @mianrile
#  Miguel Ángel Rincón León · @mianrile · mianrile.com
#  concepto y personaje: Miguel Rincón · the empire Labs · Bogotá, 2026
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
Olivia 2.2 — firmas electrónicas (sin interfaz).

- «Mis firmas»: imágenes de firma guardadas en la sesión de Windows del usuario
  (%APPDATA%\\the empire\\Olivia\\firmas). Cada archivo va cifrado dos veces: con una clave
  que sale del PIN personal y con la protección de datos de Windows (DPAPI), que lo ata a
  esa cuenta de Windows. Sin el PIN no se pueden ver ni usar.
- Certificado propio: al configurar, Olivia crea una «autoridad personal» y un certificado
  de firma a nombre del usuario. Con él firma los PDF de forma digital (PAdES): los lectores
  muestran el documento como firmado y avisan si alguien lo cambia después.
- Todo es local. No hay nube, cuentas ni sellos de tiempo de terceros.
"""
import base64
import datetime
import io
import json
import os
import secrets
import sys
import time

import pymupdf

import herramientas

VERSION_ALMACEN = 1
INTENTOS_ANTES_DE_ESPERAR = 5


class PinIncorrecto(Exception):
    pass


class Bloqueado(Exception):
    def __init__(self, segundos):
        super().__init__(f"Demasiados intentos. Espera {segundos} segundos.")
        self.segundos = segundos


# ---------------------------------------------------------------------------
# Dónde se guarda
# ---------------------------------------------------------------------------
def carpeta_por_defecto():
    if os.environ.get("OLIVIA_FIRMAS"):
        return os.environ["OLIVIA_FIRMAS"]
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "the empire", "Olivia", "firmas")


# ---------------------------------------------------------------------------
# Protección de Windows (DPAPI): ata los datos a la cuenta de Windows del usuario
# ---------------------------------------------------------------------------
_ENTROPIA = b"Olivia \xc2\xb7 the empire \xc2\xb7 firmas"


def _dpapi(data, proteger):
    if not sys.platform.startswith("win"):
        return data
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def blob(b):
        buf = ctypes.create_string_buffer(b, len(b))
        return BLOB(len(b), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    entrada, _b1 = blob(data)
    ent, _b2 = blob(_ENTROPIA)
    salida = BLOB()
    crypt32 = ctypes.windll.crypt32
    f = crypt32.CryptProtectData if proteger else crypt32.CryptUnprotectData
    ok = (f(ctypes.byref(entrada), "Olivia" if proteger else None, ctypes.byref(ent), None, None, 0x1,
            ctypes.byref(salida)) if proteger else
          f(ctypes.byref(entrada), None, ctypes.byref(ent), None, None, 0x1, ctypes.byref(salida)))
    if not ok:
        raise OSError("Windows no pudo " + ("proteger" if proteger else "abrir") + " los datos de la firma "
                      "(¿es otra cuenta de Windows?).")
    try:
        return ctypes.string_at(salida.pbData, salida.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(salida.pbData)


# ---------------------------------------------------------------------------
# Cifrado con el PIN
# ---------------------------------------------------------------------------
def _fernet(pin, sal):
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=390000)
    return Fernet(base64.urlsafe_b64encode(kdf.derive(pin.encode("utf-8"))))


def pin_valido(pin):
    return pin.isdigit() and 4 <= len(pin) <= 8


# ---------------------------------------------------------------------------
# Certificados
# ---------------------------------------------------------------------------
def _crear_certificados(nombre, correo="", cargo=""):
    from cryptography import x509
    from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    ahora = datetime.datetime.now(datetime.timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"Olivia · autoridad personal de {nombre}"[:64]),
                           x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Olivia · the empire")])
    attrs = [x509.NameAttribute(NameOID.COMMON_NAME, nombre[:64])]
    if correo:
        attrs.append(x509.NameAttribute(NameOID.EMAIL_ADDRESS, correo[:128]))
    if cargo:
        attrs.append(x509.NameAttribute(NameOID.ORGANIZATION_NAME, cargo[:64]))
    sujeto = x509.Name(attrs)
    ca = (x509.CertificateBuilder().subject_name(ca_nombre).issuer_name(ca_nombre)
          .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
          .not_valid_before(ahora - datetime.timedelta(minutes=5))
          .not_valid_after(ahora + datetime.timedelta(days=365 * 20))
          .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
          .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
          .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
          .sign(ca_key, hashes.SHA256()))
    b = (x509.CertificateBuilder().subject_name(sujeto).issuer_name(ca_nombre)
         .public_key(key.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(ahora - datetime.timedelta(minutes=5))
         .not_valid_after(ahora + datetime.timedelta(days=365 * 10))
         .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
         .add_extension(x509.KeyUsage(True, True, False, False, False, False, False, False, False), critical=True)
         .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.EMAIL_PROTECTION,
                                               x509.ObjectIdentifier("1.3.6.1.4.1.311.10.3.12")]), critical=False)
         .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
         .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False))
    if correo:
        b = b.add_extension(x509.SubjectAlternativeName([x509.RFC822Name(correo)]), critical=False)
    cert = b.sign(ca_key, hashes.SHA256())
    der = serialization.Encoding.DER
    return {
        "clave": key.private_bytes(der, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()),
        "cert": cert.public_bytes(der),
        "ca": ca.public_bytes(der),
    }
    # la clave de la autoridad no se guarda: solo sirve para emitir este certificado


def huella(der):
    import hashlib
    h = hashlib.sha256(der).hexdigest().upper()
    return ":".join(h[i:i + 2] for i in range(0, 32, 2)) + "…"


def info_certificado(der):
    from cryptography import x509
    c = x509.load_der_x509_certificate(der)
    try:
        desde, hasta = c.not_valid_before_utc, c.not_valid_after_utc
    except AttributeError:
        desde, hasta = c.not_valid_before, c.not_valid_after
    return {"sujeto": c.subject.rfc4514_string(), "emisor": c.issuer.rfc4514_string(),
            "desde": desde, "hasta": hasta, "huella": huella(der)}


# ---------------------------------------------------------------------------
# Almacén y sesión
# ---------------------------------------------------------------------------
# ᓚᘏᗢ  la caja fuerte · huella de MIGUEL CODE (Miguel Ángel Rincón León · @mianrile)
class Almacen:
    def __init__(self, carpeta=None):
        self.carpeta = carpeta or carpeta_por_defecto()

    # --- archivos
    def _ruta(self, nombre):
        return os.path.join(self.carpeta, nombre)

    def _leer_perfil(self):
        with open(self._ruta("perfil.json"), "r", encoding="utf-8") as f:
            return json.load(f)

    def _guardar_perfil(self, p):
        os.makedirs(self.carpeta, exist_ok=True)
        tmp = self._ruta("perfil.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(p, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self._ruta("perfil.json"))

    def existe(self):
        return os.path.exists(self._ruta("perfil.json"))

    def perfil(self):
        return self._leer_perfil() if self.existe() else None

    # --- crear y abrir
    def crear(self, nombre, pin, correo="", cargo=""):
        if not nombre.strip():
            raise ValueError("Escribe tu nombre completo: así aparece en la firma.")
        if not pin_valido(pin):
            raise ValueError("El PIN debe tener entre 4 y 8 números.")
        os.makedirs(self.carpeta, exist_ok=True)
        sal = secrets.token_bytes(16)
        certs = _crear_certificados(nombre.strip(), correo.strip(), cargo.strip())
        perfil = {"version": VERSION_ALMACEN, "nombre": nombre.strip(), "correo": correo.strip(),
                  "cargo": cargo.strip(), "sal": base64.b64encode(sal).decode(),
                  "creado": datetime.datetime.now().isoformat(timespec="seconds"),
                  "firmas": [], "predeterminada": None, "fallos": 0, "espera_hasta": 0}
        f = _fernet(pin, sal)
        perfil["verificador"] = base64.b64encode(_dpapi(f.encrypt(b"olivia-ok"), True)).decode()
        self._guardar_perfil(perfil)
        s = Sesion(self, f)
        s._escribir("certificado.olv", json.dumps({k: base64.b64encode(v).decode() for k, v in certs.items()}).encode())
        with open(self._ruta("mi_autoridad.cer"), "wb") as fh:
            fh.write(certs["ca"])
        return s

    def abrir(self, pin):
        p = self._leer_perfil()
        ahora = time.time()
        if p.get("espera_hasta", 0) > ahora:
            raise Bloqueado(int(p["espera_hasta"] - ahora) + 1)
        f = _fernet(pin, base64.b64decode(p["sal"]))
        try:
            ok = f.decrypt(_dpapi(base64.b64decode(p["verificador"]), False)) == b"olivia-ok"
        except Exception:
            ok = False
        if not ok:
            p["fallos"] = p.get("fallos", 0) + 1
            if p["fallos"] >= INTENTOS_ANTES_DE_ESPERAR:
                p["espera_hasta"] = ahora + 30 * (2 ** (p["fallos"] - INTENTOS_ANTES_DE_ESPERAR))
            self._guardar_perfil(p)
            raise PinIncorrecto(f"PIN incorrecto ({p['fallos']} intento{'s' if p['fallos'] != 1 else ''} fallido"
                                f"{'s' if p['fallos'] != 1 else ''}).")
        if p.get("fallos"):
            p["fallos"] = 0
            p["espera_hasta"] = 0
            self._guardar_perfil(p)
        return Sesion(self, f)

    def borrar_todo(self):
        """Empezar de nuevo (por ejemplo, si se olvidó el PIN). Borra firmas y certificado."""
        if not os.path.isdir(self.carpeta):
            return
        for n in os.listdir(self.carpeta):
            if n.endswith((".olv", ".json", ".tmp", ".cer")):
                try:
                    os.remove(self._ruta(n))
                except OSError:
                    pass

    def autoridad(self):
        """Certificado público de la autoridad personal (para confiar en las propias firmas)."""
        p = self._ruta("mi_autoridad.cer")
        if os.path.exists(p):
            with open(p, "rb") as f:
                return f.read()
        return None


class Sesion:
    """Almacén abierto con el PIN. Mientras exista, se pueden ver y usar las firmas."""
    def __init__(self, almacen, fernet):
        self.almacen = almacen
        self._f = fernet

    # --- cifrado de archivos
    def _escribir(self, nombre, data):
        token = _dpapi(self._f.encrypt(data), True)
        ruta = self.almacen._ruta(nombre)
        with open(ruta + ".tmp", "wb") as fh:
            fh.write(b"OLV1" + token)
        os.replace(ruta + ".tmp", ruta)

    def _leer(self, nombre):
        with open(self.almacen._ruta(nombre), "rb") as fh:
            raw = fh.read()
        if raw[:4] != b"OLV1":
            raise ValueError("Archivo de firma dañado.")
        return self._f.decrypt(_dpapi(raw[4:], False))

    # --- datos
    def perfil(self):
        return self.almacen._leer_perfil()

    def firmas(self):
        return list(self.perfil().get("firmas", []))

    def predeterminada(self):
        p = self.perfil()
        ids = [f["id"] for f in p.get("firmas", [])]
        return p.get("predeterminada") if p.get("predeterminada") in ids else (ids[0] if ids else None)

    def imagen(self, fid):
        return self._leer(f"firma_{fid}.olv")

    def agregar(self, nombre, png, tipo=""):
        fid = secrets.token_hex(6)
        self._escribir(f"firma_{fid}.olv", png)
        p = self.perfil()
        p.setdefault("firmas", []).append({"id": fid, "nombre": nombre.strip() or "Firma", "tipo": tipo,
                                           "creada": datetime.datetime.now().isoformat(timespec="seconds")})
        if not p.get("predeterminada"):
            p["predeterminada"] = fid
        self.almacen._guardar_perfil(p)
        return fid

    def renombrar(self, fid, nombre):
        p = self.perfil()
        for f in p["firmas"]:
            if f["id"] == fid:
                f["nombre"] = nombre.strip() or f["nombre"]
        self.almacen._guardar_perfil(p)

    def predeterminar(self, fid):
        p = self.perfil()
        p["predeterminada"] = fid
        self.almacen._guardar_perfil(p)

    def borrar(self, fid):
        p = self.perfil()
        p["firmas"] = [f for f in p["firmas"] if f["id"] != fid]
        if p.get("predeterminada") == fid:
            p["predeterminada"] = p["firmas"][0]["id"] if p["firmas"] else None
        self.almacen._guardar_perfil(p)
        try:
            os.remove(self.almacen._ruta(f"firma_{fid}.olv"))
        except OSError:
            pass

    def cambiar_pin(self, nuevo):
        if not pin_valido(nuevo):
            raise ValueError("El PIN debe tener entre 4 y 8 números.")
        nombres = ["certificado.olv"] + [f"firma_{f['id']}.olv" for f in self.firmas()]
        datos = {n: self._leer(n) for n in nombres if os.path.exists(self.almacen._ruta(n))}
        p = self.perfil()
        sal = secrets.token_bytes(16)
        self._f = _fernet(nuevo, sal)
        p["sal"] = base64.b64encode(sal).decode()
        p["verificador"] = base64.b64encode(_dpapi(self._f.encrypt(b"olivia-ok"), True)).decode()
        for n, d in datos.items():
            self._escribir(n, d)
        self.almacen._guardar_perfil(p)

    def _certs(self):
        c = json.loads(self._leer("certificado.olv"))
        return {k: base64.b64decode(v) for k, v in c.items()}

    def certificado(self):
        c = self._certs()
        return info_certificado(c["cert"]), c["ca"]

    # --- firmar
    def firmar_pdf(self, data, colocaciones, motivo="Firma del documento", lugar="", cifrado=None, progreso=None):
        """Pone las firmas (imagen + leyenda) y firma digitalmente el PDF. Devuelve los bytes firmados.
        colocaciones: [(índice de página, rect en coordenadas de PyMuPDF sin girar, id de la firma)]."""
        paso = (lambda t: progreso(t)) if progreso else (lambda t: None)
        p = self.perfil()
        nombre = p["nombre"]
        ahora = datetime.datetime.now()
        if tiene_firmas(data, cifrado):
            # ya está firmado: no se toca el contenido (rompería las firmas anteriores);
            # cada firma nueva va en su propio campo, con la imagen como apariencia
            out = data
            for k, (i, rect, fid) in enumerate(colocaciones):
                paso(f"Firmando ({k + 1} de {len(colocaciones)})…")
                out = self._firmar_en_campo(out, nombre, motivo, lugar, i, pymupdf.Rect(rect), fid, cifrado)
            return out
        doc = pymupdf.open(stream=data, filetype="pdf")
        if doc.needs_pass:
            raise ValueError("El documento está cifrado.")
        paso("Poniendo las firmas en las páginas…")
        leyenda = f"Firmado digitalmente por {nombre}\n{ahora:%d/%m/%Y %H:%M}"
        primera = None
        for i, rect, fid in colocaciones:
            page = doc[i]
            png = self.imagen(fid)
            v = herramientas.a_pantalla(page, pymupdf.Rect(rect))
            alto_txt = max(10.0, min(18.0, v.height * 0.22))
            img_v = pymupdf.Rect(v.x0, v.y0, v.x1, v.y1 - alto_txt)
            txt_v = pymupdf.Rect(v.x0, v.y1 - alto_txt, v.x1 + 60, v.y1 + 2)
            poner_imagen(page, img_v, png)
            fname = herramientas._pon_fuente(page, "sans")
            fs = 6.5
            while page.insert_textbox(herramientas.a_pagina(page, txt_v), leyenda, fontname=fname, fontsize=fs,
                                      color=(0.25, 0.23, 0.24), rotate=page.rotation) < 0 and fs > 3:
                fs -= 0.5
            if primera is None:
                primera = (i, pymupdf.Rect(rect))
        m = dict(doc.metadata or {})
        kw = m.get("keywords") or ""
        marca = f"Firmado por {nombre}"
        if marca not in kw:
            m["keywords"] = (kw + "; " if kw else "") + marca
        doc.set_metadata(m)
        caja = None
        if primera is not None:
            pg = doc[primera[0]]
            r = primera[1] * ~pg.transformation_matrix
            r.normalize()
            caja = (round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2))
        base = doc.tobytes(garbage=3, deflate=True, use_objstms=0)
        if cifrado:
            paso("Aplicando la contraseña…")
            base = cifrar_para_firmar(base, cifrado)
        paso("Firmando con tu certificado…")
        return self._firmar_bytes(base, nombre, motivo, lugar, caja, primera[0] if primera else 0, cifrado)

    def _firmante(self):
        from asn1crypto import x509 as ax509, keys as akeys
        from pyhanko.sign import signers
        from pyhanko_certvalidator.registry import SimpleCertificateStore
        c = self._certs()
        cert = ax509.Certificate.load(c["cert"])
        ca = ax509.Certificate.load(c["ca"])
        clave = akeys.PrivateKeyInfo.load(c["clave"])
        return signers.SimpleSigner(signing_cert=cert, signing_key=clave,
                                    cert_registry=SimpleCertificateStore.from_certs([cert, ca]))

    def _firmar_en_campo(self, data, nombre, motivo, lugar, pagina, rect, fid, cifrado):
        """Firma con la imagen dentro del propio campo de firma (para documentos ya firmados)."""
        from PIL import Image
        from pyhanko.sign import signers, fields
        from pyhanko.sign.fields import SigSeedSubFilter
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        from pyhanko.pdf_utils import images, text, layout
        from pyhanko.stamp import TextStampStyle
        doc = pymupdf.open(stream=data, filetype="pdf")
        if doc.needs_pass and cifrado:
            doc.authenticate(cifrado.get("duenio") or cifrado.get("abrir") or "")
        pg = doc[pagina]
        r = rect * ~pg.transformation_matrix
        r.normalize()
        caja = (round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2))
        w = IncrementalPdfFileWriter(io.BytesIO(data), strict=False)
        if cifrado:
            w.encrypt((cifrado.get("duenio") or cifrado.get("abrir") or "").encode("utf-8"))
        existentes = len([1 for _ in fields.enumerate_sig_fields(w.prev)])
        campo = f"Firma Olivia {existentes + 1}"
        img = Image.open(io.BytesIO(self.imagen(fid)))
        caja_txt = None
        fuente = os.path.join(herramientas.RECURSOS, "assets", "fonts", "ZenKakuGothicNew-Regular.ttf")
        try:
            from pyhanko.pdf_utils.font.opentype import GlyphAccumulatorFactory
            caja_txt = text.TextBoxStyle(font=GlyphAccumulatorFactory(fuente), font_size=6)
        except Exception:
            caja_txt = text.TextBoxStyle(font_size=6)
        estilo = TextStampStyle(
            stamp_text="Firmado digitalmente por %(signer)s\n%(ts)s", timestamp_format="%d/%m/%Y %H:%M",
            border_width=0, background=images.PdfImage(img), background_opacity=1.0,
            background_layout=layout.SimpleBoxLayoutRule(
                x_align=layout.AxisAlignment.ALIGN_MIN, y_align=layout.AxisAlignment.ALIGN_MAX,
                margins=layout.Margins(bottom=16), inner_content_scaling=layout.InnerScaling.SHRINK_TO_FIT),
            text_box_style=caja_txt,
            inner_content_layout=layout.SimpleBoxLayoutRule(
                x_align=layout.AxisAlignment.ALIGN_MIN, y_align=layout.AxisAlignment.ALIGN_MIN,
                margins=layout.Margins(0, 0, 0, 0)))
        meta = signers.PdfSignatureMetadata(field_name=campo, reason=motivo or None, location=lugar or None,
                                            name=nombre, md_algorithm="sha256", subfilter=SigSeedSubFilter.PADES)
        ps = signers.PdfSigner(meta, signer=self._firmante(), stamp_style=estilo,
                               new_field_spec=fields.SigFieldSpec(campo, on_page=pagina, box=caja))
        out = io.BytesIO()
        ps.sign_pdf(w, output=out)
        return out.getvalue()

    def _firmar_bytes(self, base, nombre, motivo, lugar, caja, pagina, cifrado):
        from asn1crypto import x509 as ax509, keys as akeys
        from pyhanko.sign import signers, fields
        from pyhanko.sign.fields import SigSeedSubFilter
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        from pyhanko.stamp import TextStampStyle
        from pyhanko_certvalidator.registry import SimpleCertificateStore
        firmante = self._firmante()
        w = IncrementalPdfFileWriter(io.BytesIO(base), strict=False)
        if cifrado:
            w.encrypt((cifrado.get("duenio") or cifrado.get("abrir") or "").encode("utf-8"))
        existentes = len([1 for _ in fields.enumerate_sig_fields(w.prev)])
        campo = f"Firma Olivia {existentes + 1}"
        meta = signers.PdfSignatureMetadata(field_name=campo, reason=motivo or None, location=lugar or None,
                                            name=nombre, md_algorithm="sha256",
                                            subfilter=SigSeedSubFilter.PADES)
        spec = None
        if caja:
            spec = fields.SigFieldSpec(campo, on_page=pagina, box=caja)
        estilo = TextStampStyle(stamp_text=" ", border_width=0)
        ps = signers.PdfSigner(meta, signer=firmante, stamp_style=estilo, new_field_spec=spec)
        out = io.BytesIO()
        ps.sign_pdf(w, output=out)
        return out.getvalue()


def cifrar_para_firmar(data, seg):
    """Cifra con AES-256 de forma que después se pueda firmar sobre el archivo cifrado."""
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.pdf_utils.writer import copy_into_new_writer
    from pyhanko.pdf_utils.crypt import StandardSecurityHandler
    from pyhanko.pdf_utils.crypt.permissions import StandardPermissions as SP
    p = seg.get("permisos") or {}
    perms = SP.ALLOW_ASSISTIVE_TECHNOLOGY | SP.TOLERATE_MISSING_PDF_MAC
    if p.get("imprimir", True):
        perms |= SP.ALLOW_PRINTING | SP.ALLOW_HIGH_QUALITY_PRINTING
    if p.get("copiar", True):
        perms |= SP.ALLOW_CONTENT_EXTRACTION
    if p.get("modificar", True):
        perms |= SP.ALLOW_MODIFICATION_GENERIC | SP.ALLOW_REASSEMBLY
    if p.get("anotar", True):
        perms |= SP.ALLOW_ANNOTS_FORM_FILLING | SP.ALLOW_FORM_FILLING
    duenio = seg.get("duenio") or seg.get("abrir") or ""
    w = copy_into_new_writer(PdfFileReader(io.BytesIO(data), strict=False))
    sh = StandardSecurityHandler.build_from_pw(duenio, seg.get("abrir") or "", perms=perms, pdf_mac=False)
    w._assign_security_handler(sh)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def poner_imagen(page, rect_pantalla, png):
    """Imagen derecha para quien lee, aunque la página esté girada."""
    page.insert_image(herramientas.a_pagina(page, rect_pantalla), stream=png, keep_proportion=True,
                      rotate=page.rotation, overlay=True)


# ---------------------------------------------------------------------------
# Verificar
# ---------------------------------------------------------------------------
def tiene_firmas(data, cifrado=None):
    try:
        d = pymupdf.open(stream=data, filetype="pdf")
        if d.needs_pass and cifrado:
            d.authenticate(cifrado.get("duenio") or cifrado.get("abrir") or "")
        if d.needs_pass and d.is_encrypted:
            return False
        for p in d:
            for w in p.widgets():
                if w.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE and d.xref_get_key(w.xref, "V")[0] != "null":
                    return True
        return False
    except Exception:
        return False


def verificar(data, autoridad=None, password=None):
    """Revisa cada firma digital del PDF. Devuelve [{campo, firmante, fecha, intacta, todo_el_documento,
    tuya, de_confianza, motivo, lugar, detalle}]."""
    from asn1crypto import x509 as ax509
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import validate_pdf_signature
    from pyhanko.sign.validation.status import SignatureCoverageLevel
    from pyhanko_certvalidator import ValidationContext
    import logging
    logging.getLogger("pyhanko").setLevel(logging.CRITICAL)
    logging.getLogger("pyhanko_certvalidator").setLevel(logging.CRITICAL)
    r = PdfFileReader(io.BytesIO(data), strict=False)
    if r.encrypted and password:
        r.decrypt(password.encode("utf-8"))
    raices = [ax509.Certificate.load(autoridad)] if autoridad else []
    out = []
    for s in r.embedded_signatures:
        item = {"campo": s.field_name, "firmante": "", "fecha": None, "intacta": False, "todo_el_documento": False,
                "tuya": False, "de_confianza": False, "motivo": "", "lugar": "", "detalle": ""}
        try:
            cert = s.signer_cert
            item["firmante"] = cert.subject.native.get("common_name", "")
            item["tuya"] = bool(raices) and cert.issuer == raices[0].subject
            sd = s.sig_object
            item["motivo"] = str(sd.get("/Reason", "") or "")
            item["lugar"] = str(sd.get("/Location", "") or "")
            st = validate_pdf_signature(s, ValidationContext(trust_roots=raices, allow_fetching=False))
            item["intacta"] = bool(st.intact and st.valid)
            item["de_confianza"] = bool(st.trusted)
            item["fecha"] = st.signer_reported_dt
            item["todo_el_documento"] = st.coverage == SignatureCoverageLevel.ENTIRE_FILE
            if not item["todo_el_documento"] and st.intact:
                try:
                    from pyhanko.sign.diff_analysis import ModificationLevel
                    if st.modification_level == ModificationLevel.OTHER or st.docmdp_ok is False:
                        item["detalle"] = "El documento cambió después de esta firma."
                        item["intacta"] = False
                    else:
                        item["detalle"] = "Después se agregaron otras firmas (eso es normal)."
                except Exception:
                    pass
        except Exception as ex:
            item["detalle"] = str(ex)[:200]
        out.append(item)
    return out
