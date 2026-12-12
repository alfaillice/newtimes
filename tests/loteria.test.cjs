// Pruebas del cálculo de premios del comprobador de la Lotería de Navidad (node tests/loteria.test.cjs)
const assert = require("assert");
const L = require("../static/js/loteria.js");
const p = { primero: 400000, segundo: 125000, tercero: 50000, cuarto: 20000, quinto: 6000, pedrea: 100,
  aprox_primero: 2000, aprox_segundo: 1250, aprox_tercero: 960, centena: 100, dos_cifras: 100, reintegro: 20 };
const r = { primero: "79432", segundo: "70048", tercero: "90693", cuartos: ["11840", "61327"],
  quintos: ["04536", "41474", "16890", "60648", "62246", "37532", "36142", "25508"], pedrea: ["00123"], completo: true };
const d = { resultados: r, premios_decimo: p, precio_decimo: 20, exento_por_decimo: 40000, gravamen: 0.2 };
const total = (n) => L.premiosDe(n, r, p).reduce((s, x) => s + x.importe, 0);
assert.strictEqual(total("79432"), 400000);                // el Gordo no cobra su propia centena ni reintegro
assert.strictEqual(total("79431"), 2000 + 100);            // aproximación + centena del Gordo
assert.strictEqual(total("79400"), 100);                   // solo centena (no acaba en 2)
assert.strictEqual(total("00032"), 100 + 20);              // dos últimas cifras + reintegro
assert.strictEqual(total("12342"), 20);                    // reintegro
assert.strictEqual(total("00123"), 100);                   // pedrea
assert.strictEqual(total("55555"), 0);
assert.strictEqual(total("1"), 0);                          // se completa a 00001
assert.strictEqual(L.cinco("7"), "00007");
const g = L.calcular("79432", 20, d);
assert.strictEqual(g.retencion, (400000 - 40000) * 0.2);
assert.strictEqual(g.neto, 328000);
const parte = L.calcular("79432", 5, d);                   // participación de 5 €
assert.strictEqual(parte.bruto, 100000);
assert.strictEqual(parte.retencion, (100000 - 10000) * 0.2);
// Gordo 99999: la aproximación posterior es el 00000
assert.ok(L.premiosDe("00000", { ...r, primero: "99999" }, p).some((x) => x.concepto.startsWith("Aproximación del Gordo")));
console.log("loteria: ok");
