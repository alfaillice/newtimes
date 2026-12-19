// Cálculo del último sorteo con resultado (node tests/loterias.test.cjs)
const assert = require("assert");
const L = require("../static/js/loterias.js");
const emil = { 2: "22:00", 5: "22:00" };
// Sábado 12/12/2026 a las 18:00 -> viernes 11
assert.strictEqual(L.aaaammdd(L.ultimoSorteo(emil, { y: 2026, m: 12, d: 12, min: 18 * 60 })), "20261211");
// Viernes 11/12 a las 21:00 (aún sin resultado) -> martes 8
assert.strictEqual(L.aaaammdd(L.ultimoSorteo(emil, { y: 2026, m: 12, d: 11, min: 21 * 60 })), "20261208");
// Viernes 11/12 a las 23:00 -> el mismo viernes
assert.strictEqual(L.aaaammdd(L.ultimoSorteo(emil, { y: 2026, m: 12, d: 11, min: 23 * 60 })), "20261211");
// Lotería Nacional: sábado a las 15:00 -> ese sábado; a las 12:00 -> jueves
const lnac = { 4: "21:30", 6: "14:30" };
assert.strictEqual(L.aaaammdd(L.ultimoSorteo(lnac, { y: 2026, m: 12, d: 12, min: 15 * 60 })), "20261212");
assert.strictEqual(L.aaaammdd(L.ultimoSorteo(lnac, { y: 2026, m: 12, d: 12, min: 12 * 60 })), "20261210");
// Cambio de año: 1 de enero de 2027 (viernes) a las 10:00 -> martes 29/12/2026
assert.strictEqual(L.aaaammdd(L.ultimoSorteo(emil, { y: 2027, m: 1, d: 1, min: 600 })), "20261229");
assert.deepStrictEqual(L.bolas("01,21,22"), ["01", "21", "22"]);
assert.strictEqual(L.bolas("87407"), null);
// Próximo sorteo: sábado 12/12 a las 18:00 -> martes 15 a las 22:00; viernes 11 a las 21:00 -> ese viernes
const pr = L.proximoSorteo(emil, { y: 2026, m: 12, d: 12, min: 18 * 60 });
assert.strictEqual(L.aaaammdd(pr.fecha), "20261215"); assert.strictEqual(pr.hora, "22:00");
assert.strictEqual(L.aaaammdd(L.proximoSorteo(emil, { y: 2026, m: 12, d: 11, min: 21 * 60 }).fecha), "20261211");
console.log("loterias: ok");

const navidad = {...lnac, "2026-12-19": null};
assert.strictEqual(L.aaaammdd(L.ultimoSorteo(navidad,{y:2026,m:12,d:19,min:19*60})), "20261217");
assert.strictEqual(L.aaaammdd(L.proximoSorteo(navidad,{y:2026,m:12,d:19,min:19*60}).fecha), "20261224");
