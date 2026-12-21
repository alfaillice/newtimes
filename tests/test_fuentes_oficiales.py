"""Motor de fuentes: organismos oficiales (se citan y van primero) y prensa confidencial (sin red ni API)."""
import importlib.util
import sys
import unittest
from pathlib import Path

SERVIDOR = Path(__file__).resolve().parents[1] / "redaccion" / "servidor"
sys.path.insert(0, str(SERVIDOR))
import oficiales  # noqa: E402

spec = importlib.util.spec_from_file_location("redactor", SERVIDOR / "redactor.py")
redactor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(redactor)


def f(url, titulo="t", texto="x" * 700, **kw):
    return {"url": url, "medio": "m", "titulo": titulo, "texto": texto, **kw}


class OficialTest(unittest.TestCase):
    def test_prioritarios(self):
        for url, nombre in [("https://www.ine.es/prensa/ipc_tabla.htm", "INE"),
                            ("https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-1", "BOE"),
                            ("https://www.aemet.es/es/noticias/2026/12/aviso", "AEMET"),
                            ("https://www.nasa.gov/missions/artemis/", "NASA"),
                            ("https://ec.europa.eu/eurostat/web/products-euro-indicators/w/2-01122026", "Eurostat"),
                            ("https://www.bde.es/wbe/es/noticias-eventos/", "Banco de España")]:
            o = oficiales.oficial(url)
            self.assertEqual(o["nombre"], nombre, url)
            self.assertTrue(o["prioritario"], url)

    def test_otros_oficiales_y_prensa(self):
        self.assertEqual(oficiales.oficial("https://commission.europa.eu/x")["nombre"], "Unión Europea")
        self.assertEqual(oficiales.oficial("https://www.ecb.europa.eu/press/x")["nombre"], "Banco Central Europeo")
        self.assertFalse(oficiales.oficial("https://www.lamoncloa.gob.es/x")["prioritario"])
        for prensa in ("https://elpais.com/a", "https://www.efe.com/b", "https://www.bbc.co.uk/c",
                       "https://www.nature.com/articles/x", "https://fakeine.es/x"):
            self.assertIsNone(oficiales.oficial(prensa), prensa)

    def test_publicas_solo_oficiales_y_con_nombre_del_organismo(self):
        fuentes = [{"medio": "El País", "url": "https://elpais.com/a", "titulo": "A"},
                   {"medio": "ine.es", "url": "https://www.ine.es/x", "titulo": "IPC noviembre"},
                   {"medio": "ine.es", "url": "https://www.ine.es/x", "titulo": "IPC noviembre"}]
        self.assertEqual(oficiales.publicas(fuentes), [{"medio": "INE", "titulo": "IPC noviembre", "url": "https://www.ine.es/x"}])
        self.assertEqual(oficiales.publicas(fuentes, "en")[0]["medio"], "Spain's National Statistics Institute (INE)")

    def test_prioritarios_para_por_tema(self):
        self.assertEqual(oficiales.prioritarios_para("El IPC sube al 3% en noviembre según el dato adelantado")[0]["nombre"], "INE")
        self.assertEqual(oficiales.prioritarios_para("La borrasca deja nevadas y aviso naranja")[0]["nombre"], "AEMET")
        self.assertEqual(oficiales.prioritarios_para("El euríbor baja y abarata la hipoteca")[0]["nombre"], "Banco de España")
        self.assertEqual(oficiales.prioritarios_para("El Real Madrid gana la Liga"), [])


class RedactorTest(unittest.TestCase):
    def test_oficiales_primero(self):
        fuentes = [f("https://elpais.com/a"), f("https://www.lamoncloa.gob.es/b"), f("https://www.ine.es/c")]
        self.assertEqual([x["url"] for x in redactor.ordenar_fuentes(fuentes)],
                         ["https://www.ine.es/c", "https://www.lamoncloa.gob.es/b", "https://elpais.com/a"])

    def test_bloque_anonimiza_la_prensa_y_nombra_al_organismo(self):
        bloque = redactor.bloque_fuentes([f("https://www.ine.es/c", "IPC"), f("https://elpais.com/a", "Sube el IPC"),
                                          f("https://www.abc.es/b", "El IPC sube")])
        self.assertIn("ORGANISMO OFICIAL INE", bloque)
        self.assertIn("medio de prensa 1 (confidencial", bloque)
        self.assertIn("medio de prensa 2 (confidencial", bloque)
        self.assertNotIn("FUENTE 2: m ", bloque)

    def test_buscar_oficial_no_busca_si_ya_hay_prioritario(self):
        llamadas = []
        original = redactor._llamar_con_busqueda
        redactor._llamar_con_busqueda = lambda *a, **k: llamadas.append(a) or {}
        try:
            self.assertIsNone(redactor.buscar_oficial("El IPC sube", [f("https://www.ine.es/c")]))
            self.assertIsNone(redactor.buscar_oficial("El Real Madrid gana", [f("https://elpais.com/a", "Gol")]))
        finally:
            redactor._llamar_con_busqueda = original
        self.assertEqual(llamadas, [])

    def test_buscar_oficial_solo_acepta_url_vista_del_organismo(self):
        respuesta = {"content": [
            {"type": "web_search_tool_result", "content": [{"url": "https://www.ine.es/dyngs/Prensa/IPC1125.htm", "title": "IPC"}]},
            {"type": "text", "text": '{"url": "https://www.ine.es/dyngs/Prensa/IPC1125.htm"}'}]}
        original, leer, contar = redactor._llamar_con_busqueda, redactor.texto_pagina, redactor._contar_busquedas
        dominios = []
        redactor._llamar_con_busqueda = lambda u, n, dominios_=None, **k: dominios.append(k.get("dominios")) or respuesta
        redactor.texto_pagina = lambda url: "dato oficial " * 100
        redactor._contar_busquedas = lambda uso, n=0: 0
        try:
            o = redactor.buscar_oficial("El IPC sube en noviembre", [f("https://elpais.com/a", "Sube el IPC")])
            respuesta["content"][1]["text"] = '{"url": "https://www.ine.es/inventada.htm"}'
            inventada = redactor.buscar_oficial("El IPC sube en noviembre", [f("https://elpais.com/a", "Sube el IPC")])
        finally:
            redactor._llamar_con_busqueda, redactor.texto_pagina, redactor._contar_busquedas = original, leer, contar
        self.assertEqual(o["medio"], "INE")
        self.assertTrue(o["oficial"])
        self.assertEqual(dominios[0], ["ine.es"])
        self.assertIsNone(inventada)

    def test_quita_bloque_fuentes_del_cuerpo(self):
        cuerpo = "Párrafo uno.\n\n**Fuentes de esta noticia**\n\n## Sources\n\nPárrafo dos."
        self.assertEqual(redactor.quitar_parrafos_medios(cuerpo), "Párrafo uno.\n\nPárrafo dos.")


if __name__ == "__main__":
    unittest.main()
