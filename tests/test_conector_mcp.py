"""Conector MCP (conector_mcp/datos.py): búsqueda, últimas noticias y lectura de una noticia.

Usa una web de muestra mínima creada en una carpeta temporal; no necesita red ni el paquete mcp.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from conector_mcp import datos as D  # noqa: E402

ARTICULO = """<!doctype html><html><head>
<meta property="og:title" content="El Elche ficha a Coudet">
<meta property="article:published_time" content="2026-12-20T00:37:00+01:00">
<meta property="article:modified_time" content="2026-12-20T01:00:00+01:00">
<meta property="article:section" content="Deportes">
<meta property="article:tag" content="Elche CF"><meta property="article:tag" content="LaLiga">
</head><body><article class="articulo"><header>
<h1 class="articulo__titulo">El Elche ficha a Coudet</h1>
<p class="articulo__entradilla">El argentino releva a Anselmi.</p>
<a class="articulo__autor" href="/equipo/pedro-gonzalez/">Pedro González</a></header>
<div class="articulo__cuerpo"><p>Primer párrafo &amp; más.</p>
<figure class="articulo__foto"><figcaption>Pie de foto que no debe salir</figcaption></figure>
<aside class="anuncio"><p>Publicidad</p><ins class="adsbygoogle"></ins></aside>
<h2>Claves</h2><ul><li>Uno</li><li>Dos</li></ul><script>var x = 1;</script></div>
<aside class="fuentes" aria-labelledby="fuentes-titulo"><h2>Fuentes de esta noticia</h2><ul role="list">
<li><span class="fuentes__medio">El País</span> <a href="https://elpais.com/x.html">Coudet, nuevo entrenador</a></li>
</ul><p class="fuentes__nota">Nota</p></aside></article></body></html>"""


def crear_web_muestra(web: Path) -> None:
    """Web construida mínima: índices de las dos ediciones, feed del directo y una noticia."""
    es = [{"t": "El Elche ficha a Coudet", "e": "El argentino releva a Anselmi.", "s": "Deportes",
           "u": "/2026/12/20/elche-ficha-coudet/", "f": "20/12/2026", "g": ["Elche CF", "LaLiga"]},
          {"t": "La Lotería de Navidad reparte el Gordo", "e": "El 79432 cae en Madrid.", "s": "Loterías",
           "u": "/2026/12/22/loteria-navidad-gordo/", "f": "22/12/2026", "g": ["Lotería de Navidad"]},
          {"t": "OpenAI presenta un modelo", "e": "Nuevo sistema de IA.", "s": "Tecnolog-IA",
           "u": "/2026/12/19/openai-modelo/", "f": "19/12/2026", "g": []}]
    en = [{"t": "Coudet named Elche coach", "e": "The Argentine replaces Contreras.", "s": "Sport",
           "u": "/en/2026/12/19/coudet-named-elche-coach/", "f": "19/12/2026", "g": ["Elche"]}]
    for ruta, datos in (("buscar/indice.json", es), ("en/search/indice.json", en)):
        (web / ruta).parent.mkdir(parents=True, exist_ok=True)
        (web / ruta).write_text(json.dumps(datos), encoding="utf-8")
    (web / "directo").mkdir()
    (web / "directo/feed.json").write_text(json.dumps({"noticias": [dict(es[0], h="2026-12-20T00:37:00+01:00",
                                                                            a="Pedro González")]}))
    art = web / "2026/12/20/elche-ficha-coudet/index.html"
    art.parent.mkdir(parents=True)
    art.write_text(ARTICULO, encoding="utf-8")


class ConectorMCP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        web = Path(cls.tmp.name)
        crear_web_muestra(web)
        cls.fuente = D.Fuente(str(web))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_busca_en_las_dos_ediciones_y_sin_tildes(self):
        ids = [r["id"] for r in D.buscar(self.fuente, "coudet")]
        self.assertEqual(set(ids), {"/2026/12/20/elche-ficha-coudet/", "/en/2026/12/19/coudet-named-elche-coach/"})
        self.assertEqual(D.buscar(self.fuente, "loteria navidad")[0]["id"], "/2026/12/22/loteria-navidad-gordo/")
        self.assertEqual(D.buscar(self.fuente, "coudet", edicion="en")[0]["edicion"], "en")
        self.assertEqual(D.buscar(self.fuente, "zzzz"), [])
        self.assertTrue(D.buscar(self.fuente, "coudet")[0]["url"].startswith("https://newtimes.news/"))

    def test_ultimas_por_edicion_y_seccion(self):
        self.assertEqual(D.ultimas(self.fuente, "es")[0]["autor"], "Pedro González")
        self.assertEqual([n["id"] for n in D.ultimas(self.fuente, "es", "tecnologia")], ["/2026/12/19/openai-modelo/"])
        self.assertEqual(D.ultimas(self.fuente, "en")[0]["seccion"], "Sport")  # sin feed: usa el índice
        with self.assertRaises(ValueError):
            D.ultimas(self.fuente, "fr")

    def test_secciones(self):
        self.assertIn("Loterías", [s["seccion"] for s in D.secciones(self.fuente, "es")])

    def test_lee_noticia_sin_fotos_anuncios_ni_scripts(self):
        n = D.leer_noticia(self.fuente, "https://www.newtimes.news/2026/12/20/elche-ficha-coudet")
        self.assertEqual(n["titulo"], "El Elche ficha a Coudet")
        self.assertEqual(n["autor"], "Pedro González")
        self.assertEqual(n["seccion"], "Deportes")
        self.assertEqual(n["etiquetas"], ["Elche CF", "LaLiga"])
        self.assertIn("Primer párrafo & más.", n["texto"])
        self.assertIn("## Claves", n["texto"])
        for fuera in ("Pie de foto", "Publicidad", "var x"):
            self.assertNotIn(fuera, n["texto"])
        self.assertEqual(n["fuentes"], [{"medio": "El País", "titulo": "Coudet, nuevo entrenador",
                                         "url": "https://elpais.com/x.html"}])

    def test_rechaza_ids_fuera_del_periodico(self):
        for malo in ("/../etc/passwd", "https://otro.com/2026/12/20/x/", "/supervision/", ""):
            with self.assertRaises(ValueError):
                D.leer_noticia(self.fuente, malo)
        with self.assertRaises(OSError):
            D.leer_noticia(self.fuente, "/2026/12/20/no-existe/")


class SeparadoDelMCPAdministrativo(unittest.TestCase):
    """El conector público no debe pisar el MCP administrativo del VPS (newtimes-mcp.service, puerto 8802)."""

    DEPLOY = RAIZ / "deploy"

    def test_nombres_propios(self):
        self.assertTrue((self.DEPLOY / "newtimes-mcp-publico.service").exists())
        self.assertFalse((self.DEPLOY / "newtimes-mcp.service").exists())
        script = (self.DEPLOY / "instalar-mcp-publico.sh").read_text(encoding="utf-8")
        unidad = (self.DEPLOY / "newtimes-mcp-publico.service").read_text(encoding="utf-8")
        # Solo se menciona newtimes-mcp.service para consultar su estado, nunca para instalarlo o reiniciarlo
        for orden in ("enable", "restart", "stop", "start", "disable"):
            self.assertNotRegex(script, rf"systemctl {orden}[^\n]*newtimes-mcp\.service")
        self.assertNotRegex(script, r"install [^\n]*/newtimes-mcp\.service")
        for ajeno in ("/opt/newtimes-mcp", "/etc/newtimes-mcp", "/var/lib/newtimes-mcp", "8802",
                      "sites-enabled/newtimes-mcp.conf", "snippets/newtimes-mcp.conf"):
            self.assertNotIn(ajeno, unidad)
            self.assertNotIn(ajeno, script.split("set -euo pipefail", 1)[1])
        self.assertIn("NEWTIMES_MCP_PUBLICO_PUERTO=3003", unidad)
        self.assertIn("mcp-publico-venv", unidad)
        self.assertIn("127.0.0.1:3003", (self.DEPLOY / "nginx-mcp-publico.conf").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
