const assert = require("node:assert");
const { conceptos, calcula } = require("../static/loteria/premios.js");
const pedrea = [];
for (let i = 20000; pedrea.length < 1794; i += 7) pedrea.push(String(i).padStart(5, "0"));
const fijos = ["12345", "54321", "00777", "64680", "73579", "91111", "82222", "73333", "94444", "85555", "96666", "97777", "98888"];
assert(!pedrea.some((n) => fijos.includes(n)));
const r = { primero: "12345", segundo: "54321", tercero: "00777", cuartos: ["64680", "73579"], quintos: fijos.slice(5), pedrea };
// Comprobación global: un billete son 10 décimos y cada serie reparte 14.000.000 € en 15.304 premios.
let total = 0, premios = 0;
for (let i = 0; i < 100000; i++) {
  const c = conceptos(String(i).padStart(5, "0"), r);
  premios += c.filter((x) => !x.nombre.startsWith("Aproximación")).length + c.filter((x) => x.nombre.startsWith("Aproximación")).length;
  total += c.reduce((s, x) => s + x.importe, 0) * 10;
}
assert.strictEqual(total, 14000000);
assert.strictEqual(premios, 15304);
assert.strictEqual(calcula("12345", 20, r).neto, 328000);
assert.strictEqual(calcula("12345", 5, r).neto, 82000);
assert.strictEqual(calcula("54321", 20, r).neto, 108000);
assert.strictEqual(calcula("00777", 20, r).neto, 48000);
assert.strictEqual(calcula("12344", 20, r).porDecimo, 2100); // anterior al Gordo + centena
assert.strictEqual(calcula("99945", 20, r).porDecimo, 120);  // dos últimas cifras + reintegro
assert.strictEqual(calcula("00005", 20, r).porDecimo, 20);
assert.strictEqual(calcula("00000", 20, { primero: "99999" }).porDecimo, 0 + 0 + 2000);
console.log("OK");
