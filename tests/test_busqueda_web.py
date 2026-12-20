import json
import sys
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion" / "servidor"))
import redactor  # noqa: E402


class BusquedaWebTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.p = mock.patch.object(redactor, "ESTADO", self.tmp)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_catalogo_compartido_solo_urls_observadas_y_medios_distintos(self):
        ahora = datetime.now(redactor.TZ).isoformat()
        titulo = "Museo inaugura exposición permanente de pintura flamenca"
        filas = {
            "https://www.elmundo.es/a.html": {"titulo": titulo, "publicada": ahora},
            "https://www.europapress.es/b.html": {"titulo": titulo, "publicada": ahora},
            "https://www.youtube.com/watch?v=x": {"titulo": titulo, "publicada": ahora},
            "https://www.abc.es/c.html": {"titulo": titulo, "publicada": ahora},
        }
        (self.tmp / "titulares-es.json").write_text(json.dumps(filas))
        (self.tmp / "titulares-en.json").write_text(json.dumps({
            "https://www.rtve.es/d.html": {"titulo": titulo, "publicada": ahora}}))
        with mock.patch.object(redactor.IA, "generar", side_effect=AssertionError("no llamar a IA")):
            r = redactor.buscar_en_web(titulo, "", ahora, {"europapress.es"}, maximo=5)
        self.assertEqual({x["url"] for x in r},
                         {"https://www.elmundo.es/a.html", "https://www.abc.es/c.html", "https://www.rtve.es/d.html"})
        self.assertEqual(redactor._contar_busquedas("nuevas"), 0)

    def test_archivo_antiguo_no_es_actualidad(self):
        antigua = (datetime.now(redactor.TZ) - timedelta(days=2)).isoformat()
        titulo = "Museo inaugura exposición permanente de pintura flamenca"
        (self.tmp / "titulares-es.json").write_text(json.dumps({
            "https://www.abc.es/c.html": {"titulo": titulo, "publicada": antigua}}))
        self.assertEqual(redactor.buscar_en_web(titulo, "", antigua, set()), [])
        self.assertEqual(len(redactor.buscar_en_web(titulo, "", antigua, set(), uso="ampliar")), 1)

    def test_redactar_no_completa_un_solo_medio_reciente(self):
        tema = {"tema": "x", "seccion": "espana", "items": [
            {"url": "https://www.elmundo.es/a", "titulo": "a", "resumen": "", "medio": "El Mundo"},
            {"url": "https://www.abc.es/b", "titulo": "b", "resumen": "", "medio": "ABC"}]}
        with mock.patch.object(redactor, "_fuente_actual", side_effect=[None, None]), \
             mock.patch.object(redactor, "fuentes_ya_publicadas", return_value=set()), \
             mock.patch.object(redactor, "cobertura_hoy", return_value=0), \
             mock.patch.object(redactor, "buscar_en_web") as buscar, \
             mock.patch.object(redactor, "descartar") as desc, \
             mock.patch.object(redactor, "_escribir") as esc:
            self.assertIsNone(redactor.redactar(tema, {"nombre": "A", "estilo": "x"}, ""))
        esc.assert_not_called()
        buscar.assert_not_called()
        self.assertIn("menos de dos medios recientes", desc.call_args[0][0])


