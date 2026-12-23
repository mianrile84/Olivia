/* ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
 *  huella · Olivia · hecha a mano por MIGUEL CODE
 *         /\_/\        V I S O R   D E   R E V I S T A
 *        ( ◒.◒ )       pasa la página, que yo te miro
 *         > ▾ <        escritorio: revista abierta · celular: página por página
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

  var IC = {
    indice: '<path d="M4 6h16M4 12h16M4 18h10"/>',
    miniaturas: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    buscar: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
    lupa: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2M11 8v6M8 11h6"/>',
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

  // ---------------------------------------------------------------- estado
  var R, barra, escenario, libro, pie, deslizador, contador, panel, velo, lupa, aviso, vivo;
  var N = 0, pags = [], modo = 'una', vistas = [], vista = 0, animando = false;
  var version = 'movil', motivoVersion = '', prefCalidad = 'auto', prefTema = 'auto', prefModo = 'auto';
  var cargadas = {}, medidas = { pw: 0, ph: 0 }, textoPedido = false;
  var B = {};   // botones de la barra

  function iniciar() {
    R = document.getElementById('revista') || document.body.appendChild(el('div'));
    R.id = 'revista';
    pags = DAT.paginas || [];
    N = pags.length;
    var clave = (CFG.titulo || 'revista');
    prefCalidad = leer(clave + ':calidad', 'auto');
    prefTema = leer(clave + ':tema', CFG.tema || 'auto');
    prefModo = leer(clave + ':modo', CFG.modo || 'auto');
    if (CFG.acento) R.style.setProperty('--acento', CFG.acento);
    if (CFG.fondo) R.style.setProperty('--fondo-usuario', CFG.fondo);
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
    if (!leer('consejo', false)) {
      setTimeout(function () {
        avisar(modo === 'una' ? 'Desliza para pasar de página · toca dos veces para ampliar' : 'Haz clic en una página o usa las flechas del teclado');
        guardar('consejo', true);
      }, 900);
    }
  }

  // ---------------------------------------------------------------- tema
  function aplicarTema() {
    var t = prefTema;
    if (t === 'auto') t = (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches) ? 'oscuro' : 'claro';
    R.setAttribute('data-tema', t);
    var meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', t === 'oscuro' ? '#141214' : (CFG.acento || '#9E2A3A'));
  }

  // ---------------------------------------------------------------- versión (calidad)
  function hay(v) { return !!(DAT.versiones && DAT.versiones[v]); }
  function elegirVersion() {
    var c = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    var lenta = !!(c && (c.saveData || /(^|slow-)2g|3g/.test(c.effectiveType || '')));
    var pequena = Math.min(innerWidth, innerHeight) <= 600 || (Math.max(innerWidth, innerHeight) <= 1000 && matchMedia('(pointer: coarse)').matches);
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

  function ponerImagen(img, k) {
    img.dataset.k = k;
    var v = version, clave = v + ':' + k;
    if (hay('ligera') && v !== 'ligera' && !cargadas[clave]) {
      img.src = urlImg(k, 'ligera');
      img.classList.add('borrosa');
      var im = new Image();
      im.decoding = 'async';
      im.onload = function () { cargadas[clave] = 1; if (img.dataset.k == k && version === v) { img.src = im.src; img.classList.remove('borrosa'); } };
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

  // ---------------------------------------------------------------- vistas
  function decidirModo() {
    var ancho = innerWidth >= 900 && innerWidth > innerHeight * 1.05 && N > 1;
    var m = prefModo;
    if (m === 'doble') modo = (innerWidth >= 700 && N > 1) ? 'doble' : 'una';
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
    tit.appendChild(el('h1', 'titulo', esc(CFG.titulo || 'Revista')));
    if (CFG.autor) tit.appendChild(el('div', 'autor', esc(CFG.autor)));
    marca.appendChild(tit);
    barra.appendChild(marca);
    var acc = el('nav', 'acciones');
    acc.setAttribute('aria-label', 'Herramientas de la revista');
    if (bt.indice !== false && DAT.indice && DAT.indice.length) acc.appendChild(B.indice = boton('indice', 'Índice', function () { abrirPanel('indice'); }, 'secundario'));
    if (bt.miniaturas !== false) acc.appendChild(B.miniaturas = boton('miniaturas', 'Páginas', function () { abrirPanel('miniaturas'); }, 'secundario'));
    if (bt.buscar !== false && (DAT.texto || TXT)) acc.appendChild(B.buscar = boton('buscar', 'Buscar', function () { abrirPanel('buscar'); }, 'secundario'));
    acc.appendChild(B.lupa = boton('lupa', 'Ampliar', function () { abrirLupa(paginasDe(vistas[vista]), 2); }, 'secundario solo-escritorio'));
    if (bt.compartir !== false) acc.appendChild(B.compartir = boton('compartir', 'Compartir', compartirRapido, 'principal'));
    if (bt.descargar !== false && CFG.pdf) acc.appendChild(B.descargar = boton('descargar', 'Descargar PDF', descargar, 'secundario'));
    if (bt.imprimir !== false) acc.appendChild(B.imprimir = boton('imprimir', 'Imprimir', imprimir, 'secundario'));
    if (bt.pantalla_completa !== false && (document.fullscreenEnabled || document.webkitFullscreenEnabled))
      acc.appendChild(B.pantalla = boton('pantalla', 'Pantalla completa', pantallaCompleta, 'secundario'));
    acc.appendChild(B.ajustes = boton('ajustes', 'Ajustes', function () { abrirPanel('ajustes'); }, 'secundario'));
    acc.appendChild(B.mas = boton('mas', 'Más opciones', function () { abrirPanel('mas'); }, 'solo-movil'));
    barra.appendChild(acc);

    escenario = el('main', 'escenario');
    var fa = boton('ant', 'Página anterior', function () { anterior(); }, 'flecha ant');
    var fs = boton('sig', 'Página siguiente', function () { siguiente(); }, 'flecha sig');
    libro = el('div', 'libro');
    escenario.appendChild(fa);
    escenario.appendChild(libro);
    escenario.appendChild(fs);

    pie = el('footer', 'pie');
    deslizador = el('input', 'deslizador');
    deslizador.type = 'range';
    deslizador.min = 1;
    deslizador.setAttribute('aria-label', 'Ir a la página');
    contador = el('span', 'contador');
    pie.appendChild(deslizador);
    pie.appendChild(contador);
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
    var cp = boton('cerrar', 'Cerrar', cerrarPanel, 'cerrar');
    $('.panel-cab', panel).appendChild(cp);

    lupa = el('div', 'lupa');
    lupa.setAttribute('role', 'dialog');
    lupa.setAttribute('aria-label', 'Página ampliada');
    lupa.innerHTML = '<div class="lupa-lienzo"></div><div class="lupa-ayuda">Pellizca o usa la rueda para acercar · arrastra para mover</div>';
    lupa.appendChild(boton('cerrar', 'Cerrar', cerrarLupa, 'cerrar'));

    aviso = el('div', 'aviso');
    aviso.setAttribute('role', 'status');
    vivo = el('div', 'solo-lector');
    vivo.setAttribute('aria-live', 'polite');

    [barra, escenario, pie, velo, panel, lupa, aviso, vivo].forEach(function (x) { R.appendChild(x); });
  }

  // ---------------------------------------------------------------- medidas
  function medir(soloCalcular, idx) {
    var r = escenario.getBoundingClientRect();
    var movil = innerWidth < 700;
    var margenX = modo === 'doble' ? 120 : (movil ? 16 : 110);
    var margenY = movil ? 16 : 36;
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
      // páginas de distinto tamaño: se ajustan dentro del espacio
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
    ponerImagen(img, k);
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
      var s = el('div', 'hoja-una actual');
      s.appendChild(crearPagina(v.u));
      libro.appendChild(s);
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
    var m = medir(true, nv);
    var otroTamano = Math.abs(m.pw - medidas.pw) > 2 || Math.abs(m.ph - medidas.ph) > 2;
    if (reducido || otroTamano || (salto && Math.abs(nv - vista) > 1)) { fundido(nv); return; }
    if (modo === 'doble') voltear(nv, dir);
    else deslizarA(nv, dir, 0);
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

  // una página: deslizar como tarjeta
  var arrastre = null;
  function deslizarA(nv, dir, dx0) {
    animando = true;
    var actual = $('.hoja-una.actual', libro);
    var nueva = el('div', 'hoja-una entrante');
    nueva.appendChild(crearPagina(vistas[nv].u));
    libro.appendChild(nueva);
    var dist = libro.clientWidth + 40, dur = 340;
    var desde = dx0 || 0;
    var p = Math.min(Math.abs(desde) / dist, 1);
    actual.animate([
      { transform: 'translateX(' + desde + 'px) rotateY(' + (desde / dist * -14) + 'deg)', opacity: 1 },
      { transform: 'translateX(' + (-dir * dist) + 'px) rotateY(' + (dir * 14) + 'deg)', opacity: 0.4 }
    ], { duration: dur * (1 - p * 0.5), easing: 'cubic-bezier(.2,.7,.2,1)', fill: 'forwards' });
    var anim = nueva.animate([
      { transform: 'translateX(' + (dir * dist + desde) + 'px) scale(.92)', opacity: 0.5 },
      { transform: 'translateX(0) scale(1)', opacity: 1 }
    ], { duration: dur * (1 - p * 0.5), easing: 'cubic-bezier(.2,.7,.2,1)', fill: 'forwards' });
    anim.onfinish = function () {
      actual.remove();
      anim.cancel();
      nueva.classList.remove('entrante');
      nueva.classList.add('actual');
      vista = nv;
      animando = false;
      despues();
      medirSiCambia();
    };
  }
  function volverSitio(dx) {
    var actual = $('.hoja-una.actual', libro), vec = $('.hoja-una.vecina', libro);
    var a = actual.animate([{ transform: 'translateX(' + dx + 'px)' }, { transform: 'translateX(0)' }], { duration: 220, easing: 'ease-out' });
    if (vec) vec.animate([{ opacity: 0.5 }, { opacity: 0 }], { duration: 220 }).onfinish = function () { vec.remove(); };
    a.onfinish = function () { actual.style.transform = ''; };
  }

  // ---------------------------------------------------------------- gestos
  var toque = { t: 0, x: 0, y: 0 }, tocTimer = null;
  function escucharLibro() {
    libro.addEventListener('pointerdown', function (e) {
      if (animando || e.button > 0) return;
      if (e.target.closest('a')) return;
      var pt = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now(), dx: 0, dy: 0, movio: false, tipo: e.pointerType };
      if (arrastre && arrastre.id !== e.pointerId) {
        // segundo dedo: pellizco → lupa
        arrastre = null;
        abrirLupa(paginasDe(vistas[vista]), 1.6, e.clientX, e.clientY);
        return;
      }
      arrastre = pt;
    });
    libro.addEventListener('pointermove', function (e) {
      if (!arrastre || arrastre.id !== e.pointerId || animando) return;
      arrastre.dx = e.clientX - arrastre.x;
      arrastre.dy = e.clientY - arrastre.y;
      if (!arrastre.movio && Math.abs(arrastre.dx) > 8 && Math.abs(arrastre.dx) > Math.abs(arrastre.dy)) {
        var sel = window.getSelection && window.getSelection();
        if (sel && !sel.isCollapsed && arrastre.tipo === 'mouse') { arrastre = null; return; }
        arrastre.movio = true;
        try { libro.setPointerCapture(e.pointerId); } catch (x) { }
      }
      if (arrastre.movio && modo === 'una') {
        var dx = arrastre.dx, act = $('.hoja-una.actual', libro);
        var dir = dx < 0 ? 1 : -1, nv = vista + dir;
        if (nv < 0 || nv >= vistas.length) dx = dx * 0.3;   // resistencia en los extremos
        act.style.transform = 'translateX(' + dx + 'px) rotateY(' + (dx / libro.clientWidth * -10) + 'deg)';
        var vec = $('.hoja-una.vecina', libro);
        if (nv >= 0 && nv < vistas.length) {
          if (!vec || vec.dataset.v != nv) {
            if (vec) vec.remove();
            vec = el('div', 'hoja-una vecina');
            vec.dataset.v = nv;
            vec.appendChild(crearPagina(vistas[nv].u));
            libro.insertBefore(vec, act);
          }
          var dist = libro.clientWidth + 40, p = Math.min(Math.abs(dx) / dist, 1);
          vec.style.transform = 'translateX(' + (dir * dist + dx) + 'px) scale(' + (0.92 + 0.08 * p) + ')';
          vec.style.opacity = 0.5 + 0.5 * p;
        }
      }
    });
    var soltar = function (e) {
      if (!arrastre || arrastre.id !== e.pointerId) return;
      var a = arrastre;
      arrastre = null;
      var dt = performance.now() - a.t;
      if (a.movio && e.type === 'pointercancel') {
        if (modo === 'una') volverSitio(a.dx);
        return;
      }
      if (a.movio) {
        var vel = Math.abs(a.dx) / Math.max(dt, 1);
        var dir = a.dx < 0 ? 1 : -1, nv = vista + dir;
        if (modo === 'una') {
          var vec = $('.hoja-una.vecina', libro);
          if ((Math.abs(a.dx) > libro.clientWidth * 0.22 || vel > 0.45) && nv >= 0 && nv < vistas.length) {
            if (vec) vec.remove();
            $('.hoja-una.actual', libro).style.transform = '';
            deslizarA(nv, dir, a.dx);
          } else volverSitio(a.dx);
        } else if (Math.abs(a.dx) > 40) cambiar(nv, dir);
        return;
      }
      if (e.type === 'pointercancel') return;
      tocar(e, a);
    };
    libro.addEventListener('pointerup', soltar);
    libro.addEventListener('pointercancel', soltar);
    libro.addEventListener('dblclick', function (e) {
      if (modo === 'doble' && e.pointerType !== 'touch') { e.preventDefault(); }
    });
  }

  function tocar(e, a) {
    var sel = window.getSelection && window.getSelection();
    if (sel && !sel.isCollapsed) return;
    var r = libro.getBoundingClientRect();
    var x = (e.clientX - r.left) / r.width;
    var ahora = performance.now();
    var doble = ahora - toque.t < 300 && Math.hypot(e.clientX - toque.x, e.clientY - toque.y) < 30;
    toque = { t: ahora, x: e.clientX, y: e.clientY };
    if (modo === 'doble') {
      if (a.tipo === 'touch' && doble) { clearTimeout(tocTimer); abrirLupa(paginasDe(vistas[vista]), 2.2, e.clientX, e.clientY); return; }
      var v = vistas[vista];
      var izqVisible = libro.classList.contains('solo-izq'), derVisible = libro.classList.contains('solo-der');
      var lado = derVisible ? 'der' : izqVisible ? 'izq' : (x < 0.5 ? 'izq' : 'der');
      if (lado === 'der') siguiente(); else anterior();
      return;
    }
    // una página
    if (doble) { clearTimeout(tocTimer); abrirLupa([vistas[vista].u], 2.4, e.clientX, e.clientY); return; }
    if (x > 0.72) { siguiente(); return; }
    if (x < 0.28) { anterior(); return; }
    clearTimeout(tocTimer);
    tocTimer = setTimeout(function () { R.classList.toggle('inmersivo'); }, 300);
  }

  // ---------------------------------------------------------------- lupa (zoom)
  var Z = { s: 1, x: 0, y: 0, base: 1, punteros: {}, inicio: null };
  function abrirLupa(ks, zoom, cx, cy) {
    if (animando) return;
    var lienzo = $('.lupa-lienzo', lupa);
    lienzo.innerHTML = '';
    var v = mejorVersion();
    var anchoTot = 0, alto = 0;
    ks.forEach(function (k) { anchoTot += pags[k].w; alto = Math.max(alto, pags[k].h); });
    var f = Math.min((innerWidth - 24) / anchoTot, (innerHeight - 24) / alto);
    lienzo.style.width = Math.round(anchoTot * f) + 'px';
    lienzo.style.height = Math.round(alto * f) + 'px';
    ks.forEach(function (k) {
      var img = el('img');
      img.alt = 'Página ' + (k + 1);
      img.draggable = false;
      img.style.width = (pags[k].w / anchoTot * 100) + '%';
      img.src = urlImg(k, v);
      lienzo.appendChild(img);
    });
    lupa.classList.add('abierta');
    R.classList.add('con-lupa');
    Z.s = 1; Z.x = 0; Z.y = 0;
    if (zoom && zoom > 1) zoomEn(zoom, cx == null ? innerWidth / 2 : cx, cy == null ? innerHeight / 2 : cy);
    aplicarZoom();
    $('.cerrar', lupa).focus();
  }
  function cerrarLupa() { lupa.classList.remove('abierta'); R.classList.remove('con-lupa'); Z.punteros = {}; }
  function limitar() {
    var l = $('.lupa-lienzo', lupa);
    var w = l.offsetWidth * Z.s, h = l.offsetHeight * Z.s;
    var mx = Math.max(0, (w - innerWidth) / 2 + 20), my = Math.max(0, (h - innerHeight) / 2 + 20);
    Z.x = Math.max(-mx, Math.min(mx, Z.x));
    Z.y = Math.max(-my, Math.min(my, Z.y));
  }
  function aplicarZoom() { limitar(); $('.lupa-lienzo', lupa).style.transform = 'translate(' + Z.x + 'px,' + Z.y + 'px) scale(' + Z.s + ')'; }
  function zoomEn(ns, cx, cy) {
    ns = Math.max(1, Math.min(5, ns));
    var ox = cx - innerWidth / 2, oy = cy - innerHeight / 2;
    Z.x = ox - (ox - Z.x) * (ns / Z.s);
    Z.y = oy - (oy - Z.y) * (ns / Z.s);
    Z.s = ns;
  }
  function escucharLupa() {
    var toqueL = 0;
    lupa.addEventListener('wheel', function (e) { e.preventDefault(); zoomEn(Z.s * (e.deltaY < 0 ? 1.15 : 1 / 1.15), e.clientX, e.clientY); aplicarZoom(); }, { passive: false });
    lupa.addEventListener('pointerdown', function (e) {
      if (e.target.closest('.cerrar')) return;
      Z.punteros[e.pointerId] = { x: e.clientX, y: e.clientY };
      try { lupa.setPointerCapture(e.pointerId); } catch (x) { }
      var ids = Object.keys(Z.punteros);
      if (ids.length === 2) {
        var a = Z.punteros[ids[0]], b = Z.punteros[ids[1]];
        Z.inicio = { d: Math.hypot(a.x - b.x, a.y - b.y), s: Z.s };
      }
      var ahora = performance.now();
      if (ids.length === 1 && ahora - toqueL < 300) { zoomEn(Z.s > 1.2 ? 1 : 2.5, e.clientX, e.clientY); if (Z.s === 1) { Z.x = 0; Z.y = 0; } aplicarZoom(); }
      toqueL = ahora;
    });
    lupa.addEventListener('pointermove', function (e) {
      var p = Z.punteros[e.pointerId];
      if (!p) return;
      var ids = Object.keys(Z.punteros);
      if (ids.length === 1) { Z.x += e.clientX - p.x; Z.y += e.clientY - p.y; }
      p.x = e.clientX; p.y = e.clientY;
      if (ids.length === 2 && Z.inicio) {
        var a = Z.punteros[ids[0]], b = Z.punteros[ids[1]];
        var d = Math.hypot(a.x - b.x, a.y - b.y);
        zoomEn(Z.inicio.s * d / Z.inicio.d, (a.x + b.x) / 2, (a.y + b.y) / 2);
      }
      aplicarZoom();
    });
    var fuera = function (e) { delete Z.punteros[e.pointerId]; if (Object.keys(Z.punteros).length < 2) Z.inicio = null; };
    lupa.addEventListener('pointerup', fuera);
    lupa.addEventListener('pointercancel', fuera);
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
    libro && libro.querySelectorAll('.pagina').forEach(function (p) { llenarTexto(p, +p.dataset.k); });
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
    if (navigator.share && u && matchMedia('(pointer: coarse)').matches) {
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
    if (innerWidth >= 700 && N > 1) {
      c.appendChild(grupo('Cómo se ve', [['auto', 'Automático'], ['una', 'Una página'], ['doble', 'Revista abierta']], prefModo, function (v) {
        prefModo = v; guardar((CFG.titulo || 'revista') + ':modo', v); rehacer(); abrirPanel('ajustes');
      }));
    }
    var info = el('p', 'nota pie-ajustes', N + ' páginas' + (CFG.autor ? ' · ' + esc(CFG.autor) : '') + '<br><span class="gata">ᓚᘏᗢ</span> Revista hecha con Olivia · the empire');
    c.appendChild(info);
  }

  function panelMas(c) {
    var lista = el('div', 'lista-mas');
    var fila = function (b) {
      if (!b) return;
      var f = el('button', 'fila', b.innerHTML);
      f.type = 'button';
      f.addEventListener('click', function () { cerrarPanel(); setTimeout(function () { b.click(); }, 120); });
      lista.appendChild(f);
    };
    [B.indice, B.miniaturas, B.buscar, B.descargar, B.imprimir, B.pantalla, B.ajustes].forEach(fila);
    var lp = el('button', 'fila', svg('lupa') + '<span class="etq">Ampliar la página</span>');
    lp.type = 'button';
    lp.addEventListener('click', function () { cerrarPanel(); abrirLupa(paginasDe(vistas[vista]), 2); });
    lista.insertBefore(lp, lista.firstChild);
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
    (e.requestFullscreen || e.webkitRequestFullscreen).call(e);
  }

  // ---------------------------------------------------------------- avisos
  var avisoT;
  function avisar(t) {
    aviso.textContent = t;
    aviso.classList.add('visible');
    clearTimeout(avisoT);
    avisoT = setTimeout(function () { aviso.classList.remove('visible'); }, 2600);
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
    medir();
    pintar();
  }
  function escuchar() {
    escucharLibro();
    escucharLupa();
    velo.addEventListener('click', cerrarPanel);
    deslizador.addEventListener('input', function () {
      var v = vistas[deslizador.value - 1];
      contador.textContent = paginasDe(v).map(function (x) { return x + 1; }).join('–') + ' / ' + N;
      deslizador.style.setProperty('--avance', (vistas.length > 1 ? (deslizador.value - 1) / (vistas.length - 1) * 100 : 100) + '%');
    });
    deslizador.addEventListener('change', function () { var nv = deslizador.value - 1; if (nv !== vista) { var d = nv > vista ? 1 : -1; cambiar(nv, d, true); } });
    document.addEventListener('keydown', function (e) {
      if (e.target.closest && e.target.closest('input, textarea')) { if (e.key === 'Escape') cerrarPanel(); return; }
      if (lupa.classList.contains('abierta')) { if (e.key === 'Escape') cerrarLupa(); return; }
      if (e.key === 'Escape') { cerrarPanel(); return; }
      if (panel.classList.contains('abierto')) return;
      if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') { e.preventDefault(); siguiente(); }
      else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); anterior(); }
      else if (e.key === 'Home') { e.preventDefault(); cambiar(0, -1, true); }
      else if (e.key === 'End') { e.preventDefault(); cambiar(vistas.length - 1, 1, true); }
      else if (e.key === '+' || e.key === 'z') abrirLupa(paginasDe(vistas[vista]), 2);
    });
    window.addEventListener('hashchange', function () { var p = paginaDelHash(); if (p != null && paginasDe(vistas[vista]).indexOf(p) < 0) irA(p); });
    var rt;
    window.addEventListener('resize', function () {
      clearTimeout(rt);
      rt = setTimeout(function () {
        if (animando) return;
        var antesModo = modo, antesV = version;
        elegirVersion();
        decidirModo();
        if (antesModo !== modo || antesV !== version) rehacer();
        else { medir(); pintar(); }
      }, 140);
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
    });
  }

  // para pruebas automáticas
  window.OliviaRevista = {
    estado: function () { return { modo: modo, version: version, vista: vista, paginas: paginasDe(vistas[vista]), total: N, vistas: vistas.length, animando: animando, texto: !!TXT }; },
    ir: function (p) { irA(p - 1); }, siguiente: function () { siguiente(); }, anterior: function () { anterior(); },
    buscar: function (q) { return buscar(q).length; }
  };
})();
