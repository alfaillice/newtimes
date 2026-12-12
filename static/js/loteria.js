/* Comprobador de la Lotería de Navidad de NewTimes.news.
   Lee /loteria-de-navidad/resultados.json (lo genera build.py y lo actualiza el servidor durante el sorteo)
   y calcula en el navegador el premio de cada número. Los números guardados se quedan solo en este navegador. */
(function (raiz) {
  "use strict";

  function cinco(n) {
    var s = String(n == null ? "" : n).replace(/\D/g, "");
    return s.length && s.length <= 5 ? ("00000" + s).slice(-5) : "";
  }
  function vecino(num, d) { return cinco((parseInt(num, 10) + d + 100000) % 100000); }

  /* Premio de un décimo: lista de conceptos acumulables, según el programa oficial del sorteo. */
  function premiosDe(numero, r, p) {
    var n = cinco(numero), lista = [];
    if (!n || !r) return lista;
    function add(c, imp) { lista.push({ concepto: c, importe: imp }); }
    var mayores = [["primero", "Primer premio (el Gordo)"], ["segundo", "Segundo premio"], ["tercero", "Tercer premio"]];
    mayores.forEach(function (m) { if (r[m[0]] && n === cinco(r[m[0]])) add(m[1], p[m[0]]); });
    (r.cuartos || []).forEach(function (x) { if (n === cinco(x)) add("Cuarto premio", p.cuarto); });
    (r.quintos || []).forEach(function (x) { if (n === cinco(x)) add("Quinto premio", p.quinto); });
    if ((r.pedrea || []).some(function (x) { return n === cinco(x); })) add("Pedrea", p.pedrea);
    var aprox = [["primero", "aprox_primero", "del Gordo"], ["segundo", "aprox_segundo", "del segundo"], ["tercero", "aprox_tercero", "del tercero"]];
    aprox.forEach(function (a) {
      var g = cinco(r[a[0]]);
      if (g && (n === vecino(g, -1) || n === vecino(g, 1))) add("Aproximación " + a[2] + " (número " + (n === vecino(g, -1) ? "anterior" : "posterior") + ")", p[a[1]]);
    });
    var conCentena = [["primero", "del Gordo"], ["segundo", "del segundo"], ["tercero", "del tercero"]]
      .map(function (c) { return [cinco(r[c[0]]), c[1]]; })
      .concat((r.cuartos || []).map(function (x) { return [cinco(x), "de un cuarto premio"]; }));
    conCentena.forEach(function (c) {
      if (c[0] && n !== c[0] && n.slice(0, 3) === c[0].slice(0, 3)) add("Centena " + c[1], p.centena);
    });
    [["primero", "del Gordo"], ["segundo", "del segundo"], ["tercero", "del tercero"]].forEach(function (c) {
      var g = cinco(r[c[0]]);
      if (g && n !== g && n.slice(3) === g.slice(3)) add("Dos últimas cifras " + c[1], p.dos_cifras);
    });
    var gordo = cinco(r.primero);
    if (gordo && n !== gordo && n.slice(4) === gordo.slice(4)) add("Reintegro", p.reintegro);
    return lista;
  }

  /* Total por la cantidad jugada, con la retención de Hacienda (20 % de lo que supera la parte exenta). */
  function calcular(numero, jugado, datos) {
    var lista = premiosDe(numero, datos.resultados, datos.premios_decimo);
    var factor = (jugado || datos.precio_decimo) / datos.precio_decimo;
    var bruto = lista.reduce(function (s, x) { return s + x.importe; }, 0) * factor;
    var exento = datos.exento_por_decimo * factor;
    var retencion = bruto > exento ? (bruto - exento) * datos.gravamen : 0;
    return { lista: lista, bruto: bruto, retencion: retencion, neto: bruto - retencion, factor: factor };
  }

  var api = { premiosDe: premiosDe, calcular: calcular, cinco: cinco };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }

  /* ---------- Interfaz ---------- */
  var doc = raiz.document, caja = doc.querySelector("[data-loteria]");
  if (!caja) return;
  var euros = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: 2 });
  var CLAVE = "nt-loteria-" + caja.getAttribute("data-anio");
  var datos = null, guardados = [];
  try { guardados = JSON.parse(localStorage.getItem(CLAVE) || "[]"); } catch (e) { guardados = []; }

  var form = caja.querySelector("[data-form]"), salida = caja.querySelector("[data-salida]");
  var lista = caja.querySelector("[data-mis-numeros]"), estado = caja.querySelector("[data-estado]");
  var premiados = doc.querySelector("[data-premiados]");

  function hayResultados() { return datos && datos.resultados && cinco(datos.resultados.primero); }

  function texto(el, t) { el.textContent = t; return el; }
  function nodo(tag, cls, t) { var e = doc.createElement(tag); if (cls) e.className = cls; if (t != null) e.textContent = t; return e; }

  function describir(num, jugado) {
    var div = nodo("div", "loteria__resultado");
    if (!hayResultados()) {
      div.appendChild(nodo("p", "loteria__titular", "Número " + num + " guardado."));
      div.appendChild(nodo("p", null, "El sorteo aún no ha empezado. Vuelve el 22 de diciembre: esta página comprobará tus números sola."));
      return div;
    }
    var c = calcular(num, jugado, datos);
    if (!c.lista.length) {
      div.appendChild(nodo("p", "loteria__titular", "El " + num + " no tiene premio" + (datos.resultados.completo ? "." : " por ahora.")));
      if (!datos.resultados.completo) div.appendChild(nodo("p", null, "La pedrea aún no está completa: la comprobación se repite sola cada minuto."));
      return div;
    }
    div.classList.add("loteria__resultado--premio");
    div.appendChild(nodo("p", "loteria__titular", "¡El " + num + " tiene premio! " + euros.format(c.bruto) + (c.factor !== 1 ? " por " + euros.format(jugado) + " jugados" : " por décimo")));
    var ul = nodo("ul", "loteria__conceptos");
    c.lista.forEach(function (x) { ul.appendChild(nodo("li", null, x.concepto + ": " + euros.format(x.importe * c.factor))); });
    div.appendChild(ul);
    if (c.retencion) div.appendChild(nodo("p", null, "Hacienda retiene " + euros.format(c.retencion) + ". Cobras " + euros.format(c.neto) + "."));
    else div.appendChild(nodo("p", null, "Este premio está exento: no paga impuestos."));
    if (!datos.resultados.completo) div.appendChild(nodo("p", "loteria__nota", "Resultado provisional: falta la lista oficial completa."));
    return div;
  }

  function pintarLista() {
    lista.textContent = "";
    if (!guardados.length) { lista.hidden = true; return; }
    lista.hidden = false;
    lista.appendChild(nodo("h3", "loteria__subtitulo", "Tus números"));
    guardados.forEach(function (g, i) {
      var fila = nodo("div", "loteria__fila");
      fila.appendChild(describir(g.n, g.j));
      var b = nodo("button", "loteria__quitar", "Quitar");
      b.type = "button";
      b.setAttribute("aria-label", "Quitar el número " + g.n);
      b.addEventListener("click", function () { guardados.splice(i, 1); guardar(); pintarLista(); });
      fila.appendChild(b);
      lista.appendChild(fila);
    });
  }
  function guardar() { try { localStorage.setItem(CLAVE, JSON.stringify(guardados.slice(0, 40))); } catch (e) {} }

  function pintarPremiados() {
    if (!premiados || !hayResultados()) return;
    var r = datos.resultados, p = datos.premios_decimo;
    premiados.hidden = false;
    var cuerpo = premiados.querySelector("[data-premiados-lista]");
    cuerpo.textContent = "";
    function fila(nombre, nums, imp) {
      nums = (nums || []).map(cinco).filter(Boolean);
      if (!nums.length) return;
      var dt = nodo("dt", null, nombre + " (" + euros.format(imp) + " al décimo)"), dd = nodo("dd", "loteria__numeros");
      nums.forEach(function (x) { dd.appendChild(nodo("span", "loteria__bola", x)); });
      cuerpo.appendChild(dt); cuerpo.appendChild(dd);
    }
    fila("Primer premio", [r.primero], p.primero);
    fila("Segundo premio", [r.segundo], p.segundo);
    fila("Tercer premio", [r.tercero], p.tercero);
    fila("Cuartos premios", r.cuartos, p.cuarto);
    fila("Quintos premios", r.quintos, p.quinto);
    var gordo = cinco(r.primero);
    if (gordo) {
      var dt = nodo("dt", null, "Reintegro (" + euros.format(p.reintegro) + " al décimo)"), dd = nodo("dd", "loteria__numeros");
      dd.appendChild(nodo("span", "loteria__bola", "…" + gordo.slice(4)));
      cuerpo.appendChild(dt); cuerpo.appendChild(dd);
    }
    var nota = premiados.querySelector("[data-premiados-nota]");
    texto(nota, (r.completo ? "Lista completa" : "Resultados provisionales") + (r.actualizado ? ", actualizados a las " + new Date(r.actualizado).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Madrid" }) : "") + ". " + (r.pedrea ? r.pedrea.length : 0) + " números de la pedrea cargados de 1.794.");
  }

  function pintarEstado() {
    if (!datos) return;
    var r = datos.resultados || {};
    if (hayResultados()) texto(estado, r.completo ? "Ya está la lista completa de premios del sorteo." : "El sorteo está en marcha o acaba de terminar: los resultados se actualizan solos cada minuto.");
    else texto(estado, "El sorteo es el 22 de diciembre desde las 8:30. Guarda ya tus números y esta página los comprobará sola.");
  }

  function cargar() {
    return fetch("/loteria-de-navidad/resultados.json?t=" + Date.now(), { cache: "no-store" })
      .then(function (x) { return x.json(); })
      .then(function (j) { datos = j; pintarEstado(); pintarPremiados(); pintarLista(); })
      .catch(function () { texto(estado, "No se han podido cargar los resultados. Recarga la página en unos minutos."); });
  }

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var num = cinco(form.numero.value), jugado = parseFloat(String(form.jugado.value).replace(",", ".")) || (datos ? datos.precio_decimo : 20);
    salida.textContent = "";
    if (!num) { salida.appendChild(nodo("p", "loteria__error", "Escribe un número de hasta cinco cifras.")); return; }
    if (!guardados.some(function (g) { return g.n === num && g.j === jugado; })) { guardados.unshift({ n: num, j: jugado }); guardar(); }
    pintarLista();
    form.numero.value = "";
    form.numero.focus();
  });

  cargar().then(function () {
    var hoy = new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Madrid" });
    if (datos && hoy === datos.fecha && !(datos.resultados && datos.resultados.completo)) setInterval(cargar, 60000);
  });
})(typeof window !== "undefined" ? window : this);
