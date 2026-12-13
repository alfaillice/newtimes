/* Sección Loterías: fechas de los sorteos de SELAE (con enlace a su web) y resultados de la ONCE (/loterias/once.json). */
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
      var f = new Date(base - i * 86400000), dow = f.getUTCDay(), hora = dias[dow] || dias[String(dow)];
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
      var f = new Date(base + i * 86400000), dow = f.getUTCDay(), hora = dias[dow] || dias[String(dow)];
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
      var f = ultimoSorteo(j.dias), n = proximoSorteo(j.dias);
      if (u && f) u.textContent = legible(f);
      if (p && n) p.textContent = legible(n.fecha) + ", " + n.hora + " h";
    });
  }

  /* ONCE */
  function bolas(numero) {
    var t = String(numero || "").trim();
    if (/^\d+(,\d+)+$/.test(t)) return t.split(",");
    return null;
  }
  var once = doc.querySelector("[data-once]");
  if (once) {
    fetch("/loterias/once.json?t=" + Math.floor(Date.now() / 600000), { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        once.textContent = "";
        if (!d.juegos || !d.juegos.length) { once.appendChild(nodo("p", "loto-tarjeta__cargando", "Los resultados de la ONCE no están disponibles ahora mismo.")); return; }
        d.juegos.forEach(function (j) {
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
          once.appendChild(t);
        });
        var act = doc.querySelector("[data-once-actualizado]");
        if (act && d.actualizado) act.textContent = "Última comprobación: " + new Date(d.actualizado).toLocaleString("es-ES", { timeZone: "Europe/Madrid", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" }) + ".";
      })
      .catch(function () { once.textContent = ""; once.appendChild(nodo("p", "loto-tarjeta__cargando", "Los resultados de la ONCE no están disponibles ahora mismo.")); });
  }
})(typeof window !== "undefined" ? window : this);
