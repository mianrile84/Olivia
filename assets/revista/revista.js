/* ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
 *  huella · Olivia · hecha a mano por MIGUEL CODE
 *         /\_/\        V I S O R   D E   R E V I S T A
 *        ( ◒.◒ )       pasa la página, que yo te miro
 *         > ▾ <        computador: revista abierta · celular: una página que se voltea
 *        /▓▓▓▓▓\  ✿    sin librerías, sin nube, sin cuentas
 *  Miguel Ángel Rincón León · @mianrile · mianrile.com · the empire · 2026
 *  Código AGPL-3.0 · github.com/mianrile84/olivia
 * ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ */
(function () {
  'use strict';

  var CFG = null, DAT = null, TXT = null, iniciado = false;
  window.OliviaConfig = function (c) { CFG = c || {}; intentar(); };
  window.OliviaPaginas = function (d) { DAT = d; intentar(); };
  window.OliviaTexto = function (t) { TXT = t; if (iniciado) textoListo(); };
  window.addEventListener('load', function () { if (DAT && !CFG) { CFG = {}; intentar(); } });

  function intentar() {
    if (!CFG || !DAT || iniciado) return;
    iniciado = true;
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
    else iniciar();
  }

  // ---------------------------------------------------------------- utilidades
  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  function $(s, r) { return (r || document).querySelector(s); }
  function pad3(n) { return ('00' + n).slice(-3); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function norm(s) { return String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function guardar(k, v) { try { localStorage.setItem('olivia-revista:' + k, JSON.stringify(v)); } catch (e) { } }
  function leer(k, d) { try { var v = localStorage.getItem('olivia-revista:' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }
  var reducido = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  // colores: que el botón principal siempre se vea, sea cual sea el color elegido
  function rgb(hex) {
    var m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(hex || '').trim());
    if (!m) return null;
    var h = m[1].length === 3 ? m[1].replace(/(.)/g, '$1$1') : m[1];
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  function lum(c) {
    var f = c.map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2];
  }
  function mezclar(c, d, t) { return c.map(function (v, i) { return Math.round(v + (d[i] - v) * t); }); }
  function hex(c) { return '#' + c.map(function (v) { return ('0' + v.toString(16)).slice(-2); }).join(''); }
  function contraste(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function acentoPara(tema) {
    var c = rgb(CFG.acento) || [158, 42, 58];
    var fondo = tema === 'oscuro' ? [31, 27, 30] : [251, 249, 245];
    var hacia = tema === 'oscuro' ? [255, 255, 255] : [0, 0, 0];
    var t = 0;
    while (contraste(c, fondo) < 3 && t < 0.9) { t += 0.08; c = mezclar(rgb(CFG.acento) || [158, 42, 58], hacia, t); }
    var texto = contraste(c, [255, 255, 255]) >= contraste(c, [20, 18, 20]) ? '#ffffff' : '#141214';
    return { acento: hex(c), texto: texto };
  }

  var IC = {
    indice: '<path d="M4 6h16M4 12h16M4 18h10"/>',
    miniaturas: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    buscar: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
    acercar: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2M11 8v6M8 11h6"/>',
    alejar: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2M8 11h6"/>',
    restablecer: '<path d="M4 12a8 8 0 1 0 2.4-5.7"/><path d="M4 4v4.5h4.5"/>',
    compartir: '<circle cx="18" cy="5.5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><path d="m8.2 10.8 7.6-4.1M8.2 13.2l7.6 4.1"/>',
    descargar: '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5"/><path d="M5 19h14"/>',
    imprimir: '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="8" rx="2"/><path d="M7 14h10v7H7z"/>',
    pantalla: '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    salirPantalla: '<path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5"/>',
    ajustes: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
    mas: '<circle cx="5" cy="12" r="1.6" fill="currentColor"/><circle cx="12" cy="12" r="1.6" fill="currentColor"/><circle cx="19" cy="12" r="1.6" fill="currentColor"/>',
    cerrar: '<path d="M6 6l12 12M18 6 6 18"/>',
    ant: '<path d="m15 5-7 7 7 7"/>',
    sig: '<path d="m9 5 7 7-7 7"/>',
    copiar: '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h2"/>'
  };
  function svg(n) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + IC[n] + '</svg>'; }

  // ---------------------------------------------------------------- dispositivo
  // Teléfono: pantalla táctil con el lado corto pequeño, gire como gire.
  function dispositivo() {
    var tactil = window.matchMedia && (matchMedia('(pointer: coarse)').matches || matchMedia('(hover: none)').matches);
    var ua = navigator.userAgent || '';
    var uaMovil = (navigator.userAgentData && navigator.userAgentData.mobile) || /Android.+Mobile|iPhone|iPod|Windows Phone|Mobile Safari/i.test(ua);
    var corto = Math.min(screen.width || innerWidth, screen.height || innerHeight, Math.max(innerWidth, innerHeight));
    var telefono = (uaMovil && corto <= 700) || (tactil && corto <= 600);
    var tablet = !telefono && (tactil || /iPad|Tablet|Android/i.test(ua));
    return { telefono: telefono, tablet: tablet, tactil: !!tactil };
  }

  // ---------------------------------------------------------------- estado
  var R, barra, escenario, marco, libro, pie, deslizador, contador, panel, velo, aviso, vivo, lbZoom;
  var N = 0, pags = [], modo = 'una', vistas = [], vista = 0, animando = false, disp = {};
  var version = 'movil', motivoVersion = '', prefCalidad = 'auto', prefTema = 'auto', prefModo = 'auto';
  var cargadas = {}, medidas = { pw: 0, ph: 0 }, textoPedido = false, lenta = false;
  var Z = { s: 1, x: 0, y: 0 };
  var B = {};

  function iniciar() {
    R = document.getElementById('revista') || document.body.appendChild(el('div'));
    R.id = 'revista';
    pags = DAT.paginas || [];
    N = pags.length;
    disp = dispositivo();
    var clave = (CFG.titulo || 'revista');
    prefCalidad = leer(clave + ':calidad', 'auto');
    prefTema = leer(clave + ':tema', CFG.tema || 'auto');
    prefModo = leer(clave + ':modo', CFG.modo || 'auto');
    if (CFG.fondo) R.style.setProperty('--fondo-usuario', CFG.fondo);
    R.classList.toggle('es-telefono', disp.telefono);
    R.classList.toggle('es-tactil', disp.tactil);
    aplicarTema();
    construir();
    elegirVersion();
    var p0 = paginaDelHash();
    if (p0 == null) p0 = Math.min(Math.max((CFG.pagina_inicial || 1) - 1, 0), N - 1);
    decidirModo();
    vista = vistaDePagina(p0);
    medir();
    pintar();
    escuchar();
    var primera = $('.pagina img', libro);
    var listo = function () { R.classList.remove('cargando'); };
    if (primera && !primera.complete) { primera.addEventListener('load', listo); primera.addEventListener('error', listo); setTimeout(listo, 3000); }
    else listo();
    if (DAT.texto && !TXT) setTimeout(pedirTexto, 700);
    else if (TXT) textoListo();
    if (!leer('consejo2', false)) {
      setTimeout(function () {
        avisar(modo === 'una' ? 'Desliza o toca los bordes para pasar la página · pellizca para ampliar' : 'Haz clic en una página o usa las flechas del teclado');
        guardar('consejo2', true);
      }, 900);
    }
  }

  // ---------------------------------------------------------------- tema
  function aplicarTema() {
    var t = prefTema;
    if (t === 'auto') t = (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches) ? 'oscuro' : 'claro';
    R.setAttribute('data-tema', t);
    var a = acentoPara(t);
    R.style.setProperty('--acento', a.acento);
    R.style.setProperty('--sobre-acento', a.texto);
    var meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', t === 'oscuro' ? '#141214' : (CFG.acento || '#9E2A3A'));
  }

  // ---------------------------------------------------------------- versión (calidad)
  function hay(v) { return !!(DAT.versiones && DAT.versiones[v]); }
  function elegirVersion() {
    var c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    lenta = !!(c && (c.saveData || /(^|slow-)2g|3g/.test(c.effectiveType || '')));
    var pequena = disp.telefono || Math.min(innerWidth, innerHeight) <= 600;
    var orden, motivo;
    if (lenta) { orden = ['ligera', 'movil', 'escritorio']; motivo = c && c.saveData ? 'ahorro de datos activado' : 'conexión lenta'; }
    else if (pequena) { orden = ['movil', 'ligera', 'escritorio']; motivo = 'pantalla de celular'; }
    else { orden = ['escritorio', 'movil', 'ligera']; motivo = 'pantalla grande'; }
    if (prefCalidad !== 'auto' && hay(prefCalidad)) { version = prefCalidad; motivoVersion = 'elegida por ti'; return; }
    for (var i = 0; i < orden.length; i++) if (hay(orden[i])) { version = orden[i]; motivoVersion = motivo; return; }
    version = Object.keys(DAT.versiones)[0];
    motivoVersion = '';
  }
  var NOMBRE_V = { escritorio: 'Alta (escritorio)', movil: 'Media (celular)', ligera: 'Ligera (conexión lenta)' };

  function urlImg(k, v) {
    var ver = DAT.versiones[v];
    return ver.datos ? ver.datos[k] : ver.carpeta + '/' + pad3(k + 1) + '.webp';
  }
  function mejorVersion() { return hay('escritorio') ? 'escritorio' : (hay('movil') ? 'movil' : 'ligera'); }

  function ponerImagen(img, k, v) {
    img.dataset.k = k;
    v = v || version;
    var clave = v + ':' + k;
    if (hay('ligera') && v !== 'ligera' && !cargadas[clave]) {
      if (!img.src) { img.src = urlImg(k, 'ligera'); img.classList.add('borrosa'); }
      var im = new Image();
      im.decoding = 'async';
      im.onload = function () { cargadas[clave] = 1; if (img.dataset.k == k) { img.src = im.src; img.classList.remove('borrosa'); } };
      im.src = urlImg(k, v);
    } else {
      img.src = urlImg(k, v);
      img.classList.remove('borrosa');
    }
  }
  function precargar(k) {
    if (k < 0 || k >= N) return;
    var clave = version + ':' + k;
    if (cargadas[clave]) return;
    var im = new Image();
    im.onload = function () { cargadas[clave] = 1; };
    im.src = urlImg(k, version);
  }
  // al ampliar, las páginas visibles pasan a la mejor calidad (si la conexión lo permite)
  function mejorarVisibles() {
    var v = mejorVersion();
    if (lenta || v === version) return;
    libro.querySelectorAll('.pagina img').forEach(function (img) {
      if (img.dataset.mejor) return;
      img.dataset.mejor = 1;
      ponerImagen(img, +img.dataset.k, v);
    });
  }

  // ---------------------------------------------------------------- vistas
  function decidirModo() {
    var ancho = innerWidth >= 900 && innerWidth > innerHeight * 1.05 && N > 1 && !disp.telefono;
    var m = prefModo;
    if (disp.telefono) modo = 'una';
    else if (m === 'doble') modo = (innerWidth >= 700 && N > 1) ? 'doble' : 'una';
    else if (m === 'una') modo = 'una';
    else modo = ancho ? 'doble' : 'una';
    vistas = [];
    if (modo === 'una') { for (var i = 0; i < N; i++) vistas.push({ u: i }); }
    else {
      var k = 0;
      if (CFG.portada_sola !== false) { vistas.push({ i: null, d: 0 }); k = 1; }
      for (; k < N; k += 2) vistas.push(k + 1 < N ? { i: k, d: k + 1 } : { i: k, d: null });
    }
    R.setAttribute('data-modo', modo);
  }
  function paginasDe(v) { return v.u != null ? [v.u] : [v.i, v.d].filter(function (x) { return x != null; }); }
  function vistaDePagina(p) {
    for (var i = 0; i < vistas.length; i++) if (paginasDe(vistas[i]).indexOf(p) >= 0) return i;
    return 0;
  }
  function paginaActual() { return paginasDe(vistas[vista])[0]; }

  // ---------------------------------------------------------------- construir la interfaz
  function boton(nombre, etiqueta, accion, cls) {
    var b = el('button', 'btn ' + (cls || ''), svg(nombre) + '<span class="etq">' + etiqueta + '</span>');
    b.type = 'button';
    b.title = etiqueta;
    b.setAttribute('aria-label', etiqueta);
    b.addEventListener('click', function (e) { e.stopPropagation(); accion(b); });
    return b;
  }

  function construir() {
    R.innerHTML = '';
    R.setAttribute('role', 'region');
    R.setAttribute('aria-roledescription', 'revista');
    R.setAttribute('aria-label', CFG.titulo || 'Revista');
    var bt = CFG.botones || {};

    barra = el('header', 'barra');
    var marca = el('div', 'marca');
    if (CFG.logo) { var lg = el('img', 'logo'); lg.src = CFG.logo; lg.alt = ''; marca.appendChild(lg); }
    var tit = el('div', 'titulos');
    var h1 = el('h1', 'titulo', esc(CFG.titulo || 'Revista'));
    h1.title = CFG.titulo || '';
    tit.appendChild(h1);
    if (CFG.autor) tit.appendChild(el('div', 'autor', esc(CFG.autor)));
    marca.appendChild(tit);
    barra.appendChild(marca);
    var acc = el('nav', 'acciones');
    acc.setAttribute('aria-label', 'Herramientas de la revista');
    if (bt.indice !== false && DAT.indice && DAT.indice.length) acc.appendChild(B.indice = boton('indice', 'Índice', function () { abrirPanel('indice'); }, 'secundario'));
    if (bt.miniaturas !== false) acc.appendChild(B.miniaturas = boton('miniaturas', 'Páginas', function () { abrirPanel('miniaturas'); }, 'secundario'));
    if (bt.buscar !== false && (DAT.texto || TXT)) acc.appendChild(B.buscar = boton('buscar', 'Buscar', function () { abrirPanel('buscar'); }, 'secundario'));
    if (bt.descargar !== false && CFG.pdf) acc.appendChild(B.descargar = boton('descargar', 'Descargar PDF', descargar, 'secundario'));
    if (bt.imprimir !== false) acc.appendChild(B.imprimir = boton('imprimir', 'Imprimir', imprimir, 'secundario'));
    acc.appendChild(B.ajustes = boton('ajustes', 'Ajustes', function () { abrirPanel('ajustes'); }, 'secundario'));
    if (bt.compartir !== false) acc.appendChild(B.compartir = boton('compartir', 'Compartir', compartirRapido, 'principal'));
    acc.appendChild(B.mas = boton('mas', 'Más opciones', function () { abrirPanel('mas'); }, 'solo-movil'));
    barra.appendChild(acc);

    escenario = el('main', 'escenario');
    var fa = boton('ant', 'Página anterior', function () { anterior(); }, 'flecha ant');
    var fs = boton('sig', 'Página siguiente', function () { siguiente(); }, 'flecha sig');
    marco = el('div', 'marco');
    libro = el('div', 'libro');
    marco.appendChild(libro);
    escenario.appendChild(fa);
    escenario.appendChild(marco);
    escenario.appendChild(fs);

    pie = el('footer', 'pie');
    var zoomG = el('div', 'grupo-zoom');
    zoomG.setAttribute('role', 'group');
    zoomG.setAttribute('aria-label', 'Tamaño');
    zoomG.appendChild(B.alejar = boton('alejar', 'Alejar', function () { zoomBoton(1 / 1.35); }, 'mini-btn'));
    lbZoom = el('button', 'btn mini-btn lb-zoom', '100%');
    lbZoom.type = 'button';
    lbZoom.title = 'Restablecer el tamaño';
    lbZoom.setAttribute('aria-label', 'Restablecer el tamaño');
    lbZoom.addEventListener('click', function (e) { e.stopPropagation(); restablecerZoom(true); });
    zoomG.appendChild(lbZoom);
    zoomG.appendChild(B.acercar = boton('acercar', 'Acercar', function () { zoomBoton(1.35); }, 'mini-btn'));
    zoomG.appendChild(B.restablecer = boton('restablecer', 'Restablecer', function () { restablecerZoom(true); }, 'mini-btn'));
    deslizador = el('input', 'deslizador');
    deslizador.type = 'range';
    deslizador.min = 1;
    deslizador.setAttribute('aria-label', 'Ir a la página');
    contador = el('span', 'contador');
    pie.appendChild(zoomG);
    pie.appendChild(deslizador);
    pie.appendChild(contador);
    if (bt.pantalla_completa !== false && (document.fullscreenEnabled || document.webkitFullscreenEnabled))
      pie.appendChild(B.pantalla = boton('pantalla', 'Pantalla completa', pantallaCompleta, 'mini-btn'));
    if (CFG.credito !== false) {
      var cr = el('a', 'credito', '<span>ᓚᘏᗢ</span> Hecha con Olivia');
      cr.href = 'https://github.com/mianrile84/olivia';
      cr.target = '_blank';
      cr.rel = 'noopener';
      pie.appendChild(cr);
    }

    velo = el('div', 'velo');
    panel = el('aside', 'panel');
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-modal', 'true');
    panel.innerHTML = '<div class="panel-cab"><span class="asa"></span><h2></h2></div><div class="panel-cuerpo"></div>';
    $('.panel-cab', panel).appendChild(boton('cerrar', 'Cerrar', cerrarPanel, 'cerrar'));

    aviso = el('div', 'aviso');
    aviso.setAttribute('role', 'status');
    vivo = el('div', 'solo-lector');
    vivo.setAttribute('aria-live', 'polite');

    [barra, escenario, pie, velo, panel, aviso, vivo].forEach(function (x) { R.appendChild(x); });
  }

  // ---------------------------------------------------------------- medidas
  function medir(soloCalcular, idx) {
    var r = escenario.getBoundingClientRect();
    var estrecho = innerWidth < 700;
    var margenX = modo === 'doble' ? 120 : (estrecho ? 12 : 110);
    var margenY = estrecho ? 12 : 36;
    var aw = Math.max(r.width - margenX, 120), ah = Math.max(r.height - margenY, 120);
    var ps = paginasDe(vistas[idx == null ? vista : idx] || { u: 0 });
    var w = 0, h = 0;
    ps.forEach(function (k) { var p = pags[k]; w = Math.max(w, p.w); h = Math.max(h, p.h); });
    if (!w) { w = pags[0].w; h = pags[0].h; }
    var ancho = modo === 'doble' ? w * 2 : w;
    var f = Math.min(aw / ancho, ah / h);
    if (soloCalcular) return { pw: Math.floor(w * f), ph: Math.floor(h * f) };
    medidas.pw = Math.floor(w * f);
    medidas.ph = Math.floor(h * f);
    libro.style.setProperty('--pw', medidas.pw + 'px');
    libro.style.setProperty('--ph', medidas.ph + 'px');
    R.style.setProperty('--ph', medidas.ph + 'px');
  }

  // ---------------------------------------------------------------- páginas
  function crearPagina(k) {
    var p = el('div', 'pagina');
    p.dataset.k = k;
    var pg = pags[k];
    if (pg && medidas.pw) {
      var ref = paginasDe(vistas[vista]).map(function (x) { return pags[x]; });
      var mw = Math.max.apply(null, ref.map(function (x) { return x.w; }).concat(pg.w));
      var mh = Math.max.apply(null, ref.map(function (x) { return x.h; }).concat(pg.h));
      var f = Math.min(medidas.pw / mw, medidas.ph / mh);
      if (Math.abs(pg.w / pg.h - medidas.pw / medidas.ph) > 0.02) {
        p.style.width = Math.round(pg.w * f) + 'px';
        p.style.height = Math.round(pg.h * f) + 'px';
      }
    }
    var img = el('img');
    img.alt = 'Página ' + (k + 1) + ' de ' + N;
    img.decoding = 'async';
    img.draggable = false;
    ponerImagen(img, k, Z.s > 1.3 && !lenta ? mejorVersion() : null);
    p.appendChild(img);
    p.appendChild(el('div', 'capa-texto'));
    var capE = el('div', 'capa-enlaces');
    (pg.e || []).forEach(function (e) {
      var a = el('a', 'enlace');
      a.style.cssText = 'left:' + e[0] * 100 + '%;top:' + e[1] * 100 + '%;width:' + e[2] * 100 + '%;height:' + e[3] * 100 + '%';
      if (e[4] === 'p') { a.href = '#p=' + e[5]; a.title = 'Ir a la página ' + e[5]; a.addEventListener('click', function (ev) { ev.preventDefault(); ev.stopPropagation(); irA(e[5] - 1); }); }
      else { a.href = e[5]; a.target = '_blank'; a.rel = 'noopener'; a.title = e[5]; a.addEventListener('click', function (ev) { ev.stopPropagation(); }); }
      capE.appendChild(a);
    });
    p.appendChild(capE);
    p.appendChild(el('div', 'sombra-giro'));
    llenarTexto(p, k);
    return p;
  }

  function llenarTexto(p, k) {
    if (!TXT || !TXT[k] || p._texto) return;
    p._texto = true;
    var cap = $('.capa-texto', p), frag = document.createDocumentFragment();
    TXT[k].forEach(function (w, j) {
      var s = el('span');
      s.textContent = w[4] + ' ';
      s.dataset.j = j;
      s.style.cssText = 'left:' + w[0] * 100 + '%;top:' + w[1] * 100 + '%;width:' + w[2] * 100 + '%;height:' + w[3] * 100 + '%;font-size:calc(var(--ph) * ' + (w[3] * 0.86).toFixed(4) + ')';
      frag.appendChild(s);
    });
    cap.appendChild(frag);
    marcarResultados(p, k);
  }

  function mitad(lado, k) {
    var m = el('div', 'mitad ' + lado);
    if (k != null) m.appendChild(crearPagina(k));
    else m.classList.add('vacia');
    return m;
  }

  function claseDesplazamiento(v) {
    if (modo !== 'doble') return '';
    if (v.i == null) return 'solo-der';
    if (v.d == null) return 'solo-izq';
    return '';
  }

  function hojaUna(k, cls) {
    var s = el('div', 'hoja-una ' + (cls || ''));
    s.appendChild(crearPagina(k));
    return s;
  }

  function pintar() {
    libro.innerHTML = '';
    libro.className = 'libro';
    var v = vistas[vista];
    if (modo === 'doble') {
      var c = claseDesplazamiento(v);
      if (c) libro.classList.add(c);
      libro.appendChild(mitad('izq', v.i));
      libro.appendChild(mitad('der', v.d));
      libro.appendChild(el('div', 'lomo'));
    } else {
      libro.appendChild(hojaUna(v.u, 'actual'));
    }
    despues();
  }

  function despues() {
    var ps = paginasDe(vistas[vista]);
    var txt = ps.length > 1 ? (ps[0] + 1) + '–' + (ps[1] + 1) : String(ps[0] + 1);
    contador.textContent = txt + ' / ' + N;
    deslizador.max = vistas.length;
    deslizador.value = vista + 1;
    deslizador.style.setProperty('--avance', (vistas.length > 1 ? vista / (vistas.length - 1) * 100 : 100) + '%');
    $('.flecha.ant', escenario).disabled = vista === 0;
    $('.flecha.sig', escenario).disabled = vista === vistas.length - 1;
    vivo.textContent = 'Página ' + txt + ' de ' + N;
    var ph = paginaDelHash();
    if (ph == null || ps.indexOf(ph) < 0) { try { history.replaceState(null, '', '#p=' + (ps[0] + 1)); } catch (e) { } }
    var a = Math.min.apply(null, ps), b = Math.max.apply(null, ps);
    var alcance = version === 'ligera' ? 1 : 2;
    for (var i = 1; i <= alcance * ps.length; i++) { precargar(b + i); precargar(a - i); }
    if (panel.classList.contains('abierto') && panel.dataset.tipo === 'miniaturas') marcarMiniatura();
  }

  // ---------------------------------------------------------------- navegar
  function siguiente() { cambiar(vista + 1, 1); }
  function anterior() { cambiar(vista - 1, -1); }
  function irA(p) { var nv = vistaDePagina(Math.max(0, Math.min(N - 1, p))); cambiar(nv, nv > vista ? 1 : -1, true); }

  function cambiar(nv, dir, salto) {
    if (animando || nv === vista || nv < 0 || nv >= vistas.length) return;
    if (Z.s > 1.01) restablecerZoom(false);
    var m = medir(true, nv);
    var otroTamano = Math.abs(m.pw - medidas.pw) > 2 || Math.abs(m.ph - medidas.ph) > 2;
    if (reducido || otroTamano || (salto && Math.abs(nv - vista) > 1)) { fundido(nv); return; }
    if (modo === 'doble') voltear(nv, dir);
    else voltearUna(nv, dir, null);
  }

  function fundido(nv) {
    animando = true;
    libro.classList.add('fundiendo');
    setTimeout(function () {
      vista = nv; pintar(); medirSiCambia();
      libro.classList.add('fundiendo');
      requestAnimationFrame(function () { requestAnimationFrame(function () { libro.classList.remove('fundiendo'); animando = false; }); });
    }, reducido ? 10 : 160);
  }

  function medirSiCambia() {
    var a = medidas.pw, b = medidas.ph;
    medir();
    if (a !== medidas.pw || b !== medidas.ph) pintar();
  }

  // revista abierta: la hoja gira sobre el lomo
  function cara(k, cls) {
    var c = el('div', 'cara ' + cls);
    if (k != null) {
      var img = el('img');
      img.alt = '';
      img.draggable = false;
      ponerImagen(img, k);
      c.appendChild(img);
    }
    c.appendChild(el('div', 'brillo'));
    return c;
  }

  function voltear(nv, dir) {
    var a = vistas[vista], b = vistas[nv];
    animando = true;
    var izq = $('.mitad.izq', libro), der = $('.mitad.der', libro);
    var hoja = el('div', 'hoja ' + (dir > 0 ? 'der' : 'izq'));
    if (dir > 0) {
      hoja.appendChild(cara(a.d, 'frente'));
      hoja.appendChild(cara(b.i, 'reverso'));
      der.replaceWith(der = mitad('der', b.d));
    } else {
      hoja.appendChild(cara(a.i, 'frente'));
      hoja.appendChild(cara(b.d, 'reverso'));
      izq.replaceWith(izq = mitad('izq', b.i));
    }
    libro.appendChild(hoja);
    libro.classList.remove('solo-der', 'solo-izq');
    var c = claseDesplazamiento(b);
    if (c) libro.classList.add(c);
    var fin = dir > 0 ? -180 : 180, dur = 760;
    var anim = hoja.animate([
      { transform: 'rotateY(0deg)' },
      { transform: 'rotateY(' + fin * 0.5 + 'deg) translateZ(30px)', offset: 0.5 },
      { transform: 'rotateY(' + fin + 'deg)' }
    ], { duration: dur, easing: 'cubic-bezier(.45,.05,.25,1)', fill: 'forwards' });
    hoja.querySelectorAll('.brillo').forEach(function (s) {
      s.animate([{ opacity: 0 }, { opacity: 0.55, offset: 0.5 }, { opacity: 0 }], { duration: dur, fill: 'forwards' });
    });
    var bajo = dir > 0 ? der : izq;
    var sombra = el('div', 'sombra-bajo');
    bajo.appendChild(sombra);
    sombra.animate([{ opacity: 0.5 }, { opacity: 0 }], { duration: dur, fill: 'forwards' });
    anim.onfinish = function () {
      if (dir > 0) $('.mitad.izq', libro).replaceWith(mitad('izq', b.i));
      else $('.mitad.der', libro).replaceWith(mitad('der', b.d));
      hoja.remove();
      if (sombra.parentNode) sombra.remove();
      vista = nv;
      animando = false;
      despues();
    };
  }

  // una página (celular): la hoja se voltea sobre su borde izquierdo, como un libro
  // adelante: la página actual gira y deja ver la siguiente; atrás: la anterior vuelve encima.
  var giro = null;   // giro en curso con el dedo
  function prepararGiro(dir) {
    var nv = vista + dir;
    if (nv < 0 || nv >= vistas.length) return null;
    var act = $('.hoja-una.actual', libro);
    var g = { dir: dir, nv: nv, act: act };
    if (dir > 0) {
      g.debajo = hojaUna(vistas[nv].u, 'debajo');
      libro.insertBefore(g.debajo, act);
      g.hoja = act;
      g.desde = 0; g.hasta = -180;
    } else {
      g.hoja = hojaUna(vistas[nv].u, 'encima');
      libro.appendChild(g.hoja);
      g.debajo = act;
      g.desde = -180; g.hasta = 0;
    }
    g.hoja.classList.add('girando');
    g.sombraH = $('.sombra-giro', g.hoja);
    g.sombraD = $('.sombra-giro', g.debajo);
    return g;
  }
  function pintarGiro(g, ang) {
    var p = Math.abs(ang) / 180;     // 0 = plana, 1 = volteada del todo
    g.hoja.style.transform = 'rotateY(' + ang + 'deg)';
    if (g.sombraH) g.sombraH.style.opacity = Math.min(0.55, p * 1.1);
    if (g.sombraD) g.sombraD.style.opacity = Math.max(0, 0.45 * (1 - p));
  }
  function terminarGiro(g, completar, angIni, rapido) {
    animando = true;
    var fin = completar ? g.hasta : g.desde;
    var ini = angIni == null ? g.desde : angIni;
    var dur = Math.max(160, (rapido ? 360 : 540) * Math.abs(fin - ini) / 180);
    var t0 = performance.now();
    var ease = function (t) { return 1 - Math.pow(1 - t, 3); };
    function paso(ahora) {
      var t = Math.min(1, (ahora - t0) / dur);
      pintarGiro(g, ini + (fin - ini) * ease(t));
      if (t < 1) { requestAnimationFrame(paso); return; }
      if (completar) {
        if (g.dir > 0) { g.act.remove(); g.debajo.classList.remove('debajo'); g.debajo.classList.add('actual'); }
        else { g.act.remove(); g.hoja.classList.remove('encima', 'girando'); g.hoja.classList.add('actual'); g.hoja.style.transform = ''; }
        vista = g.nv;
      } else {
        if (g.dir > 0) { g.debajo.remove(); g.act.classList.remove('girando'); g.act.style.transform = ''; }
        else g.hoja.remove();
      }
      libro.querySelectorAll('.sombra-giro').forEach(function (s) { s.style.opacity = 0; });
      animando = false;
      if (completar) { despues(); medirSiCambia(); }
    }
    requestAnimationFrame(paso);
  }
  function voltearUna(nv, dir) {
    var g = prepararGiro(dir);
    if (!g) return;
    terminarGiro(g, true, null, false);
  }

  // ---------------------------------------------------------------- zoom
  function aplicarZoom(animar) {
    limitarZoom();
    marco.style.transition = animar ? 'transform .25s ease' : 'none';
    marco.style.transform = Z.s === 1 && !Z.x && !Z.y ? '' : 'translate(' + Z.x + 'px,' + Z.y + 'px) scale(' + Z.s + ')';
    R.classList.toggle('ampliado', Z.s > 1.01);
    lbZoom.textContent = Math.round(Z.s * 100) + '%';
    B.alejar.disabled = Z.s <= 1.001;
    B.restablecer.disabled = Z.s <= 1.001;
    B.acercar.disabled = Z.s >= 4.99;
    if (Z.s > 1.3) mejorarVisibles();
  }
  function limitarZoom() {
    var r = escenario.getBoundingClientRect();
    var w = libro.offsetWidth * Z.s, h = libro.offsetHeight * Z.s;
    var mx = Math.max(0, (w - r.width) / 2 + 24), my = Math.max(0, (h - r.height) / 2 + 24);
    Z.x = Math.max(-mx, Math.min(mx, Z.x));
    Z.y = Math.max(-my, Math.min(my, Z.y));
  }
  function zoomEn(ns, cx, cy) {
    ns = Math.max(1, Math.min(5, ns));
    var r = escenario.getBoundingClientRect();
    var ox = cx - (r.left + r.width / 2), oy = cy - (r.top + r.height / 2);
    Z.x = ox - (ox - Z.x) * (ns / Z.s);
    Z.y = oy - (oy - Z.y) * (ns / Z.s);
    Z.s = ns;
    if (ns === 1) { Z.x = 0; Z.y = 0; }
  }
  function zoomBoton(f) {
    if (animando) return;
    var r = escenario.getBoundingClientRect();
    zoomEn(Z.s * f, r.left + r.width / 2, r.top + r.height / 2);
    aplicarZoom(true);
  }
  function restablecerZoom(animar) { Z.s = 1; Z.x = 0; Z.y = 0; aplicarZoom(animar); }

  // ---------------------------------------------------------------- gestos
  var punteros = {}, gesto = null, pinza = null, toque = { t: 0, x: 0, y: 0 }, tocTimer = null;
  function escucharGestos() {
    escenario.addEventListener('pointerdown', function (e) {
      if (e.button > 0 || e.target.closest('a, button')) return;
      punteros[e.pointerId] = { x: e.clientX, y: e.clientY };
      var ids = Object.keys(punteros);
      if (ids.length === 2) {
        // pellizco: se cancela el gesto de pasar página y se amplía
        if (giro) { terminarGiro(giro, false, giro.ang, true); giro = null; }
        gesto = null;
        var a = punteros[ids[0]], b = punteros[ids[1]];
        pinza = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, s: Z.s };
        return;
      }
      if (animando) return;
      gesto = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now(), dx: 0, dy: 0, movio: false, tipo: e.pointerType, z: Z.s > 1.01, zx: Z.x, zy: Z.y };
      if (gesto.z) e.preventDefault();
    });
    escenario.addEventListener('pointermove', function (e) {
      var p = punteros[e.pointerId];
      if (p) { p.x = e.clientX; p.y = e.clientY; }
      if (pinza) {
        var ids = Object.keys(punteros);
        if (ids.length < 2) return;
        var a = punteros[ids[0]], b = punteros[ids[1]];
        zoomEn(pinza.s * Math.hypot(a.x - b.x, a.y - b.y) / pinza.d, (a.x + b.x) / 2, (a.y + b.y) / 2);
        aplicarZoom(false);
        return;
      }
      if (!gesto || gesto.id !== e.pointerId) return;
      gesto.dx = e.clientX - gesto.x;
      gesto.dy = e.clientY - gesto.y;
      if (gesto.z) {                       // ampliado: arrastrar mueve la página
        if (Math.hypot(gesto.dx, gesto.dy) > 4) gesto.movio = true;
        Z.x = gesto.zx + gesto.dx; Z.y = gesto.zy + gesto.dy;
        aplicarZoom(false);
        return;
      }
      if (!gesto.movio && Math.abs(gesto.dx) > 8 && Math.abs(gesto.dx) > Math.abs(gesto.dy)) {
        var sel = window.getSelection && window.getSelection();
        if (sel && !sel.isCollapsed && gesto.tipo === 'mouse') { gesto = null; return; }
        gesto.movio = true;
        try { escenario.setPointerCapture(e.pointerId); } catch (x) { }
      }
      if (gesto.movio && modo === 'una' && !animando) {
        var dir = gesto.dx < 0 ? 1 : -1;
        if (!giro || giro.dir !== dir) {
          if (giro) { cancelarGiroInmediato(giro); }
          giro = prepararGiro(dir);
        }
        if (giro) {
          var w = libro.clientWidth || 300;
          var prog = Math.min(1, Math.abs(gesto.dx) / (w * 0.9));
          giro.ang = dir > 0 ? -180 * prog : -180 + 180 * prog;
          pintarGiro(giro, giro.ang);
        }
      }
    });
    var soltar = function (e) {
      delete punteros[e.pointerId];
      if (pinza) { if (Object.keys(punteros).length < 2) pinza = null; gesto = null; return; }
      if (!gesto || gesto.id !== e.pointerId) return;
      var g = gesto;
      gesto = null;
      var dt = performance.now() - g.t;
      if (g.z) { if (!g.movio && e.type !== 'pointercancel') tocar(e, g); return; }
      if (g.movio) {
        if (modo === 'una') {
          if (!giro) return;
          var vel = Math.abs(g.dx) / Math.max(dt, 1);
          var hecho = Math.abs(giro.ang - giro.desde);
          var completar = e.type !== 'pointercancel' && (hecho > 55 || vel > 0.45);
          terminarGiro(giro, completar, giro.ang, true);
          giro = null;
        } else if (Math.abs(g.dx) > 40 && e.type !== 'pointercancel') cambiar(vista + (g.dx < 0 ? 1 : -1), g.dx < 0 ? 1 : -1);
        return;
      }
      if (e.type === 'pointercancel') return;
      tocar(e, g);
    };
    escenario.addEventListener('pointerup', soltar);
    escenario.addEventListener('pointercancel', soltar);
    escenario.addEventListener('wheel', function (e) {
      if (!(e.ctrlKey || e.metaKey) && Z.s <= 1.01) return;
      e.preventDefault();
      if (e.ctrlKey || e.metaKey) { zoomEn(Z.s * (e.deltaY < 0 ? 1.12 : 1 / 1.12), e.clientX, e.clientY); }
      else { Z.x -= e.deltaX; Z.y -= e.deltaY; }
      aplicarZoom(false);
    }, { passive: false });
    escenario.addEventListener('dblclick', function (e) {
      if (e.target.closest('a, button')) return;
      e.preventDefault();
    });
  }
  function cancelarGiroInmediato(g) {
    if (g.dir > 0) { g.debajo.remove(); g.act.classList.remove('girando'); g.act.style.transform = ''; }
    else g.hoja.remove();
  }

  function tocar(e, g) {
    var sel = window.getSelection && window.getSelection();
    if (sel && !sel.isCollapsed) return;
    var r = libro.getBoundingClientRect();
    var x = (e.clientX - r.left) / r.width;
    var ahora = performance.now();
    var doble = ahora - toque.t < 320 && Math.hypot(e.clientX - toque.x, e.clientY - toque.y) < 40;
    toque = { t: doble ? 0 : ahora, x: e.clientX, y: e.clientY };
    if (doble) {                                   // doble toque / doble clic: ampliar o volver
      clearTimeout(tocTimer);
      if (Z.s > 1.01) restablecerZoom(true); else { zoomEn(2.2, e.clientX, e.clientY); aplicarZoom(true); }
      return;
    }
    if (g.z) {                                     // ampliado: un toque no pasa de página
      clearTimeout(tocTimer);
      if (g.tipo !== 'mouse') tocTimer = setTimeout(function () { R.classList.toggle('inmersivo'); }, 320);
      return;
    }
    if (modo === 'doble') {
      var lado = libro.classList.contains('solo-der') ? 'der' : libro.classList.contains('solo-izq') ? 'izq' : (x < 0.5 ? 'izq' : 'der');
      clearTimeout(tocTimer);
      var ir = function () { if (lado === 'der') siguiente(); else anterior(); };
      if (g.tipo === 'mouse') ir(); else tocTimer = setTimeout(ir, 280);
      return;
    }
    if (x > 0.7) { clearTimeout(tocTimer); siguiente(); return; }
    if (x < 0.3) { clearTimeout(tocTimer); anterior(); return; }
    clearTimeout(tocTimer);
    tocTimer = setTimeout(function () { R.classList.toggle('inmersivo'); }, 320);
  }

  // ---------------------------------------------------------------- paneles
  var TITULOS = { indice: 'Índice', miniaturas: 'Páginas', buscar: 'Buscar', compartir: 'Compartir', ajustes: 'Ajustes', mas: 'Más opciones' };
  function abrirPanel(tipo) {
    panel.dataset.tipo = tipo;
    $('h2', panel).textContent = TITULOS[tipo];
    var c = $('.panel-cuerpo', panel);
    c.innerHTML = '';
    ({ indice: panelIndice, miniaturas: panelMiniaturas, buscar: panelBuscar, compartir: panelCompartir, ajustes: panelAjustes, mas: panelMas })[tipo](c);
    panel.classList.add('abierto');
    velo.classList.add('visible');
    R.classList.remove('inmersivo');
    var f = $('input[type=search]', panel) || $('.cerrar', panel);
    setTimeout(function () { if (f) f.focus(); }, 60);
  }
  function cerrarPanel() { panel.classList.remove('abierto'); velo.classList.remove('visible'); }

  function panelIndice(c) {
    var ul = el('ul', 'lista-indice');
    DAT.indice.forEach(function (it) {
      var li = el('li');
      var b = el('button', 'fila nivel-' + Math.min(it[0], 4), '<span>' + esc(it[1]) + '</span><span class="num">' + it[2] + '</span>');
      b.type = 'button';
      b.addEventListener('click', function () { cerrarPanel(); irA(it[2] - 1); });
      li.appendChild(b);
      ul.appendChild(li);
    });
    c.appendChild(ul);
  }

  function panelMiniaturas(c) {
    var g = el('div', 'rejilla');
    var v = hay('ligera') ? 'ligera' : version;
    for (var k = 0; k < N; k++) (function (k) {
      var b = el('button', 'mini');
      b.type = 'button';
      b.dataset.k = k;
      b.setAttribute('aria-label', 'Ir a la página ' + (k + 1));
      var img = el('img');
      img.loading = 'lazy';
      img.alt = '';
      img.src = urlImg(k, v);
      img.style.aspectRatio = pags[k].w + ' / ' + pags[k].h;
      b.appendChild(img);
      b.appendChild(el('span', 'n', String(k + 1)));
      b.addEventListener('click', function () { cerrarPanel(); irA(k); });
      g.appendChild(b);
    })(k);
    c.appendChild(g);
    marcarMiniatura(true);
  }
  function marcarMiniatura(scroll) {
    var ps = paginasDe(vistas[vista]);
    panel.querySelectorAll('.mini').forEach(function (m) { m.classList.toggle('actual', ps.indexOf(+m.dataset.k) >= 0); });
    var a = $('.mini.actual', panel);
    if (a && scroll) setTimeout(function () { a.scrollIntoView({ block: 'center' }); }, 50);
  }

  // búsqueda
  var busqueda = { q: '', res: [] }, indiceTexto = null;
  function pedirTexto() {
    if (textoPedido || !DAT.texto) return;
    textoPedido = true;
    var s = el('script');
    s.src = DAT.texto;
    s.async = true;
    document.body.appendChild(s);
  }
  function textoListo() {
    if (libro) libro.querySelectorAll('.pagina').forEach(function (p) { llenarTexto(p, +p.dataset.k); });
    if (panel && panel.dataset.tipo === 'buscar' && panel.classList.contains('abierto')) abrirPanel('buscar');
  }
  function prepararIndiceTexto() {
    if (indiceTexto || !TXT) return;
    indiceTexto = TXT.map(function (pal) {
      var s = '', off = [];
      pal.forEach(function (w) { off.push(s.length); s += norm(w[4]) + ' '; });
      return { s: s, off: off, pal: pal };
    });
  }
  function buscar(q) {
    prepararIndiceTexto();
    var nq = norm(q.trim()).replace(/\s+/g, ' ');
    busqueda = { q: q, res: [] };
    if (nq.length < 2 || !indiceTexto) return busqueda.res;
    indiceTexto.forEach(function (t, k) {
      var i = t.s.indexOf(nq);
      while (i >= 0 && busqueda.res.length < 300) {
        var j0 = ultimoMenorIgual(t.off, i), j1 = ultimoMenorIgual(t.off, i + nq.length - 1);
        var palabras = [];
        for (var j = j0; j <= j1; j++) palabras.push(j);
        var desde = Math.max(0, j0 - 5), hasta = Math.min(t.pal.length, j1 + 6);
        var frag = t.pal.slice(desde, hasta).map(function (w, x) {
          var jj = desde + x;
          return jj >= j0 && jj <= j1 ? '<mark>' + esc(w[4]) + '</mark>' : esc(w[4]);
        }).join(' ');
        busqueda.res.push({ k: k, palabras: palabras, frag: frag });
        i = t.s.indexOf(nq, i + 1);
      }
    });
    return busqueda.res;
  }
  function ultimoMenorIgual(arr, v) { var lo = 0, hi = arr.length - 1, r = 0; while (lo <= hi) { var m = (lo + hi) >> 1; if (arr[m] <= v) { r = m; lo = m + 1; } else hi = m - 1; } return r; }
  function marcarResultados(p, k) {
    p.querySelectorAll('.capa-texto span.hallado').forEach(function (s) { s.classList.remove('hallado'); });
    busqueda.res.forEach(function (r) {
      if (r.k !== k) return;
      r.palabras.forEach(function (j) { var s = p.querySelector('.capa-texto span[data-j="' + j + '"]'); if (s) s.classList.add('hallado'); });
    });
  }
  function panelBuscar(c) {
    var f = el('form', 'buscador');
    f.innerHTML = '<input type="search" placeholder="Escribe una palabra o frase…" aria-label="Buscar en la revista" autocomplete="off">';
    var lista = el('div', 'resultados');
    c.appendChild(f);
    c.appendChild(lista);
    var inp = $('input', f);
    inp.value = busqueda.q;
    if (!TXT) { pedirTexto(); lista.innerHTML = '<p class="nota">Cargando el texto de la revista…</p>'; return; }
    var mostrar = function () {
      var res = buscar(inp.value);
      lista.innerHTML = '';
      if (inp.value.trim().length < 2) { lista.innerHTML = '<p class="nota">Busca en todas las páginas. No importan las tildes ni las mayúsculas.</p>'; return; }
      if (!res.length) { lista.innerHTML = '<p class="nota">No se encontró «' + esc(inp.value) + '».</p>'; return; }
      lista.appendChild(el('p', 'nota', res.length + (res.length === 300 ? '+' : '') + ' resultado' + (res.length === 1 ? '' : 's')));
      res.forEach(function (r) {
        var b = el('button', 'resultado', '<span class="pg">Pág. ' + (r.k + 1) + '</span><span class="fr">…' + r.frag + '…</span>');
        b.type = 'button';
        b.addEventListener('click', function () {
          cerrarPanel();
          irA(r.k);
          setTimeout(function () { libro.querySelectorAll('.pagina').forEach(function (p) { marcarResultados(p, +p.dataset.k); }); }, 50);
        });
        lista.appendChild(b);
      });
      libro.querySelectorAll('.pagina').forEach(function (p) { marcarResultados(p, +p.dataset.k); });
    };
    var t;
    inp.addEventListener('input', function () { clearTimeout(t); t = setTimeout(mostrar, 160); });
    f.addEventListener('submit', function (e) { e.preventDefault(); mostrar(); });
    mostrar();
  }

  // compartir
  function urlCompartir(conPagina) {
    var base = (CFG.url_publica || '').trim();
    if (!base && /^https?:/.test(location.protocol)) base = location.href.split('#')[0];
    if (!base) return '';
    return conPagina ? base + '#p=' + (paginaActual() + 1) : base;
  }
  function compartirRapido() {
    var u = urlCompartir(false);
    if (navigator.share && u && disp.tactil) {
      navigator.share({ title: CFG.titulo || 'Revista', text: CFG.descripcion || CFG.titulo || '', url: u }).catch(function () { });
      return;
    }
    abrirPanel('compartir');
  }
  var REDES = {
    whatsapp: ['WhatsApp', function (u, t) { return 'https://wa.me/?text=' + encodeURIComponent(t + ' ' + u); }],
    facebook: ['Facebook', function (u) { return 'https://www.facebook.com/sharer/sharer.php?u=' + encodeURIComponent(u); }],
    x: ['X', function (u, t) { return 'https://twitter.com/intent/tweet?text=' + encodeURIComponent(t) + '&url=' + encodeURIComponent(u); }],
    linkedin: ['LinkedIn', function (u) { return 'https://www.linkedin.com/sharing/share-offsite/?url=' + encodeURIComponent(u); }],
    telegram: ['Telegram', function (u, t) { return 'https://t.me/share/url?url=' + encodeURIComponent(u) + '&text=' + encodeURIComponent(t); }],
    correo: ['Correo', function (u, t) { return 'mailto:?subject=' + encodeURIComponent(t) + '&body=' + encodeURIComponent(t + '\n' + u); }]
  };
  function panelCompartir(c) {
    var conPag = el('label', 'casilla', '<input type="checkbox"> Compartir desde la página ' + (paginaActual() + 1));
    var redes = el('div', 'redes');
    var t = CFG.titulo || 'Revista';
    var pintarRedes = function () {
      var u = urlCompartir($('input', conPag).checked);
      redes.innerHTML = '';
      if (!u) { redes.appendChild(el('p', 'nota', 'Esta revista todavía no está en internet. Cuando la subas a tu servidor, aquí podrás compartir el enlace.')); return; }
      if (navigator.share) {
        var nb = el('button', 'red nativa', svg('compartir') + '<span>Compartir con…</span>');
        nb.type = 'button';
        nb.addEventListener('click', function () { navigator.share({ title: t, text: CFG.descripcion || t, url: u }).catch(function () { }); });
        redes.appendChild(nb);
      }
      (CFG.redes || Object.keys(REDES).concat('copiar')).forEach(function (r) {
        if (r === 'copiar') {
          var cb = el('button', 'red copiar', svg('copiar') + '<span>Copiar enlace</span>');
          cb.type = 'button';
          cb.addEventListener('click', function () { copiar(u); });
          redes.appendChild(cb);
          return;
        }
        if (!REDES[r]) return;
        var a = el('a', 'red ' + r, '<span class="ico-red">' + REDES[r][0].charAt(0) + '</span><span>' + REDES[r][0] + '</span>');
        a.href = REDES[r][1](u, t);
        a.target = '_blank';
        a.rel = 'noopener';
        redes.appendChild(a);
      });
    };
    $('input', conPag).addEventListener('change', pintarRedes);
    c.appendChild(conPag);
    c.appendChild(redes);
    pintarRedes();
  }
  function copiar(t) {
    var ok = function () { avisar('Enlace copiado'); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(ok, function () { copiarViejo(t); ok(); });
    else { copiarViejo(t); ok(); }
  }
  function copiarViejo(t) {
    var a = el('textarea');
    a.value = t;
    a.style.cssText = 'position:fixed;opacity:0';
    document.body.appendChild(a);
    a.select();
    try { document.execCommand('copy'); } catch (e) { }
    a.remove();
  }

  // ajustes
  function grupo(titulo, opciones, actual, alElegir) {
    var g = el('fieldset', 'grupo');
    g.appendChild(el('legend', null, titulo));
    opciones.forEach(function (o) {
      var l = el('label', 'opcion' + (o[0] === actual ? ' elegida' : ''), '<input type="radio" name="' + titulo + '"' + (o[0] === actual ? ' checked' : '') + '><span>' + o[1] + '</span>' + (o[2] ? '<small>' + o[2] + '</small>' : ''));
      $('input', l).addEventListener('change', function () { alElegir(o[0]); });
      g.appendChild(l);
    });
    return g;
  }
  function panelAjustes(c) {
    var auto = prefCalidad === 'auto';
    var ops = [['auto', 'Automática', auto ? 'Ahora: ' + NOMBRE_V[version].toLowerCase() + (motivoVersion ? ' · ' + motivoVersion : '') : 'Según tu pantalla y tu conexión']];
    ['escritorio', 'movil', 'ligera'].forEach(function (v) { if (hay(v)) ops.push([v, NOMBRE_V[v]]); });
    c.appendChild(grupo('Calidad de las páginas', ops, prefCalidad, function (v) {
      prefCalidad = v; guardar((CFG.titulo || 'revista') + ':calidad', v);
      var antes = version; elegirVersion();
      if (antes !== version) { pintar(); avisar('Calidad: ' + NOMBRE_V[version].toLowerCase()); }
      abrirPanel('ajustes');
    }));
    c.appendChild(grupo('Tema', [['auto', 'Automático', 'Como tu equipo'], ['claro', 'Claro'], ['oscuro', 'Oscuro']], prefTema, function (v) {
      prefTema = v; guardar((CFG.titulo || 'revista') + ':tema', v); aplicarTema(); abrirPanel('ajustes');
    }));
    if (!disp.telefono && innerWidth >= 700 && N > 1) {
      c.appendChild(grupo('Cómo se ve', [['auto', 'Automático'], ['una', 'Una página'], ['doble', 'Revista abierta']], prefModo, function (v) {
        prefModo = v; guardar((CFG.titulo || 'revista') + ':modo', v); rehacer(); abrirPanel('ajustes');
      }));
    }
    c.appendChild(el('p', 'nota pie-ajustes', N + ' páginas' + (CFG.autor ? ' · ' + esc(CFG.autor) : '') + '<br><span class="gata">ᓚᘏᗢ</span> Revista hecha con Olivia · the empire'));
  }

  function panelMas(c) {
    var lista = el('div', 'lista-mas');
    if (CFG.titulo) lista.appendChild(el('p', 'titulo-completo', esc(CFG.titulo) + (CFG.autor ? '<small>' + esc(CFG.autor) + '</small>' : '')));
    [B.indice, B.miniaturas, B.buscar, B.descargar, B.imprimir, B.ajustes].forEach(function (b) {
      if (!b) return;
      var f = el('button', 'fila', b.innerHTML);
      f.type = 'button';
      f.addEventListener('click', function () { cerrarPanel(); setTimeout(function () { b.click(); }, 120); });
      lista.appendChild(f);
    });
    c.appendChild(lista);
  }

  // descargar, imprimir, pantalla completa
  function descargar() {
    if (CFG.pdf_datos) {
      var bin = atob(CFG.pdf_datos), arr = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
      var u = URL.createObjectURL(new Blob([arr], { type: 'application/pdf' }));
      var a = el('a'); a.href = u; a.download = CFG.pdf; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(u); }, 4000);
      return;
    }
    var b = el('a'); b.href = CFG.pdf; b.download = CFG.pdf.split('/').pop(); document.body.appendChild(b); b.click(); b.remove();
  }
  function imprimir() {
    var cont = document.getElementById('impresion');
    if (!cont) { cont = el('div'); cont.id = 'impresion'; document.body.appendChild(cont); }
    cont.innerHTML = '';
    var v = mejorVersion(), faltan = N;
    avisar('Preparando ' + N + ' página' + (N === 1 ? '' : 's') + ' para imprimir…');
    var listo = function () { if (--faltan <= 0) setTimeout(function () { window.print(); }, 150); };
    for (var k = 0; k < N; k++) {
      var img = el('img');
      img.onload = listo; img.onerror = listo;
      img.src = urlImg(k, v);
      cont.appendChild(img);
    }
  }
  function pantallaCompleta() {
    var d = document;
    if (d.fullscreenElement || d.webkitFullscreenElement) { (d.exitFullscreen || d.webkitExitFullscreen).call(d); return; }
    var e = d.documentElement;
    var p = (e.requestFullscreen || e.webkitRequestFullscreen).call(e);
    if (p && p.then && disp.telefono && screen.orientation && screen.orientation.lock) p.then(function () { }).catch(function () { });
  }

  // ---------------------------------------------------------------- avisos
  var avisoT;
  function avisar(t) {
    aviso.textContent = t;
    aviso.classList.add('visible');
    clearTimeout(avisoT);
    avisoT = setTimeout(function () { aviso.classList.remove('visible'); }, 2800);
  }

  // ---------------------------------------------------------------- eventos
  function paginaDelHash() {
    var m = /[#&]p=(\d+)/.exec(location.hash);
    return m ? Math.min(Math.max(parseInt(m[1], 10) - 1, 0), N - 1) : null;
  }
  function rehacer() {
    var p = paginaActual();
    decidirModo();
    vista = vistaDePagina(p);
    restablecerZoom(false);
    medir();
    pintar();
  }
  function escuchar() {
    escucharGestos();
    velo.addEventListener('click', cerrarPanel);
    deslizador.addEventListener('input', function () {
      var v = vistas[deslizador.value - 1];
      contador.textContent = paginasDe(v).map(function (x) { return x + 1; }).join('–') + ' / ' + N;
      deslizador.style.setProperty('--avance', (vistas.length > 1 ? (deslizador.value - 1) / (vistas.length - 1) * 100 : 100) + '%');
    });
    deslizador.addEventListener('change', function () { var nv = deslizador.value - 1; if (nv !== vista) cambiar(nv, nv > vista ? 1 : -1, true); });
    document.addEventListener('keydown', function (e) {
      if (e.target.closest && e.target.closest('input, textarea')) { if (e.key === 'Escape') cerrarPanel(); return; }
      if (e.key === 'Escape') { if (panel.classList.contains('abierto')) cerrarPanel(); else if (Z.s > 1.01) restablecerZoom(true); return; }
      if (panel.classList.contains('abierto')) return;
      if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') { e.preventDefault(); siguiente(); }
      else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); anterior(); }
      else if (e.key === 'Home') { e.preventDefault(); cambiar(0, -1, true); }
      else if (e.key === 'End') { e.preventDefault(); cambiar(vistas.length - 1, 1, true); }
      else if (e.key === '+' || e.key === '=') zoomBoton(1.35);
      else if (e.key === '-') zoomBoton(1 / 1.35);
      else if (e.key === '0') restablecerZoom(true);
    });
    window.addEventListener('hashchange', function () { var p = paginaDelHash(); if (p != null && paginasDe(vistas[vista]).indexOf(p) < 0) irA(p); });
    var rt;
    window.addEventListener('resize', function () {
      clearTimeout(rt);
      rt = setTimeout(function () {
        if (animando || pinza) return;
        var antesModo = modo, antesV = version;
        disp = dispositivo();
        elegirVersion();
        decidirModo();
        if (antesModo !== modo || antesV !== version) rehacer();
        else { medir(); pintar(); aplicarZoom(false); }
      }, 160);
    });
    if (window.matchMedia) {
      var mq = matchMedia('(prefers-color-scheme: dark)');
      (mq.addEventListener ? mq.addEventListener.bind(mq, 'change') : mq.addListener.bind(mq))(function () { if (prefTema === 'auto') aplicarTema(); });
    }
    var c = navigator.connection;
    if (c && c.addEventListener) c.addEventListener('change', function () { if (prefCalidad !== 'auto') return; var a = version; elegirVersion(); if (a !== version) pintar(); });
    document.addEventListener('fullscreenchange', function () {
      if (!B.pantalla) return;
      var dentro = !!document.fullscreenElement;
      B.pantalla.innerHTML = svg(dentro ? 'salirPantalla' : 'pantalla') + '<span class="etq">' + (dentro ? 'Salir de pantalla completa' : 'Pantalla completa') + '</span>';
      B.pantalla.title = dentro ? 'Salir de pantalla completa' : 'Pantalla completa';
    });
    aplicarZoom(false);
  }

  // para pruebas automáticas
  window.OliviaRevista = {
    estado: function () { return { modo: modo, version: version, vista: vista, paginas: paginasDe(vistas[vista]), total: N, vistas: vistas.length, animando: animando, texto: !!TXT, zoom: Z.s, telefono: disp.telefono }; },
    ir: function (p) { irA(p - 1); }, siguiente: function () { siguiente(); }, anterior: function () { anterior(); },
    buscar: function (q) { return buscar(q).length; }
  };
})();
