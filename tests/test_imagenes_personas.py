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


if __name__ == "__main__":
    unittest.main()
