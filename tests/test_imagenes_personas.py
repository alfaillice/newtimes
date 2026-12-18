import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build

PADRE = "File:Santiago Abascal Escuza.jpg"


def respuesta(*titulos):
    paginas = {str(i): {"index": i, "title": t, "imageinfo": [{
        "mime": "image/jpeg", "width": 2000, "height": 1300, "url": f"https://upload.example/{i}.jpg",
        "descriptionurl": f"https://commons.example/{i}",
        "extmetadata": {"LicenseShortName": {"value": "CC0"}, "Artist": {"value": "Autor"}}}]}
        for i, t in enumerate(titulos, 1)}
    return io.BytesIO(json.dumps({"query": {"pages": paginas}}).encode())


class ImagenesPersonasTests(unittest.TestCase):
    def setUp(self):
        self.cache = Path(tempfile.mkdtemp())

    def test_alias_y_exclusiones(self):
        self.assertEqual(build.persona_de("Santiago Abascal Vox")["nombre"], "Santiago Abascal")
        self.assertIsNotNone(build.persona_de("Abascal"))
        self.assertIsNone(build.persona_de("Santiago Abascal Escuza"))
        self.assertIsNone(build.persona_de("Congreso de los Diputados"))

    def test_la_foto_vetada_en_cache_no_se_reutiliza(self):
        clave = 'commons:buscar:["Santiago Abascal"]'
        (self.cache / "commons.json").write_text(json.dumps({clave: {"archivo_commons": PADRE}}))
        fijo = build.reglas_imagenes()["personas"][0]["commons"]
        with mock.patch("urllib.request.urlopen", return_value=respuesta(fijo)) as abrir:
            r = build.resolver_commons({"buscar": ["Santiago Abascal"]}, self.cache)
        self.assertEqual(r["archivo_commons"], fijo)
        self.assertIn("titles=", abrir.call_args[0][0].full_url)  # pide la foto fija, no busca

    def test_la_busqueda_salta_los_archivos_vetados(self):
        with mock.patch("urllib.request.urlopen", return_value=respuesta(PADRE, "File:Otro.jpg")):
            r = build.resolver_commons({"buscar": ["Abascal Escuza Llodio"]}, self.cache)
        self.assertEqual(r["archivo_commons"], "File:Otro.jpg")

    def test_sin_commons_usa_la_imagen_de_recurso(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("sin red")):
            r = build.resolver_commons({"buscar": ["Santiago Abascal"]}, self.cache, "en")
        self.assertEqual(r["archivo"], "img/personas/vox-recurso.jpg")
        self.assertEqual(r["licencia"], "propia")
        self.assertIn("Not a photograph", r["pie"])
        self.assertTrue((build.RAIZ / "static" / r["archivo"]).is_file())

    def test_commons_explicito_vetado_falla(self):
        with self.assertRaises(ValueError):
            build.resolver_commons({"commons": PADRE}, self.cache)


    def test_feijoo_usa_su_foto_fija_aunque_la_cache_tenga_otra(self):
        clave = 'commons:buscar:["Alberto Núñez Feijóo", "Feijóo portrait"]'
        (self.cache / "commons.json").write_text(json.dumps({clave: {"archivo_commons": "File:Logo PP.png"}}, ensure_ascii=False))
        with mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: respuesta("File:Alberto Núñez Feijóo 2025a (cropped).jpg")):
            r = build.resolver_commons({"buscar": ["Alberto Núñez Feijóo", "Feijóo portrait"]}, self.cache)
        # Desde la auditoría de licencias (16/12/2026) su foto fija es el retrato CC0 de Commons, no la de Expansión
        self.assertEqual(r["archivo_commons"], "File:Alberto Núñez Feijóo 2025a (cropped).jpg")
        self.assertEqual(r["licencia"], "cc0")
        self.assertIn("42e7dc59b0e213db", build.reglas_imagenes()["claves"])
        self.assertEqual(build.persona_de("Feijoo Congreso")["nombre"], "Alberto Núñez Feijóo")

    def test_imagen_web_vetada_no_se_publica(self):
        from types import SimpleNamespace
        art = SimpleNamespace(ruta_fuente="x", edicion="es", titulo="t")
        avisos = []
        with mock.patch.object(build.hashlib, "sha1", return_value=mock.Mock(hexdigest=lambda: "d21cc98075cc9802ffff")), \
             mock.patch("urllib.request.urlopen", side_effect=AssertionError("no debe descargar")):
            foto = build._descargar_y_optimizar(art, {"url": "https://ejemplo/logo.jpg"}, Path(tempfile.mkdtemp()), self.cache, avisos)
        self.assertIsNone(foto)
        self.assertIn("vetada", avisos[0])