class RecuperacionEditorialTests(unittest.TestCase):
    def setUp(self):
        self.ahora = datetime.now(redactor.TZ)
        self.a = self.pieza("https://elpais.com/a", "Un informe nuevo", "Información independiente sobre la noticia. " * 85)
        self.b = self.pieza("https://rtve.es/b", "Un informe nuevo", "Otro documento recoge resultados contrastados y detalles relevantes. " * 85)
        self.c = self.pieza("https://abc.es/c", "Un informe nuevo", "Testimonio distinto con información complementaria. " * 85)

    def pieza(self, url, titulo, texto, publicada=None):
        return {"url": url, "medio": url.split("/")[2], "titulo": titulo,
                "resumen": "", "texto": texto, "publicada": publicada or self.ahora.isoformat()}

    def test_completar_no_aborta_y_excluye_lo_ya_publicado(self):
        fuentes = [self.a]
        excluida = {redactor.CE.canonica(self.c["url"])}
        with mock.patch.object(redactor, "buscar_en_web", return_value=[self.c, self.b]), \
             mock.patch.object(redactor, "_fuente_actual", side_effect=lambda it: it) as leer, \
             mock.patch.object(redactor.AC, "datetime", wraps=datetime) as reloj:
            reloj.now.return_value = self.ahora
            redactor.completar_con_web(fuentes, "hecho", "", "", 2, actualidad=True, excluidas=excluida)
        self.assertEqual([f["url"] for f in fuentes], [self.a["url"], self.b["url"]])
        leer.assert_called_once_with(self.b)

    def test_dos_medios_de_la_misma_agencia_necesitan_otro_origen(self):
        a = {**self.a, "origen_agencia": "reuters"}
        b = {**self.b, "origen_agencia": "reuters"}
        fuentes = [a, b]
        with mock.patch.object(redactor, "buscar_en_web", return_value=[self.c]) as buscar, \
             mock.patch.object(redactor, "_fuente_actual", return_value=self.c), \
             mock.patch.object(redactor, "grupos_actuales", side_effect=lambda fs: len(redactor.CE.clusters(fs, redactor.dominio))):
            redactor.completar_con_web(fuentes, "hecho", "", "", 2, actualidad=True)
        buscar.assert_called_once()
        self.assertEqual(len(fuentes), 3)
        self.assertEqual(len(redactor.CE.clusters(fuentes, redactor.dominio)), 2)

    def test_candidato_provisional_busca_corroboracion_antes_del_descarte(self):
        tema = {"tema": "Informe", "seccion": "espana", "items": [self.a],
                "destacado": False}
        with mock.patch.object(redactor, "fuentes_ya_publicadas", return_value=set()), \
             mock.patch.object(redactor, "cobertura_hoy", return_value=0), \
             mock.patch.object(redactor, "FUENTES_MINIMAS", 2), \
             mock.patch.object(redactor, "FUENTES_PUBLICAR", 2), \
             mock.patch.object(redactor, "_fuente_actual", side_effect=lambda it: it), \
             mock.patch.object(redactor, "buscar_en_web", return_value=[self.b]) as buscar, \
             mock.patch.object(redactor, "fuente_original", return_value=None), \
             mock.patch.object(redactor, "videos_fuentes", return_value=[]), \
             mock.patch.object(redactor, "_prompts", return_value=("s", "u")), \
             mock.patch.object(redactor, "_escribir", return_value="borrador.md") as escribir, \
             mock.patch.object(redactor, "grupos_actuales", side_effect=lambda fs: len(redactor.CE.clusters(fs, redactor.dominio))):
            self.assertEqual(redactor.redactar(tema, {}, ""), "borrador.md")
        buscar.assert_called_once()
        self.assertEqual(len(escribir.call_args.args[2]), 2)
        self.assertTrue(escribir.call_args.args[0]["actualidad_estricta"])

    def test_no_publica_un_candidato_sin_corroboracion(self):
        tema = {"tema": "Informe", "seccion": "espana", "items": [self.a],
                "destacado": False}
        with mock.patch.object(redactor, "fuentes_ya_publicadas", return_value=set()), \
             mock.patch.object(redactor, "cobertura_hoy", return_value=0), \
             mock.patch.object(redactor, "_fuente_actual", return_value=self.a), \
             mock.patch.object(redactor, "buscar_en_web", return_value=[]) as buscar, \
             mock.patch.object(redactor, "fuente_original", return_value=None), \
             mock.patch.object(redactor, "_escribir") as escribir, \
             mock.patch.object(redactor, "grupos_actuales", return_value=1):
            self.assertIsNone(redactor.redactar(tema, {}, ""))
        self.assertEqual(buscar.call_count, 2)
        self.assertTrue(buscar.call_args.kwargs["solo_primaria"])
        escribir.assert_not_called()

    def test_primaria_reciente_se_busca_antes_de_descartar(self):
        primaria = {**self.c, "url": "https://www.ine.es/noticia/ejemplo", "medio": "INE"}
        tema = {"tema": "Informe", "seccion": "espana", "items": [self.a], "destacado": False}
        with mock.patch.object(redactor, "fuentes_ya_publicadas", return_value=set()), \
             mock.patch.object(redactor, "cobertura_hoy", return_value=0), \
             mock.patch.object(redactor, "FUENTES_MINIMAS", 2), \
             mock.patch.object(redactor, "FUENTES_PUBLICAR", 2), \
             mock.patch.object(redactor, "_fuente_actual", return_value=self.a), \
             mock.patch.object(redactor, "_fuente", return_value=primaria), \
             mock.patch.object(redactor, "fuente_original", return_value=None), \
             mock.patch.object(redactor, "buscar_en_web", side_effect=[[], [primaria]]), \
             mock.patch.object(redactor, "html_pagina", return_value=f'<meta property="article:published_time" content="{self.ahora.isoformat()}">'), \
             mock.patch.object(redactor, "videos_fuentes", return_value=[]), \
             mock.patch.object(redactor, "_prompts", return_value=("s", "u")), \
             mock.patch.object(redactor, "_escribir", return_value="borrador.md") as escribir:
            self.assertEqual(redactor.redactar(tema, {}, ""), "borrador.md")
        fuentes = escribir.call_args.args[2]
        self.assertEqual(len(fuentes), 2)
        self.assertTrue(fuentes[1]["publicada_verificada"])

    def test_primaria_sin_fecha_no_cuenta_como_actual(self):
        primaria = {**self.c, "url": "https://www.ine.es/noticia/ejemplo"}
        with mock.patch.object(redactor, "html_pagina", return_value=""):
            f = redactor.fechar_primaria(primaria)
        self.assertNotIn("publicada", f)
        self.assertEqual(redactor.grupos_actuales([f]), 0)

    def test_seleccion_maximo_un_provisional(self):
        items = [{**f, "id": i} for i, f in enumerate((self.a, self.b, self.c))]
        datos = {"temas": [
            {"seccion":"espana","ids":[0],"tema":"a"},
            {"seccion":"espana","ids":[1],"tema":"b"},
            {"seccion":"cultura","ids":[1,2],"tema":"c"}]}
        with mock.patch.object(redactor, "claude", return_value=json.dumps(datos)), \
             mock.patch.object(redactor.AC, "reciente", return_value=True):
            temas = redactor._elegir(items, "", "", {}, ["espana","cultura"], 3, "", "")
        self.assertEqual([t["tema"] for t in temas], ["a", "c"])

    def test_fuente_caducada_no_cuenta_en_busqueda(self):
        vieja = {**self.b, "publicada": (self.ahora - timedelta(hours=25)).isoformat()}
        with mock.patch.object(redactor, "_fuente", return_value=vieja), \
             mock.patch.object(redactor, "html_pagina", return_value=""), \
             mock.patch.object(redactor.AC, "datetime", wraps=datetime) as reloj:
            reloj.now.return_value = self.ahora
            self.assertIsNone(redactor._fuente_actual(vieja))

    def test_revision_correctiva_vuelve_a_verificar_y_solo_publica_si_supera(self):
        d = {"titulo": "Informe reciente", "entradilla": "Resumen", "cuerpo": "Desarrollo contrastado con hechos sustentados. " * 85}
        segundo = {**d, "titulo": "Informe revisado"}
        tema = {"tema":"Informe","seccion":"espana","destacado":False,"actualidad_estricta":True}
        fuentes = [self.a, self.b]
        fallo = {"problemas":["afirmación no sustentada"],"usadas":fuentes,"grupos":2,
                 "primarias":[],"revision_humana":False,"aporte":{}}
        bien = {**fallo,"problemas":[],"usadas":[{**f,"rol_editorial":"hecho"} for f in fuentes],
                "aporte":{"tipo":"contexto"}}
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(redactor, "RAIZ", Path(tmp)), \
             mock.patch.object(redactor, "claude", side_effect=[json.dumps(d),json.dumps(segundo)]) as redactar, \
             mock.patch.object(redactor, "verificar_editorial", side_effect=[fallo,bien]) as verificar, \
             mock.patch.object(redactor, "_registrar_calidad"), \
             mock.patch.object(redactor, "cifras_sin_fuente", return_value=[]), \
             mock.patch.object(redactor, "grupos_actuales", return_value=2), \
             mock.patch.object(redactor, "medios_actuales", return_value=2), \
             mock.patch.object(redactor, "html_pagina", return_value=""), \
             mock.patch.object(redactor, "check", return_value=(True,"")) as check:
            ruta = redactor._escribir(tema, {"slug":"test"}, fuentes, "s","u", self.ahora)
            self.assertTrue((Path(tmp)/ruta).is_file())
            self.assertIn("Informe revisado", (Path(tmp)/ruta).read_text())
        self.assertEqual(redactar.call_count, 2)
        self.assertIn("afirmación no sustentada", redactar.call_args.args[1])
        self.assertEqual(verificar.call_count, 2)
        check.assert_called_once()

    def test_revision_no_publica_si_verificador_rechaza_ambas_versiones(self):
        d = {"titulo": "Informe reciente", "cuerpo": "Desarrollo contrastado con hechos sustentados. " * 85}
        tema = {"tema":"Informe","seccion":"espana","destacado":False,"actualidad_estricta":True}
        fallo = {"problemas":["sin sustento"],"usadas":[self.a,self.b],"grupos":2,
                 "primarias":[],"revision_humana":False,"aporte":{}}
        with mock.patch.object(redactor, "claude", return_value=json.dumps(d)) as redactar, \
             mock.patch.object(redactor, "verificar_editorial", return_value=fallo) as verificar, \
             mock.patch.object(redactor, "_registrar_calidad"), \
             mock.patch.object(redactor, "cifras_sin_fuente", return_value=[]), \
             mock.patch.object(redactor, "grupos_actuales", return_value=2), \
             mock.patch.object(redactor, "medios_actuales", return_value=2), \
             mock.patch.object(redactor, "check") as check:
            self.assertIsNone(redactor._escribir(tema, {}, [self.a,self.b], "s","u", self.ahora))
        self.assertEqual(redactar.call_count, 2)
        self.assertEqual(verificar.call_count, 2)
        check.assert_not_called()

    def test_revision_humana_no_se_sortea(self):
        d = {"titulo": "Alerta alimentaria", "cuerpo": "Desarrollo contrastado con hechos sustentados. " * 85}
        tema = {"tema":"Informe","seccion":"espana","destacado":False,"actualidad_estricta":True}
        fallo = {"problemas":["sin sustento"],"usadas":[self.a,self.b],"grupos":2,
                 "primarias":[],"revision_humana":True,"aporte":{}}
        with mock.patch.object(redactor,"claude",return_value=json.dumps(d)) as redactar, \
             mock.patch.object(redactor,"verificar_editorial",return_value=fallo), \
             mock.patch.object(redactor,"_registrar_calidad"), \
             mock.patch.object(redactor,"cifras_sin_fuente",return_value=[]), \
             mock.patch.object(redactor,"check") as check:
            self.assertIsNone(redactor._escribir(tema,{},[self.a,self.b],"s","u",self.ahora))
        redactar.assert_called_once()
        check.assert_not_called()

    def test_sondeo_solo_si_seleccion_vacia_y_maximo_un_candidato(self):
        items = [{**f, "id": i, "seccion": "espana"} for i, f in enumerate((self.a, self.b))]
        propuesta = {"temas":[{"seccion":"espana","ids":[0],"tema":"a"},
                             {"seccion":"espana","ids":[1],"tema":"b"}]}
        for edicion in ("es", "en"):
            with self.subTest(edicion=edicion), \
                 mock.patch.object(redactor, "EDICION", edicion), \
                 mock.patch.object(redactor.AC, "reciente", return_value=True), \
                 mock.patch.object(redactor, "claude", side_effect=[json.dumps({"temas":[]}), json.dumps(propuesta)]) as claude:
                temas = redactor.elegir_temas(items, [], ["espana"], 3)
                self.assertEqual(len(temas), 1)
                self.assertEqual(claude.call_count, 2)
                self.assertEqual(temas[0]["items"][0]["id"], 0)

    def test_sondeo_no_obliga_a_elegir_ni_se_repite(self):
        items = [{**self.a, "id":0, "seccion":"espana"}]
        with mock.patch.object(redactor.AC, "reciente", return_value=True), \
             mock.patch.object(redactor, "claude", return_value=json.dumps({"temas":[]})) as claude:
            self.assertEqual(redactor.elegir_temas(items, [], ["espana"], 3), [])
        self.assertEqual(claude.call_count, 2)

    def test_seleccion_existente_no_hace_sondeo(self):
        items = [{**self.a, "id":0, "seccion":"espana"}]
        propuesta = {"temas":[{"seccion":"espana","ids":[0],"tema":"a"}]}
        with mock.patch.object(redactor.AC, "reciente", return_value=True), \
             mock.patch.object(redactor, "claude", return_value=json.dumps(propuesta)) as claude:
            self.assertEqual(len(redactor.elegir_temas(items, [], ["espana"], 3)), 1)
        claude.assert_called_once()

    def test_dos_grupos_no_agotan_presupuesto_en_tercera_fuente(self):
        a, b = [{**f, "publicada_verificada":True} for f in (self.a,self.b)]
        tema = {"tema":"Informe","seccion":"espana","items":[a,b],"destacado":False}
        with mock.patch.object(redactor, "fuentes_ya_publicadas", return_value=set()), \
             mock.patch.object(redactor, "cobertura_hoy", return_value=0), \
             mock.patch.object(redactor, "FUENTES_MINIMAS", 2), \
             mock.patch.object(redactor, "FUENTES_PUBLICAR", 2), \
             mock.patch.object(redactor, "_fuente_actual", side_effect=lambda it: it), \
             mock.patch.object(redactor, "buscar_en_web", return_value=[]) as buscar, \
             mock.patch.object(redactor, "fuente_original", return_value=None), \
             mock.patch.object(redactor, "videos_fuentes", return_value=[]), \
             mock.patch.object(redactor, "_prompts", return_value=("s","u")) as prompts, \
             mock.patch.object(redactor, "_escribir", return_value="borrador.md") as escribir, \
             mock.patch.object(redactor, "grupos_actuales", return_value=2):
            self.assertEqual(redactor.redactar(tema, {}, ""), "borrador.md")
        buscar.assert_not_called()
        self.assertEqual(len(escribir.call_args.args[2]), 2)
        self.assertIn(a["publicada"], prompts.call_args.args[-1])
        self.assertIn("Verified original publication", prompts.call_args.args[-1])

    def test_metadato_fecha_solo_si_comprobada(self):
        self.assertEqual(redactor.fecha_evidencia(self.a), "")
        with mock.patch.object(redactor, "_fuente", return_value=dict(self.a)), \
             mock.patch.object(redactor, "html_pagina", return_value=""), \
             mock.patch.object(redactor.AC, "datetime", wraps=datetime) as reloj:
            reloj.now.return_value = self.ahora
            fuente = redactor._fuente_actual(self.a)
        self.assertTrue(fuente["publicada_verificada"])
        self.assertIn(fuente["publicada"], redactor.fecha_evidencia(fuente))


if __name__ == "__main__":
    unittest.main()
