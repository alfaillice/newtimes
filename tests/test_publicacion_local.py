"""Regresiones del nuevo diario, licencias y confirmación de supervisión."""
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "panel"), str(ROOT / "deploy"), str(ROOT / "redaccion" / "servidor")]
import preparar_editorial_local as migracion
import noticias as N
import control_medios as CM
import build
import multimedia


class DiarioLocal(unittest.TestCase):
    def test_publicar_sin_remoto_externo(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            origen, diario, redactor, panel, marca = [base / n for n in ("origen", "local.git", "redactor", "panel", "marca")]
            subprocess.run(["git", "init", "-q", "-b", "main", str(origen)], check=True)
            for k, v in (("user.name", "Test"), ("user.email", "test@example.org")):
                migracion.git(origen, "config", k, v)
            (origen / "noticia.md").write_text("antes")
            migracion.git(origen, "add", ".")
            migracion.git(origen, "commit", "-qm", "inicial")
            sha = migracion.git(origen, "rev-parse", "HEAD")
            for c in (redactor, panel):
                migracion.run("git", "clone", "-q", str(origen), str(c))
                migracion.git(c, "config", "user.name", "Test")
                migracion.git(c, "config", "user.email", "test@example.org")
            migracion.crear_diario(origen, diario, sha)
            migracion.conectar([redactor, panel], diario, marca)
            self.assertEqual(marca.read_text().strip(), str(diario))
            (panel / "noticia.md").write_text("corrección supervisada")
            migracion.git(panel, "commit", "-qam", "editar")
            migracion.git(panel, "push", "-q", "origin", "HEAD:main")
            migracion.git(redactor, "pull", "-q", "--ff-only", "origin", "main")
            self.assertEqual((redactor / "noticia.md").read_text(), "corrección supervisada")
            self.assertEqual((origen / "noticia.md").read_text(), "antes")
            self.assertEqual(migracion.git(diario, "remote"), "")
            self.assertEqual(migracion.git(diario, "config", "receive.denyNonFastForwards"), "true")


class Supervision(unittest.TestCase):
    def formulario(self, **kw):
        return {"autor": "Fotógrafo identificado", "licencia": "propia", "derechos": "1",
                "prueba": "Autoría propia declarada por el supervisor", "alt": "Descripción",
                "url": "https://example.org/foto.jpg", **kw}

    def test_licencia_exige_prueba(self):
        with self.assertRaises(N.Error):
            N._datos_medio(self.formulario(prueba=""), "supervisor")
        with self.assertRaises(N.Error):
            N._datos_medio(self.formulario(licencia="cc-by", fuente="https://example.org/origen"), "supervisor")
        datos = N._datos_medio(self.formulario(), "supervisor")
        self.assertTrue(CM.evidencia_licencia(datos))
        self.assertEqual(datos["evidencia_licencia"]["revisado_por"], "supervisor")

    def test_cambio_elimina_origen_anterior(self):
        meta = {"imagen": {"commons_fuente": ["File:Anterior.jpg"], "buscar": ["anterior"], "autor": "otro"}}
        N.aplicar_medios(meta, self.formulario(buscar="anterior"), {}, "supervisor")
        self.assertNotIn("commons_fuente", meta["imagen"])
        self.assertNotIn("buscar", meta["imagen"])
        self.assertTrue(CM.evidencia_licencia(meta["imagen"]))

    def test_reacreditar_url_anterior(self):
        f = self.formulario()
        meta = {"imagen": {"url": f["url"]}}
        N.aplicar_medios(meta, f, {}, "supervisor")
        self.assertTrue(CM.evidencia_licencia(meta["imagen"]))

    def test_subida_biblioteca_y_render_aislado(self):
        from PIL import Image
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            datos = io.BytesIO()
            Image.new("RGB", (240, 180), (40, 100, 200)).save(datos, "PNG")
            with mock.patch.object(N, "CLON", raiz), mock.patch.object(build, "RAIZ", raiz), mock.patch.object(build, "reglas_imagenes", return_value={"claves": set()}):
                archivo, rutas = N._preparar_subida(datos.getvalue(), "foto.png", self.formulario(), "supervisor")
                im = N._desde_biblioteca(archivo)
                self.assertEqual(len(rutas), 2)
                self.assertTrue(CM.evidencia_licencia(im))
                avisos = []
                art = SimpleNamespace(ruta_fuente="content/es/noticia.md", edicion="es", titulo="Noticia")
                foto = build._preparar_imagen(art, im, raiz / "public", raiz / "cache", avisos)
                self.assertIsNotNone(foto, avisos)
                self.assertTrue((raiz / "public" / foto["src"].lstrip("/")).exists())

    def test_vega_invalida_revision_y_alterna_ediciones(self):
        from datetime import datetime, timedelta
        from types import SimpleNamespace
        ahora = datetime.now(N.TZ)
        ventana = timedelta(hours=24)
        def art(ed, nombre, img, supervisado=False):
            return SimpleNamespace(edicion=ed, ruta_fuente=nombre, fecha=ahora-timedelta(hours=48),
                                   imagen={"url": img}, imagenes=[], titulo=nombre, entradilla="", etiquetas=[],
                                   supervision={"medios": ahora.isoformat()} if supervisado else {})
        antiguo = art("es", "es/cambio", "https://example.org/antes")
        editado = art("es", "es/cambio", "https://example.org/nueva", True)
        en = art("en", "en/story", "https://example.org/ing")
        otro = art("es", "es/otro", "https://example.org/otro")
        ready = {antiguo.ruta_fuente: {"firma": multimedia.firma_medios(antiguo)}}
        self.assertNotEqual(multimedia.firma_medios(editado), multimedia.firma_medios(antiguo))
        self.assertTrue(multimedia.supervision_reciente(editado, ahora, ventana))
        orden = multimedia.ordenar_candidatos([otro, editado, en], ready, {}, ahora, ventana, 3)
        self.assertEqual([x.ruta_fuente for x in orden], ["es/cambio", "en/story", "es/otro"])

    def test_estado_no_confirma_revision_ni_imagen_equivocada(self):
        revision = "a" * 64
        meta = {"imagen": {"url": "https://example.org/foto.jpg"}}
        src = "/img/n/0123456789abcdef-1200.jpg"

        class Respuesta(io.BytesIO):
            status = 200
            headers = {"Content-Type": "image/jpeg"}
            def geturl(self):
                return "https://newtimes.news/resultado"

        def pagina(rev, origen):
            return Respuesta((f'<meta name="newtimes-revision" content="{rev}">'
                              f'<meta name="newtimes-image" content="{src}">'
                              f'<meta name="newtimes-image-origin" content="{origen}">').encode())

        ruta = "es/2026/12/19/noticia.md"
        with mock.patch("urllib.request.urlopen", return_value=pagina("otra", "")):
            self.assertIn("Pendiente", N.estado_publicacion(ruta, meta, revision))
        with mock.patch("urllib.request.urlopen", return_value=pagina(revision, "otra")):
            self.assertIn("no está visible", N.estado_publicacion(ruta, meta, revision))
        huella = hashlib.sha256(meta["imagen"]["url"].encode()).hexdigest()
        with mock.patch("urllib.request.urlopen", side_effect=[pagina(revision, huella), Respuesta(b"imagen")]):
            self.assertIn("publicada y comprobada", N.estado_publicacion(ruta, meta, revision))


if __name__ == "__main__":
    unittest.main()