class CandidatasTests(unittest.TestCase):
    def test_si_la_primera_no_sirve_prueba_la_siguiente(self):
        from types import SimpleNamespace
        cache, salida = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        art = SimpleNamespace(ruta_fuente="x", edicion="es", titulo="t", seccion={"nombre": "X", "color": "#123456"})
        llamadas = []

        def falso(art_, img, salida_, cache_, avisos):
            llamadas.append(img["archivo_commons"])
            if img["archivo_commons"] == "File:Gris.jpg":
                avisos.append("imagen en blanco y negro")
                return None
            return {"archivo": img["archivo_commons"]}

        with mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: respuesta("File:Gris.jpg", "File:Color.jpg")), \
             mock.patch.object(build, "_descargar_y_optimizar", side_effect=falso):
            foto = build._preparar_imagen(art, {"buscar": ["Abu Dhabi skyline"]}, salida, cache, [])
        self.assertEqual(foto["archivo"], "File:Color.jpg")
        self.assertEqual(llamadas, ["File:Gris.jpg", "File:Color.jpg"])
        guardado = json.loads((cache / "commons.json").read_text())
        self.assertEqual(guardado['commons-v2:es:buscar:["Abu Dhabi skyline"]']["archivo_commons"], "File:Color.jpg")

    def test_portada_de_marca_sin_fondo_vacio(self):
        from types import SimpleNamespace
        art = SimpleNamespace(titulo="Titular de prueba", fecha_iso="x", lugar="Madrid", edicion="es",
                              seccion={"slug": "economia", "nombre": "Economía", "color": "#7A5A12"})
        f = build.generar_imagen_articulo(art, Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()))
        self.assertIn("Titular de prueba", f["alt"])
        self.assertEqual((f["ancho"], f["alto"]), (1200, 800))

    def test_vineta_de_newtimes_cuando_no_hay_foto(self):
        from types import SimpleNamespace
        import vinetas
        art = SimpleNamespace(titulo="Titular de prueba", fecha_iso="x", lugar="Madrid", edicion="es",
                              ruta_fuente="content/es/prueba.md", entradilla="e",
                              seccion={"slug": "economia", "nombre": "Economía", "color": "#7A5A12"})
        with mock.patch.object(vinetas, "VINETAS_DIR", Path(tempfile.mkdtemp())):
            f = vinetas.generar(art, Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()))
            pend = json.loads((vinetas.VINETAS_DIR / "pendientes.json").read_text())
        self.assertTrue(f["ilustracion"])
        self.assertEqual(f["autor"], "Viñeta de NewTimes.news")
        self.assertEqual((f["ancho"], f["alto"]), (1200, 800))
        self.assertEqual(list(pend.values())[0]["titulo"], "Titular de prueba")

    def test_dibujo_ia_valido_y_no_valido(self):
        import vinetas
        bien = [{"t": "rect", "p": [0, 0, 10, 10], "c": "#ffffff"}, {"t": "elipse", "p": [1, 1, 5, 5], "c": "#000000"},
                {"t": "linea", "p": [[0, 0], [5, 5]], "g": 4}]
        self.assertTrue(vinetas.validar(bien))
        self.assertFalse(vinetas.validar(bien + [{"t": "texto", "p": [1, 1], "texto": "Pedro Sánchez"}]))
        self.assertFalse(vinetas.validar(bien + [{"t": "imagen", "p": [1, 1]}]))


class LicenciasTests(unittest.TestCase):
    """Auditoría de licencias (16/12/2026): solo se publican imágenes con autor y licencia acreditados."""

    def test_url_sin_licencia_no_se_publica(self):
        from types import SimpleNamespace
        art = SimpleNamespace(ruta_fuente="x", edicion="es", titulo="t")
        avisos = []
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("no debe descargar")):
            foto = build._descargar_y_optimizar(art, {"url": "https://www.europapress.es/foto.jpg", "autor": "Europa Press",
                                                      "licencia": "imagen de la fuente"}, Path(tempfile.mkdtemp()),
                                                Path(tempfile.mkdtemp()), avisos)
        self.assertIsNone(foto)
        self.assertIn("licencia acreditada", avisos[0])

    def test_licencias_acreditadas(self):
        self.assertFalse(build.imagen_acreditada({"autor": "Autor / Wikimedia Commons", "licencia": "cc-by-sa"}))
        self.assertFalse(build.imagen_acreditada({"autor": "", "licencia": "cc0"}))
        self.assertFalse(build.imagen_acreditada({"url": "https://ejemplo/x.jpg"}))

    def test_no_usa_las_fotos_de_las_fuentes(self):
        from types import SimpleNamespace
        a = SimpleNamespace(foto=None, fotos_extra=[], fuentes=[{"url": "https://elpais.com/x.html", "medio": "El País"}],
                            ruta_fuente="content/es/x.md")
        with mock.patch.object(build, "og_de", side_effect=AssertionError("no debe pedir og:image")):
            build.completar_imagenes(a, Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()), [], set())
        self.assertIsNone(a.foto)


if __name__ == "__main__":
    unittest.main()

