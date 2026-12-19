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

    def test_sin_foto_no_genera_vineta_ni_cola(self):
        import vinetas
        art = articulo_vineta()
        avisos = []
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(vinetas, "VINETAS_DIR", Path(tmp)), \
             mock.patch.object(vinetas, "dibujar") as dibujar, mock.patch.object(vinetas, "pendiente") as pendiente:
            build.asegurar_foto(art, None, Path(tmp)/"public", Path(tmp)/"cache", avisos)
            self.assertIsNone(vinetas.generar(art, Path(tmp)/"public", Path(tmp)/"cache"))
            self.assertFalse((Path(tmp) / "pendientes.json").exists())
            dibujar.assert_not_called()
            pendiente.assert_not_called()
        self.assertIsNone(art.foto)
        self.assertTrue(avisos)

    def test_dibujo_ia_valido_y_no_valido(self):
        import vinetas
        bien = [{"t": "rect", "p": [0, 0, 10, 10], "c": "#ffffff"}, {"t": "elipse", "p": [1, 1, 5, 5], "c": "#000000"},
                {"t": "linea", "p": [[0, 0], [5, 5]], "g": 4}]
        self.assertTrue(vinetas.validar(bien))
        self.assertFalse(vinetas.validar(bien + [{"t": "texto", "p": [1, 1], "texto": "Pedro Sánchez"}]))
        self.assertFalse(vinetas.validar(bien + [{"t": "imagen", "p": [1, 1]}]))


def articulo_vineta(edicion="es"):
    from types import SimpleNamespace
    return SimpleNamespace(ruta_fuente=f"content/{edicion}/prueba.md", titulo="Titular de prueba",
                           foto=None, edicion=edicion, lugar="",
                           seccion={"slug": "espana" if edicion == "es" else "spain",
                                    "nombre": "España" if edicion == "es" else "Spain", "color": "#123456"})


