/* Sección Loterías: resultados de SELAE (/loterias/selae.json) y de la ONCE (/loterias/once.json), y fechas de los sorteos. */
(function (raiz) {
  "use strict";
  var DIAS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
  var MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

  /* Fecha y hora de Madrid como números, sin depender de la zona del navegador */
  function ahoraMadrid(d) {
    var p = {};
    new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Madrid", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false })
      .formatToParts(d || new Date()).forEach(function (x) { p[x.type] = x.value; });
    return { y: +p.year, m: +p.month, d: +p.day, min: (+p.hour % 24) * 60 + (+p.minute) };
  }

  /* Último día de sorteo con resultado ya publicado: hoy si ya pasó la hora, si no el anterior */
  function ultimoSorteo(dias, ahora) {
    var a = ahora || ahoraMadrid();
    var base = Date.UTC(a.y, a.m - 1, a.d);
    for (var i = 0; i < 9; i++) {
      var f = new Date(base - i * 86400000), dow = f.getUTCDay(), iso = f.toISOString().slice(0, 10), hora = Object.prototype.hasOwnProperty.call(dias, iso) ? dias[iso] : (dias[dow] || dias[String(dow)]);
      if (!hora) continue;
      var hm = hora.split(":"), limite = (+hm[0]) * 60 + (+hm[1]);
      if (i > 0 || a.min >= limite) return f;
    }
    return null;
  }
  /* Próximo sorteo sin resultado todavía: hoy si aún no ha pasado la hora, si no el siguiente */
  function proximoSorteo(dias, ahora) {
    var a = ahora || ahoraMadrid();
    var base = Date.UTC(a.y, a.m - 1, a.d);
    for (var i = 0; i < 9; i++) {
      var f = new Date(base + i * 86400000), dow = f.getUTCDay(), iso = f.toISOString().slice(0, 10), hora = Object.prototype.hasOwnProperty.call(dias, iso) ? dias[iso] : (dias[dow] || dias[String(dow)]);
      if (!hora) continue;
      var hm = hora.split(":"), limite = (+hm[0]) * 60 + (+hm[1]);
      if (i > 0 || a.min < limite) return { fecha: f, hora: hora };
    }
    return null;
  }
  function aaaammdd(f) { return f.getUTCFullYear() + ("0" + (f.getUTCMonth() + 1)).slice(-2) + ("0" + f.getUTCDate()).slice(-2); }
  function legible(f) { return DIAS[f.getUTCDay()] + " " + f.getUTCDate() + " de " + MESES[f.getUTCMonth()]; }

  var api = { ultimoSorteo: ultimoSorteo, proximoSorteo: proximoSorteo, aaaammdd: aaaammdd, bolas: bolas };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }

  var doc = raiz.document;
  function nodo(tag, cls, t) { var e = doc.createElement(tag); if (cls) e.className = cls; if (t != null) e.textContent = t; return e; }

  /* SELAE */
  var rejilla = doc.querySelector("[data-selae]");
  if (rejilla) {
    var juegos = [];
    try { juegos = JSON.parse(rejilla.getAttribute("data-selae")); } catch (e) {}
    juegos.forEach(function (j) {
      var u = rejilla.querySelector("[data-ultimo-" + j.id + "]"), p = rejilla.querySelector("[data-proximo-" + j.id + "]");
      var dias = Object.assign({}, j.dias || {}, j.excepciones || {}), f = ultimoSorteo(dias), n = proximoSorteo(dias);
      if (u && f) u.textContent = legible(f);
      if (p && n) p.textContent = legible(n.fecha) + ", " + n.hora + " h";
      var aviso = rejilla.querySelector("[data-aviso-calendario-" + j.id + "]");
      if (aviso && j.aviso_calendario) {
        var a = ahoraMadrid(), hoy = new Date(Date.UTC(a.y,a.m-1,a.d)).toISOString().slice(0,10);
        aviso.hidden = hoy < j.aviso_calendario.desde || hoy > j.aviso_calendario.hasta;
      }

    });
    fetch("/loterias/selae.json?t=" + Math.floor(Date.now() / 600000), { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(function (d) { (d.juegos || []).forEach(function (r) { pintarSelae(rejilla, r); }); })
      .catch(function () {});
  }

  function euros(v) { return new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: v % 1 ? 2 : 0 }).format(v); }
  function grupoBolas(lista, extra, etiqueta) {
    var g = nodo("span", "loto-bolas" + (extra ? " loto-bolas--extra" : ""));
    if (etiqueta) g.appendChild(nodo("span", "loto-fila__etiqueta", etiqueta));
    lista.forEach(function (x) { g.appendChild(nodo("span", "loto-bola" + (extra ? " loto-bola--extra" : ""), String(x))); });
    return g;
  }
  /* Quiniela y Quinigol: partido, marcador y signo (o goles) de cada fila */
  function tablaPartidos(r) {
    var envoltorio = nodo("div", "loto-partidos");
    if (r.provisional) envoltorio.appendChild(nodo("p", "loto-partidos__aviso", "Jornada en juego: resultados provisionales."));
    var tb = nodo("table");
    r.partidos.forEach(function (x) {
      var tr = nodo("tr", x.final ? null : "loto-partidos--vivo");
      tr.appendChild(nodo("td", "loto-partidos__n", x.n));
      tr.appendChild(nodo("td", "loto-partidos__equipos", x.local + " – " + x.visitante));
      tr.appendChild(nodo("td", "loto-partidos__marcador", x.marcador + (x.final ? "" : " (" + x.estado + ")")));
      tr.appendChild(nodo("td", "loto-partidos__signo", x.signo || "·"));
      tb.appendChild(tr);
    });
    envoltorio.appendChild(tb);
    return envoltorio;
  }

  /* Pinta un resultado de SELAE: combinación, extras, números destacados, bote y tabla de premios */
  function pintarSelae(rejilla, r) {
    var caja = rejilla.querySelector("[data-resultado-" + r.id + "]");
    if (!caja || !r.fecha) return;
    var u = rejilla.querySelector("[data-ultimo-" + r.id + "]");
    if (u) u.textContent = legible(deIso(r.fecha));
    rellenarSelae(caja, r);
  }
  function deIso(t) { var p = t.split("-"); return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])); }
  function rellenarSelae(caja, r) {
    caja.textContent = "";
    if (r.combinacion && r.combinacion.length) caja.appendChild(grupoBolas(r.combinacion));
    (r.extras || []).forEach(function (x) { if (x.valores && x.valores.length) caja.appendChild(grupoBolas(x.valores, true, x.etiqueta)); });
    (r.destacados || []).forEach(function (x) {
      var d = nodo("p", "loto-destacado" + (String(x.valor).indexOf("·") > -1 ? " loto-destacado--lista" : ""));
      d.appendChild(nodo("span", null, x.etiqueta));
      d.appendChild(nodo("b", null, String(x.valor)));
      caja.appendChild(d);
    });
    if (r.partidos && r.partidos.length) caja.appendChild(tablaPartidos(r));
    if (r.bote) caja.appendChild(nodo("p", "loto-tarjeta__bote", "Bote del próximo sorteo: " + euros(r.bote)));
    if (r.premios && r.premios.length) {
      var det = nodo("details", "loto-premios");
      det.appendChild(nodo("summary", null, "Premios"));
      var conAcert = r.premios.some(function (q) { return q.acertantes != null; });
      var tb = nodo("table"), cab = nodo("tr");
      (conAcert ? ["Categoría", "Acertantes", "Premio"] : ["Categoría", "Premio"]).forEach(function (h) { cab.appendChild(nodo("th", null, h)); });
      tb.appendChild(cab);
      r.premios.forEach(function (q) {
        var tr = nodo("tr");
        tr.appendChild(nodo("td", null, q.categoria));
        if (conAcert) tr.appendChild(nodo("td", null, q.acertantes == null ? "—" : new Intl.NumberFormat("es-ES").format(q.acertantes)));
        tr.appendChild(nodo("td", null, q.premio == null ? "—" : euros(q.premio)));
        tb.appendChild(tr);
      });
      det.appendChild(tb);
      caja.appendChild(det);
    }
  }

  /* ONCE */
  function bolas(numero) {
    var t = String(numero || "").trim();
    if (/^\d+(,\d+)+$/.test(t)) return t.split(",");
    return null;
  }
  /* Tarjeta de un juego de la ONCE: número, serie (o soles) y adicionales de cada sorteo */
  function tarjetaOnce(j) {
    var t = nodo("article", "loto-tarjeta loto-tarjeta--once");
    var cab = nodo("header", "loto-tarjeta__cabecera");
    cab.innerHTML = '<svg class="loto-icono" viewBox="0 0 32 32" aria-hidden="true"><path d="M4 9h24v4a3 3 0 0 0 0 6v4H4v-4a3 3 0 0 0 0-6z" fill="none" stroke="currentColor" stroke-width="2.5"/><path d="M12 13h10M12 18h7" stroke="currentColor" stroke-width="2"/></svg>';
    cab.appendChild(nodo("h3", null, j.juego));
    cab.appendChild(nodo("p", "loto-tarjeta__fecha", j.fecha_texto));
    t.appendChild(cab);
    var cuerpo = nodo("div", "loto-tarjeta__cuerpo");
    j.resultados.forEach(function (r) {
      var fila = nodo("div", "loto-fila");
      if (r.sorteo) fila.appendChild(nodo("span", "loto-fila__sorteo", "Sorteo " + r.sorteo));
      var b = bolas(r.numero);
      if (b) {
        var g = nodo("span", "loto-bolas");
        b.forEach(function (x) { g.appendChild(nodo("span", "loto-bola", x)); });
        fila.appendChild(g);
      } else {
        fila.appendChild(nodo("span", "loto-numero", r.numero));
      }
      if (r.serie) {
        var s = bolas(r.serie);
        if (s) {
          var gs = nodo("span", "loto-bolas loto-bolas--extra");
          gs.appendChild(nodo("span", "loto-fila__etiqueta", "Soles"));
          s.forEach(function (x) { gs.appendChild(nodo("span", "loto-bola loto-bola--extra", x)); });
          fila.appendChild(gs);
        } else fila.appendChild(nodo("span", "loto-fila__serie", "Serie " + r.serie));
      }
      if (r.adicional) fila.appendChild(nodo("span", "loto-fila__extra", "Adicionales: " + r.adicional.split("-").join(" · ")));
      cuerpo.appendChild(fila);
    });
    if (j.bote) cuerpo.appendChild(nodo("p", "loto-tarjeta__bote", "Bote: " + new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(j.bote)));
    t.appendChild(cuerpo);
    return t;
  }
  var once = doc.querySelector("[data-once]");
  if (once) {
    fetch("/loterias/once.json?t=" + Math.floor(Date.now() / 600000), { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        once.textContent = "";
        if (!d.juegos || !d.juegos.length) { once.appendChild(nodo("p", "loto-tarjeta__cargando", "Los resultados de la ONCE no están disponibles ahora mismo.")); return; }
        d.juegos.forEach(function (j) { once.appendChild(tarjetaOnce(j)); });
        var act = doc.querySelector("[data-once-actualizado]");
        if (act && d.actualizado) act.textContent = "Última comprobación: " + new Date(d.actualizado).toLocaleString("es-ES", { timeZone: "Europe/Madrid", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" }) + ".";
      })
      .catch(function () { once.textContent = ""; once.appendChild(nodo("p", "loto-tarjeta__cargando", "Los resultados de la ONCE no están disponibles ahora mismo.")); });
  }
  /* Sorteos anteriores: /loterias/historico/indice.json lista los juegos y fechas guardados (selae.py y once.py) */
  var buscador = doc.querySelector("[data-historico]");
  if (buscador) {
    var selJuego = buscador.querySelector("[name=juego]"), selFecha = buscador.querySelector("[name=fecha]");
    var salidaHist = doc.querySelector("[data-historico-resultado]"), indice = [];
    var cfgSelae = [];
    try { cfgSelae = JSON.parse((doc.querySelector("[data-selae]") || buscador).getAttribute("data-selae") || "[]"); } catch (e) {}
    var orden = cfgSelae.map(function (j) { return j.id; });
    var aviso = function (t) { salidaHist.textContent = ""; salidaHist.appendChild(nodo("p", "loto-tarjeta__cargando", t)); };
    var conAnyo = function (iso) { var f = deIso(iso); return legible(f) + " de " + f.getUTCFullYear(); };
    var rellenarFechas = function () {
      var j = indice.filter(function (x) { return x.clave === selJuego.value; })[0];
      selFecha.textContent = "";
      (j ? j.fechas : []).forEach(function (f) { var o = nodo("option", null, conAnyo(f)); o.value = f; selFecha.appendChild(o); });
    };
    var mostrar = function () {
      var clave = selJuego.value, fecha = selFecha.value;
      if (!clave || !fecha) return;
      aviso("Buscando el sorteo…");
      fetch("/loterias/historico/" + clave + "-" + fecha.slice(0, 4) + ".json", { cache: "no-store" })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var r = (d.sorteos || {})[fecha];
          if (!r) { aviso("No tenemos guardado ese sorteo."); return; }
          var t;
          if (clave.indexOf("ONCE-") === 0) t = tarjetaOnce(r);
          else {
            var cfg = cfgSelae.filter(function (j) { return j.id === clave; })[0] || {};
            t = nodo("article", "loto-tarjeta");
            if (cfg.color) t.style.setProperty("--c", cfg.color);
            var cab = nodo("header", "loto-tarjeta__cabecera"), ic = doc.querySelector("#sorteo-" + clave.toLowerCase() + " .loto-icono");
            if (ic) cab.appendChild(ic.cloneNode(true));
            cab.appendChild(nodo("h3", null, d.nombre || cfg.nombre || clave));
            cab.appendChild(nodo("p", "loto-tarjeta__fecha", conAnyo(fecha)));
            t.appendChild(cab);
            var cuerpo = nodo("div", "loto-tarjeta__cuerpo loto-tarjeta__cuerpo--selae"), caja = nodo("div", "loto-tarjeta__resultado");
            rellenarSelae(caja, r);
            cuerpo.appendChild(caja);
            t.appendChild(cuerpo);
          }
          salidaHist.textContent = "";
          salidaHist.appendChild(t);
          if (raiz.history && raiz.history.replaceState) raiz.history.replaceState(null, "", "?juego=" + encodeURIComponent(clave) + "&fecha=" + fecha + "#sorteos-anteriores");
        })
        .catch(function () { aviso("No se ha podido cargar ese sorteo. Inténtalo de nuevo en unos minutos."); });
    };
    fetch("/loterias/historico/indice.json?t=" + Math.floor(Date.now() / 600000), { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        indice = (d.juegos || []).filter(function (j) { return j.fechas && j.fechas.length; });
        indice.sort(function (a, b) {
          var ia = orden.indexOf(a.clave), ib = orden.indexOf(b.clave);
          ia = ia < 0 ? 99 : ia; ib = ib < 0 ? 99 : ib;
          return ia - ib || a.nombre.localeCompare(b.nombre, "es");
        });
        if (!indice.length) { buscador.hidden = true; aviso("Todavía no hay sorteos guardados en el buscador."); return; }
        indice.forEach(function (j) { var o = nodo("option", null, (j.clave.indexOf("ONCE-") === 0 ? "ONCE · " : "") + j.nombre); o.value = j.clave; selJuego.appendChild(o); });
        var q = new URLSearchParams(raiz.location.search);
        if (q.get("juego") && indice.some(function (j) { return j.clave === q.get("juego"); })) selJuego.value = q.get("juego");
        rellenarFechas();
        if (q.get("fecha")) { selFecha.value = q.get("fecha"); if (selFecha.value === q.get("fecha")) mostrar(); }
        buscador.hidden = false;
      })
      .catch(function () { buscador.hidden = true; aviso("El buscador de sorteos anteriores no está disponible ahora mismo."); });
    selJuego.addEventListener("change", rellenarFechas);
    buscador.addEventListener("submit", function (e) { e.preventDefault(); mostrar(); });
  }
})(typeof window !== "undefined" ? window : this);
