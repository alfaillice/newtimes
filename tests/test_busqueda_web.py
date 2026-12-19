import json
import sys
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta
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
        self.assertIn("menos de dos orígenes recientes", desc.call_args[0][0])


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
             mock.patch.object(redactor, "_escribir") as escribir, \
             mock.patch.object(redactor, "grupos_actuales", return_value=1):
            self.assertIsNone(redactor.redactar(tema, {}, ""))
        buscar.assert_called_once()
        escribir.assert_not_called()

    def test_seleccion_admite_varios_avances_y_no_reutiliza_ids(self):
        items = [{**f, "id": i} for i, f in enumerate((self.a, self.b, self.c))]
        datos = {"temas": [
            {"seccion":"espana","ids":[0],"tema":"a"},
            {"seccion":"espana","ids":[1],"tema":"b"},
            {"seccion":"cultura","ids":[1,2],"tema":"c"}]}
        with mock.patch.object(redactor, "claude", return_value=json.dumps(datos)), \
             mock.patch.object(redactor.AC, "reciente", return_value=True):
            temas = redactor._elegir(items, "", "", {}, ["espana","cultura"], 3, "", "")
        self.assertEqual([t["tema"] for t in temas], ["a", "b"])
        self.assertTrue(all(t["fuente_unica_autorizada"] for t in temas))

    def test_fuente_caducada_no_cuenta_en_busqueda(self):
        vieja = {**self.b, "publicada": (self.ahora - timedelta(hours=3)).isoformat()}
        with mock.patch.object(redactor, "_fuente", return_value=vieja), \
             mock.patch.object(redactor, "html_pagina", return_value=""), \
             mock.patch.object(redactor.AC, "datetime", wraps=datetime) as reloj:
            reloj.now.return_value = self.ahora
            self.assertIsNone(redactor._fuente_actual(vieja))

    def test_revision_correctiva_vuelve_a_verificar_y_solo_publica_si_supera(self):
        d = {"titulo": "Informe reciente", "entradilla": "Resumen", "cuerpo": "Desarrollo contrastado con hechos sustentados. " * 40}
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
        d = {"titulo": "Informe reciente", "cuerpo": "Desarrollo contrastado con hechos sustentados. " * 40}
        tema = {"tema":"Informe","seccion":"espana","destacado":False,"actualidad_estricta":True}
        fallo = {"problemas":["sin sustento"],"usadas":[self.a,self.b],"grupos":2,
                 "primarias":[],"revision_humana":False,"aporte":{}}
        with mock.patch.object(redactor, "claude", return_value=json.dumps(d)) as redactar, \
             mock.patch.object(redactor, "verificar_editorial", return_value=fallo) as verificar, \
             mock.patch.object(redactor, "_registrar_calidad"), \
             mock.patch.object(redactor, "cifras_sin_fuente", return_value=[]), \
             mock.patch.object(redactor, "grupos_actuales", return_value=2), \
             mock.patch.object(redactor, "check") as check:
            self.assertIsNone(redactor._escribir(tema, {}, [self.a,self.b], "s","u", self.ahora))
        self.assertEqual(redactar.call_count, 2)
        self.assertEqual(verificar.call_count, 2)
        check.assert_not_called()

    def test_revision_humana_no_se_sortea(self):
        d = {"titulo": "Alerta alimentaria", "cuerpo": "Desarrollo contrastado con hechos sustentados. " * 40}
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

    def test_dos_dominios_aparentes_intentan_tercera_fuente_sin_subir_minimo(self):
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
        buscar.assert_called_once()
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

    def test_fuente_unica_fiable_y_fecha(self):
        self.assertTrue(redactor.autorizado_actualidad([self.a], self.ahora, permite_unica=True))
        self.assertFalse(redactor.autorizado_actualidad([self.a], self.ahora, permite_unica=False))
        no_fiable = dict(self.a, url="https://supercurioso.com/a")
        self.assertFalse(redactor.autorizado_actualidad([no_fiable], self.ahora, permite_unica=True))
        vieja = dict(self.a, publicada=(self.ahora - timedelta(hours=3)).isoformat())
        self.assertFalse(redactor.autorizado_actualidad([vieja], self.ahora, permite_unica=True))

    def test_local_requiere_dos_portadas_originales(self):
        a = dict(self.a, portada=True, origen_agencia="efe")
        b = dict(self.b, portada=True, origen_agencia="efe")
        self.assertFalse(redactor.autorizado_actualidad([a], self.ahora, permite_unica=True, local=True))
        self.assertFalse(redactor.autorizado_actualidad([a, dict(b, portada=False)], self.ahora, permite_unica=True, local=True))
        self.assertTrue(redactor.autorizado_actualidad([a,b], self.ahora, permite_unica=True, local=True))

    def test_portada_solo_enlaces_directos_y_no_kiosko_como_evidencia(self):
        pagina = '<a href="/espana/noticia-real-de-actualidad.html">Noticia nueva concreta de importancia para los lectores</a>' \
                 '<a href="https://bad.example/noticia-no-admitida.html">Titular de sitio no admitido suficientemente largo</a>'
        p = redactor.candidatos_portada(pagina, "https://elpais.com/", "El País")
        self.assertEqual(len(p), 1)
        self.assertTrue(p[0]["portada"])
        self.assertIsNone(p[0]["publicada"])
        q = redactor.candidatos_portada('<a href="https://elpais.com/espana/noticia-real-de-actualidad.html">Noticia nueva concreta de gran importancia</a>',
                                       "https://es.kiosko.net/es/", "Kiosko", kiosko=True)
        self.assertEqual(len(q), 1)
        self.assertFalse(q[0]["portada"])
        f = redactor.fusionar_candidatas([dict(self.a, url=p[0]["url"])], p)
        self.assertEqual(len(f), 1)
        self.assertTrue(f[0]["portada"])
        self.assertEqual(f[0]["publicada"], self.a["publicada"])

    def test_avance_no_espera_a_corrobora_si_fuente_legible_fiable(self):
        tema = {"tema":"Informe nuevo", "seccion":"espana", "items":[self.a], "destacado":False,
                "fuente_unica_autorizada":True}
        with mock.patch.object(redactor, "fuentes_ya_publicadas", return_value=set()), \
             mock.patch.object(redactor, "cobertura_hoy", return_value=0), \
             mock.patch.object(redactor, "_fuente_actual", return_value=self.a), \
             mock.patch.object(redactor, "fuente_original", return_value=None), \
             mock.patch.object(redactor, "videos_fuentes", return_value=[]), \
             mock.patch.object(redactor, "_prompts", return_value=("s","u")), \
             mock.patch.object(redactor.CE, "necesita_primaria", return_value=False), \
             mock.patch.object(redactor, "buscar_en_web") as buscar, \
             mock.patch.object(redactor, "_escribir", return_value="borrador.md") as escribir:
            self.assertEqual(redactor.redactar(tema, {}, ""), "borrador.md")
        buscar.assert_not_called()
        escribir.assert_called_once()

    def test_avance_lleva_marca_y_siguen_los_controles(self):
        import yaml
        from types import SimpleNamespace
        import build
        d = {"titulo":"Informe reciente", "entradilla":"Resumen", "cuerpo":"Explicación contrastada con datos sustentados. " * 40}
        tema = {"tema":"Informe","seccion":"espana","destacado":False,"actualidad_estricta":True,
                "fuente_unica_autorizada":True}
        f = dict(self.a, rol_editorial="hecho")
        control = {"problemas":[],"usadas":[f],"grupos":1,"primarias":[],"revision_humana":False,"aporte":{"tipo":"contexto"}}
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(redactor, "RAIZ", Path(tmp)), \
             mock.patch.object(redactor, "fuente_unica_fiable", return_value=True), \
             mock.patch.object(redactor, "grupos_actuales", return_value=1), \
             mock.patch.object(redactor, "claude", return_value=json.dumps(d)), \
             mock.patch.object(redactor, "verificar_editorial", return_value=control) as ver, \
             mock.patch.object(redactor, "_registrar_calidad"), \
             mock.patch.object(redactor, "cifras_sin_fuente", return_value=[]), \
             mock.patch.object(redactor, "html_pagina", return_value=""), \
             mock.patch.object(redactor, "check", return_value=(True,"")):
            ruta = redactor._escribir(tema, {"slug":"test"}, [f], "s","u", self.ahora)
            self.assertTrue(ruta)
            texto = (Path(tmp)/ruta).read_text()
            meta = yaml.safe_load(texto.split("---",2)[1])
            self.assertEqual(meta["control_editorial"]["tipo"], "avance")
            self.assertIn("único origen informativo", texto)
            self.assertEqual(ver.call_args.args[2], 1)
            art = SimpleNamespace(edicion="es", slug="x", control_editorial=meta["control_editorial"], propio=False, palabras=480, fuentes=[f])
            self.assertFalse(build.es_indexable(art))
        self.assertTrue(redactor.titulo_repetido("Informe reciente", [(self.ahora,"espana","Informe reciente")]))
    
    def test_publicacion_no_incluye_archivos_ajenos(self):
        ruta = "content/es/2026/12/19/informe.md"
        with mock.patch.object(redactor, "git", return_value=mock.Mock(returncode=0)) as git:
            redactor._publicar([("agente",ruta)], [], "")
        self.assertEqual(git.call_args_list[0].args, ("add","-A","--",ruta))
        self.assertEqual(git.call_args_list[1].args[-2:], ("--",ruta))
    
    def test_descubrimiento_web_respeta_urls_reales_y_presupuesto(self):
        url = "https://elpais.com/espana/noticia.html"
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(redactor, "ESTADO", Path(tmp)), \
             mock.patch.object(redactor, "_llamar_con_busqueda", return_value=respuesta([url],[url,"https://abc.es/falsa.html"])) as m:
            r = redactor.buscar_en_web("actualidad","","2026-12-19",set(),descubrimiento=True)
        self.assertEqual([i["url"] for i in r],[url])
        self.assertIn("hechos NUEVOS",m.call_args.args[0])

    def test_avance_de_agencia_replicada_sigue_pendiente_de_ampliacion(self):
        import yaml
        from datetime import date
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ruta = root / "content/es/2026/12/19/informe.md"
            ruta.parent.mkdir(parents=True)
            meta = {"fuentes":[{"url":self.a["url"]},{"url":self.b["url"]}],
                    "control_editorial":{"tipo":"avance","grupos_evidencia":1}}
            ruta.write_text("---\n" + yaml.safe_dump(meta) + "---\n\n" + "palabra " * 400)
            with mock.patch.object(redactor, "RAIZ", root), mock.patch.object(redactor, "_noindex_lista", return_value=set()), \
                 mock.patch.object(redactor, "medios", return_value={"a","b"}):
                self.assertEqual(len(redactor.no_indexables("es")),1)


if __name__ == "__main__":
    unittest.main()