class RestauracionVinetasTests(unittest.TestCase):
    def setUp(self):
        import vinetas
        self.v = vinetas
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.root = Path(self.temporal.name)
        self.cache, self.salida, self.dibujos = (self.root/x for x in ("cache","public","dibujos"))
        self.cache.mkdir()
        self.dibujos.mkdir()
        p = mock.patch.object(vinetas, "VINETAS_DIR", self.dibujos)
        p.start()
        self.addCleanup(p.stop)

    def clave(self, art, formas=None):
        import hashlib
        huella = json.dumps(formas, sort_keys=True) if formas is not None else "pictograma"
        return hashlib.sha1(f"vineta|{self.v.VERSION}|{art.ruta_fuente}|{art.titulo}|{art.seccion['slug']}|{huella}".encode()).hexdigest()[:16]

    def guardar(self, ruta, tam):
        from PIL import Image
        Image.new("RGB", tam, (17,30,110)).save(ruta, "JPEG")
        return ruta.read_bytes()

    def test_recupera_pictograma_preexistente_en_ambos_idiomas(self):
        for edicion in ("es","en"):
            with self.subTest(edicion=edicion):
                art = articulo_vineta(edicion)
                clave = self.clave(art)
                grande = self.guardar(self.cache/f"{clave}-1200.jpg",(1200,800))
                pequena = self.guardar(self.cache/f"{clave}-640.jpg",(640,427))
                with mock.patch.object(self.v,"dibujar") as dibujar, mock.patch.object(self.v,"pendiente") as pendiente:
                    build.asegurar_foto(art,None,self.salida,self.cache,[])
                self.assertIsNotNone(art.foto)
                self.assertTrue(art.foto["ilustracion"])
                self.assertEqual(art.foto["archivo"],f"vineta:{clave}")
                self.assertEqual((self.salida/art.foto["src"].lstrip("/")).read_bytes(),grande)
                self.assertEqual((self.salida/art.foto["src_peq"].lstrip("/")).read_bytes(),pequena)
                self.assertIn("no es una fotografía" if edicion=="es" else "not a photograph",art.foto["pie"])
                dibujar.assert_not_called()
                pendiente.assert_not_called()
        self.assertFalse((self.dibujos/"pendientes.json").exists())

    def test_recupera_dibujo_ia_guardado_sin_llamadas_externas(self):
        from PIL import Image
        art = articulo_vineta()
        formas = [{"t":"rect","p":[0,0,10,10],"c":"#ffffff"},
                  {"t":"elipse","p":[1,1,5,5],"c":"#000000"},
                  {"t":"linea","p":[[0,0],[5,5]],"g":4}]
        (self.dibujos/f"{self.v.clave_de(art.ruta_fuente)}.json").write_text(json.dumps({"formas":formas,"descripcion":"Dibujo previo"}),encoding="utf-8")
        with mock.patch.object(self.v,"dibujar",return_value=Image.new("RGB",(1200,800))) as dibujar, \
             mock.patch.object(self.v,"pendiente") as pendiente:
            build.asegurar_foto(art,None,self.salida,self.cache,[])
        dibujar.assert_called_once()
        self.assertEqual(dibujar.call_args.args[-1],formas)
        pendiente.assert_not_called()
        self.assertIsNotNone(art.foto)
        self.assertEqual(art.foto["archivo"],f"vineta:{self.clave(art,formas)}")
        self.assertIn("Dibujo previo",art.foto["alt"])
        self.assertIn("IA",art.foto["licencia"])
        for src in ("src","src_peq"):
            self.assertTrue((self.salida/art.foto[src].lstrip("/")).is_file())

    def test_recupera_tamanos_desde_jpeg_original_sin_dibujar(self):
        art = articulo_vineta()
        clave = self.clave(art)
        self.guardar(self.cache/f"{clave}.orig",(1200,800))
        with mock.patch.object(self.v,"dibujar") as dibujar, mock.patch.object(self.v,"pendiente") as pendiente:
            build.asegurar_foto(art,None,self.salida,self.cache,[])
        self.assertIsNotNone(art.foto)
        self.assertEqual((art.foto["ancho"],art.foto["alto"]),(1200,800))
        self.assertTrue((self.salida/art.foto["src_peq"].lstrip("/")).is_file())
        dibujar.assert_not_called()
        pendiente.assert_not_called()

    def test_solo_miniatura_valida_no_se_inventa_una_grande(self):
        art = articulo_vineta()
        clave = self.clave(art)
        pequena = self.guardar(self.cache/f"{clave}-640.jpg",(640,427))
        (self.cache/f"{clave}-1200.jpg").write_bytes(b"corrupto")
        with mock.patch.object(self.v,"dibujar") as dibujar:
            build.asegurar_foto(art,None,self.salida,self.cache,[])
        self.assertIsNotNone(art.foto)
        self.assertEqual((art.foto["ancho"],art.foto["alto"]),(640,427))
        self.assertEqual(art.foto["src"],art.foto["src_peq"])
        self.assertEqual((self.salida/art.foto["src"].lstrip("/")).read_bytes(),pequena)
        dibujar.assert_not_called()

    def test_cache_corrupta_o_de_otra_noticia_no_se_publica(self):
        art = articulo_vineta()
        clave = self.clave(art)
        (self.cache/f"{clave}.orig").write_bytes(b"no es jpeg")
        self.guardar(self.cache/f"{clave}-1200.jpg",(10,10))
        otro = articulo_vineta("en")
        self.guardar(self.cache/f"{self.clave(otro)}-1200.jpg",(1200,800))
        with mock.patch.object(self.v,"dibujar") as dibujar, mock.patch.object(self.v,"pendiente") as pendiente:
            build.asegurar_foto(art,None,self.salida,self.cache,[])
        self.assertIsNone(art.foto)
        dibujar.assert_not_called()
        pendiente.assert_not_called()

    def test_foto_acreditada_tiene_prioridad(self):
        art = articulo_vineta()
        art.foto = {"archivo":"foto-acreditada"}
        with mock.patch.object(self.v,"generar") as recuperar:
            build.asegurar_foto(art,None,self.salida,self.cache,[])
        self.assertEqual(art.foto,{"archivo":"foto-acreditada"})
        recuperar.assert_not_called()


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

