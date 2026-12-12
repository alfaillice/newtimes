(function () {
  const raiz = document.getElementById("loteria");
  if (!raiz) return;
  const $ = (id) => document.getElementById(id);
  const euro = (n) => n.toLocaleString("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: 2, useGrouping: "always" });
  /* Resultados inventados, solo para probar la herramienta antes del sorteo. */
  const EJEMPLO = { estado: "ejemplo", primero: "12345", segundo: "54321", tercero: "00777",
    cuartos: ["24680", "13579"], quintos: ["11111", "22222", "33333", "44444", "55555", "66666", "77777", "88888"], pedrea: ["12000", "98765"] };
  let oficiales = null, fallo = false;

  async function carga() {
    try {
      const resp = await fetch(raiz.dataset.resultados, { cache: "no-store" });
      if (!resp.ok) throw new Error(resp.status);
      oficiales = await resp.json();
      fallo = false;
    } catch (e) { fallo = true; }
    pintaEstado();
  }

  function pintaEstado() {
    const caja = $("loteria-estado");
    if (fallo && !oficiales) { caja.textContent = "No hemos podido cargar los resultados. Vuelve a intentarlo en unos minutos."; return; }
    const hora = oficiales.actualizado ? " Actualizado: " + new Date(oficiales.actualizado).toLocaleString("es-ES", { timeZone: "Europe/Madrid", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" }) + "." : "";
    caja.textContent = oficiales.estado === "completo" ? "Lista de premios cargada." + hora
      : oficiales.estado === "en_curso" ? "Sorteo en curso: resultados provisionales." + hora
      : "El sorteo se celebra el 22 de diciembre. Los resultados aparecerán aquí ese día.";
  }

  function fila(dl, nombre, valor) {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = nombre; dd.textContent = valor; dl.append(dt, dd);
  }

  function muestra(numero, euros, datos) {
    const caja = $("loteria-resultado");
    caja.hidden = false;
    caja.replaceChildren();
    caja.className = "loteria__resultado";
    const titulo = document.createElement("h2"), texto = document.createElement("p");
    caja.append(titulo, texto);
    if (datos.estado === "pendiente") {
      titulo.textContent = "Todavía no se ha sorteado";
      texto.textContent = "Guarda tu número " + numero + " y vuelve el 22 de diciembre.";
      return;
    }
    const r = Premios.calcula(numero, euros, datos);
    const aviso = datos.estado === "ejemplo" ? "EJEMPLO con números inventados. " : "";
    if (r.porDecimo === 0) {
      titulo.textContent = datos.estado === "en_curso" ? "De momento, sin premio" : "Esta vez no ha habido suerte";
      texto.textContent = aviso + "El " + numero + " no aparece entre los premiados" + (datos.estado === "en_curso" ? " publicados hasta ahora. El sorteo sigue." : ".");
      return;
    }
    caja.classList.add("es-premio");
    titulo.textContent = "¡Premio! " + euro(r.neto);
    texto.textContent = aviso + "Es lo que cobrarías, después de Hacienda, jugando " + euro(euros) + " al " + numero + ".";
    const dl = document.createElement("dl");
    for (const c of r.conceptos) fila(dl, c.nombre, euro(c.importe) + " por décimo");
    fila(dl, "Premio bruto para ti", euro(r.bruto));
    fila(dl, "Retención de Hacienda", euro(r.retencion));
    fila(dl, "Premio neto para ti", euro(r.neto));
    caja.append(dl);
  }

  function lee() {
    const numero = $("loteria-numero").value.trim();
    const euros = Number($("loteria-euros").value.replace(",", "."));
    const error = $("loteria-error");
    error.textContent = "";
    if (!/^\d{5}$/.test(numero)) error.textContent = "Escribe las 5 cifras del número, con los ceros iniciales.";
    else if (!(euros > 0 && euros <= 100000)) error.textContent = "Escribe cuántos euros juegas (por ejemplo, 20 por un décimo).";
    return error.textContent ? null : { numero, euros };
  }

  $("loteria-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const d = lee();
    if (!d) return;
    await carga();
    if (oficiales) muestra(d.numero, d.euros, oficiales);
  });
  $("loteria-ejemplo").addEventListener("click", () => {
    $("loteria-numero").value = "12344";
    if (!$("loteria-euros").value) $("loteria-euros").value = "20";
    const d = lee();
    if (d) muestra(d.numero, d.euros, EJEMPLO);
  });
  $("loteria-numero").addEventListener("input", (e) => { e.target.value = e.target.value.replace(/\D/g, ""); });
  carga();
})();
