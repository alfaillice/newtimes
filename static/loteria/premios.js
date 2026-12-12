/* Premios del Sorteo de Navidad 2026, en euros por décimo (20 €). Cálculo puro: se prueba con tests/loteria.cjs */
(function (global) {
  const PREMIOS = { primero: 400000, segundo: 125000, tercero: 50000, cuarto: 20000, quinto: 6000, pedrea: 100,
    aprox1: 2000, aprox2: 1250, aprox3: 960, centena: 100, dosCifras: 100, reintegro: 20 };
  const EXENTO = 40000, TIPO = 0.20;
  const cinco = (n) => String(n).padStart(5, "0");

  /* Devuelve los conceptos premiados de un número: [{nombre, importe}]. Los conceptos compatibles se suman. */
  function conceptos(numero, r) {
    const salida = [];
    const anota = (nombre, importe) => salida.push({ nombre, importe });
    const mayores = [["primero", "Primer premio (El Gordo)", "aprox1", "del Gordo"],
      ["segundo", "Segundo premio", "aprox2", "del segundo"],
      ["tercero", "Tercer premio", "aprox3", "del tercero"]];
    for (const [clave, nombre, aprox, del] of mayores) {
      const p = r[clave];
      if (!p) continue;
      if (numero === p) { anota(nombre, PREMIOS[clave]); continue; }
      const n = Number(p);
      if (numero === cinco((n + 99999) % 100000) || numero === cinco((n + 1) % 100000))
        anota("Aproximación " + del, PREMIOS[aprox]);
      if (numero.slice(0, 3) === p.slice(0, 3)) anota("Centena " + del, PREMIOS.centena);
      if (numero.slice(3) === p.slice(3)) anota("Dos últimas cifras " + del, PREMIOS.dosCifras);
    }
    for (const p of r.cuartos || []) {
      if (numero === p) anota("Cuarto premio", PREMIOS.cuarto);
      else if (numero.slice(0, 3) === p.slice(0, 3)) anota("Centena de un cuarto premio", PREMIOS.centena);
    }
    if ((r.quintos || []).includes(numero)) anota("Quinto premio", PREMIOS.quinto);
    if ((r.pedrea || []).includes(numero)) anota("Pedrea", PREMIOS.pedrea);
    if (r.primero && numero !== r.primero && numero[4] === r.primero[4]) anota("Reintegro", PREMIOS.reintegro);
    return salida;
  }

  /* Hacienda retiene el 20 % de lo que exceda de 40.000 € en cada décimo; se reparte según lo jugado. */
  function calcula(numero, euros, r) {
    const lista = conceptos(numero, r);
    const porDecimo = lista.reduce((s, c) => s + c.importe, 0);
    const parte = euros / 20;
    const bruto = porDecimo * parte;
    const retencion = Math.max(0, porDecimo - EXENTO) * TIPO * parte;
    return { conceptos: lista, porDecimo, bruto, retencion, neto: bruto - retencion };
  }

  const api = { PREMIOS, conceptos, calcula };
  if (typeof module !== "undefined") module.exports = api; else global.Premios = api;
})(this);
