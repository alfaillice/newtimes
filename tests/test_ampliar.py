import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion" / "servidor"))
import redactor  # noqa: E402

class AmpliarTests(unittest.TestCase):
    def test_busca_el_mismo_hecho_en_el_archivo_de_titulares(self):
        import json, tempfile
        redactor.EDICION = "es"
        tmp = Path(tempfile.mkdtemp())
        archivo = {
            "https://www.elespanol.com/espana/feijoo-perfiles-tecnicos.html": {"medio": "El Español", "dia": "2026-12-08",
                "titulo": "Feijóo quiere perfiles técnicos para las áreas económicas de su Gobierno", "resumen": ""},
            "https://www.europapress.es/otra.html": {"medio": "Europa Press", "dia": "2026-12-08",
                "titulo": "Feijóo perfiles técnicos Gobierno áreas económicas", "resumen": ""},
            "https://news.yahoo.com/feijoo.html": {"medio": "Yahoo", "dia": "2026-12-08",
                "titulo": "Feijóo perfiles técnicos Gobierno áreas económicas", "resumen": ""},
            "https://www.eldebate.com/viejo.html": {"medio": "El Debate", "dia": "2026-11-01",
                "titulo": "Feijóo perfiles técnicos Gobierno áreas económicas", "resumen": ""},
        }
        (tmp / "titulares-es.json").write_text(json.dumps(archivo))
        meta = {"titulo": "Feijóo priorizará perfiles técnicos para las áreas económicas", "fecha": "2026-12-08T23:21:00+01:00",
                "fuentes": [{"url": "https://www.europapress.es/nacional/x.html"}]}
        with mock.patch.object(redactor, "ESTADO", tmp):
            r = redactor.buscar_mismo_hecho(meta, {"europapress.es"})
        self.assertEqual([x["url"] for x in r], ["https://www.elespanol.com/espana/feijoo-perfiles-tecnicos.html"])

    def test_prompt_pide_claves_y_contraste(self):
        redactor.EDICION = "es"
        agente = {"nombre": "A", "estilo": "x"}
        _, u = redactor._prompts(agente, {"tema": "t", "seccion": "espana"}, "", redactor.datetime.now(redactor.TZ), "B")
        self.assertIn("## Claves", u)
        redactor.EDICION = "en"
        _, u = redactor._prompts(agente, {"tema": "t", "seccion": "spain"}, "", redactor.datetime.now(redactor.TZ), "### FUENTE 1")
        self.assertIn("## Key points", u)
        self.assertIn("### SOURCE 1", u)
        redactor.EDICION = "es"

    def test_lista_de_no_indexables(self):
        redactor.EDICION = "es"
        for ruta, meta, cuerpo in redactor.no_indexables("es")[:20]:
            self.assertFalse(meta.get("propio"))
            self.assertTrue(redactor._palabras_md(cuerpo) < 300 or len(redactor.medios(meta["fuentes"])) < 2)


if __name__ == "__main__":
    unittest.main()
