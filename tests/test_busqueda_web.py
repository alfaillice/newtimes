import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion" / "servidor"))
import redactor  # noqa: E402


def respuesta(urls_vistas, urls_elegidas, busquedas=2):
    return {"content": [
        {"type": "server_tool_use", "name": "web_search"},
        {"type": "web_search_tool_result", "content": [{"type": "web_search_result", "url": u, "title": "T"} for u in urls_vistas]},
        {"type": "text", "text": json.dumps({"urls": urls_elegidas})},
    ], "usage": {"input_tokens": 10, "output_tokens": 5, "server_tool_use": {"web_search_requests": busquedas}}}


class BusquedaWebTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.p = mock.patch.object(redactor, "ESTADO", self.tmp)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_solo_urls_vistas_admitidas_y_de_medios_nuevos(self):
        vistas = ["https://www.elmundo.es/a.html", "https://www.europapress.es/b.html",
                  "https://www.youtube.com/watch?v=x", "https://www.abc.es/c.html"]
        elegidas = vistas + ["https://www.larazon.es/inventada.html"]
        with mock.patch.object(redactor, "_llamar_con_busqueda", return_value=respuesta(vistas, elegidas)):
            r = redactor.buscar_en_web("t", "r", "2026-12-01", {"europapress.es"}, maximo=5)
        self.assertEqual([x["url"] for x in r], ["https://www.elmundo.es/a.html", "https://www.abc.es/c.html"])

    def test_tope_diario(self):
        with mock.patch.dict(redactor.BUSQUEDAS_DIA, {"ampliar": 3}), \
             mock.patch.object(redactor, "_llamar_con_busqueda", return_value=respuesta([], [], 2)) as m:
            redactor.buscar_en_web("t", "r", "d", set(), uso="ampliar")
            redactor.buscar_en_web("t", "r", "d", set(), uso="ampliar")
        self.assertEqual(m.call_count, 1)
        self.assertEqual(redactor._contar_busquedas("nuevas"), 0)

    def test_redactar_exige_tres_medios(self):
        tema = {"tema": "x", "seccion": "espana", "items": [
            {"url": "https://www.elmundo.es/a", "titulo": "a", "resumen": "", "medio": "El Mundo"},
            {"url": "https://www.abc.es/b", "titulo": "b", "resumen": "", "medio": "ABC"}]}
        leer = lambda it: {**it, "texto": "x" * 900}  # noqa: E731
        with mock.patch.object(redactor, "_fuente", side_effect=leer), \
             mock.patch.object(redactor, "buscar_en_web", return_value=[]), \
             mock.patch.object(redactor, "fuente_original", return_value=None), \
             mock.patch.object(redactor, "descartar") as desc, \
             mock.patch.object(redactor, "_escribir") as esc:
            self.assertIsNone(redactor.redactar(tema, {"nombre": "A", "estilo": "x"}, ""))
        esc.assert_not_called()
        self.assertIn("menos de 3 medios", desc.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
