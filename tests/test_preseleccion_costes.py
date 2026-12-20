import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion" / "servidor"))
import redactor as R

class Prioridad(unittest.TestCase):
    def test_equilibrio(self):
        items = [{"id": i, "seccion": "espana"} for i in range(160)]
        items.extend({"id": 160+i, "seccion": "ciencia"} for i in range(8))
        items.extend({"id": 168+i, "seccion": "cultura"} for i in range(8))
        elegidos = R.preseleccion_editorial(items, ["espana", "ciencia", "cultura"], 40)
        self.assertEqual(len(elegidos), 40)
        self.assertIn(160, [i["id"] for i in elegidos])
        self.assertIn(168, [i["id"] for i in elegidos])
        self.assertEqual(len(items), 176)

    def test_contabilidad(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(R, "ESTADO", Path(tmp)), mock.patch.object(R, "GASTO", {"entrada": 0, "salida": 0}):
            resultado = R.IA.Resultado("texto", "openrouter", "modelo:free", 2000, 1000, 0., True)
            sin_dato = R.IA.Resultado("texto", "openrouter", "modelo:free", 3, 5, None, False)
            with mock.patch.object(R.IA, "generar", side_effect=[resultado, sin_dato]):
                R.claude("s", "u")
                R.claude("s", "u")
            registros = [json.loads(x) for x in next((Path(tmp)/"costes").glob("*.jsonl")).read_text().splitlines()]
            self.assertEqual(R.GASTO["entrada"], 2003)
            self.assertEqual(registros[0]["usd_estimados"], 0)
            self.assertTrue(registros[0]["coste_confirmado"])
            self.assertIsNone(registros[1]["usd_estimados"])
            self.assertFalse(registros[1]["coste_confirmado"])
