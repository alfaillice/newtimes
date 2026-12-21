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
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(R, "ESTADO", Path(tmp)), mock.patch.object(R, "GASTO", {"entrada": 0, "salida": 0}), mock.patch.dict("os.environ", {"NEWTIMES_MODELO": "claude-haiku-5-5", "NEWTIMES_PRECIO_ENTRADA": "0.10", "NEWTIMES_PRECIO_SALIDA": "0.50", "NEWTIMES_PRECIO_BUSQUEDA": "0.01"}):
            R.registrar_uso({"input_tokens": 200000, "output_tokens": 10000, "server_tool_use": {"web_search_requests": 2}})
            R.registrar_uso({"input_tokens": 20000, "output_tokens": 1000})
            self.assertAlmostEqual(R.GASTO["coste_mediciones"], 0.1475)
            registros = [json.loads(x) for x in next((Path(tmp)/"costes").glob("*.jsonl")).read_text().splitlines()]
            self.assertEqual(len(registros), 2)
            self.assertTrue(registros[0]["tramo_largo"])
            self.assertFalse(registros[1]["tramo_largo"])
