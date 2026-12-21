import sys
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"redaccion"/"servidor"))
import redactor as r
import actualidad as a
import autonomia as au
import control_editorial as c

class Reparacion(unittest.TestCase):
    def test_url_no_es_cifra(self):
        fuentes=[{"titulo":"El museo abre","texto":"La sala tiene 25 obras"}]
        ahora=datetime.now(r.TZ)
        self.assertEqual(r.cifras_sin_fuente("Tiene 25 obras. [Informe](https://www.abc.es/20261219/493551)",fuentes,ahora),[])
        self.assertEqual(r.cifras_sin_fuente("[Tiene 87 obras](https://www.abc.es/20261219/493551)",fuentes,ahora),["87"])
    def test_agencia_en_metadata(self):
        fuente='<script type="application/ld+json">{"@type":"NewsArticle","author":{"@type":"Organization","name":"Europa Press"}}</script>'
        self.assertEqual(a.agencia_autor(fuente),"europapress.es")
        self.assertEqual(a.agencia_autor('<meta name="author" content="María Pérez">'),"")
        self.assertEqual(a.agencia_autor('<meta name="author" content="EFE"><meta name="author" content="Reuters">'),"")
        fs=[{"url":"https://abc.es/a","texto":"Información nueva del museo","agencia_metadata":"europapress.es"},
            {"url":"https://elpais.com/b","texto":"Más detalles sobre la noticia","agencia_metadata":"europapress.es"}]
        g=lambda u:u.split("/")[2]
        self.assertEqual(c.corroboracion(fs,g,permite_agencia=True,cuerpo="Según Europa Press.")[0],"agencia_atribuida")
        self.assertEqual(c.corroboracion(fs,g,permite_agencia=False,cuerpo="Según Europa Press.")[0],"")
    def test_autonomia_autorizada_sin_fingir_pausa(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"config").mkdir()
            (root/au.CONFIG).write_text("fase: servidor\nvps_autonomo_autorizado: true\nclaude_pausado_confirmado: false\n")
            self.assertEqual(au.fase(root),"servidor")
            self.assertFalse(au.autorizado(root/"externo.yaml",{"tema":"x"},"servidor"))

    def test_reserva_solo_pareja_reciente_de_seccion_dos_medios(self):
        ahora=datetime.now(r.TZ).isoformat()
        items=[{"url":"https://abc.es/deportes/a","titulo":"Museo inaugura exposición permanente de pintura flamenca","publicada":ahora,"seccion":"cultura"},
               {"url":"https://elpais.com/cultura/b","titulo":"Museo inaugura exposición permanente de pintura flamenca","publicada":ahora,"seccion":"cultura"},
               {"url":"https://abc.es/otra","titulo":"Museo inaugura exposición permanente de pintura flamenca","publicada":ahora,"seccion":"cultura"},
               {"url":"https://rtve.es/otra","titulo":"Equipo gana partido internacional","publicada":ahora,"seccion":"deportes"}]
        with patch.object(r,"cobertura_hoy",return_value=0):
            res=r.parejas_reserva(items,["cultura","deportes"],set(),2)
        self.assertEqual(len(res),1)
        self.assertEqual(len({r.dominio(i["url"]) for i in res[0]["items"]}),2)
        self.assertEqual(res[0]["seccion"],"cultura")

    def test_fecha_novedad_independiente_del_rss(self):
        from datetime import timedelta
        ahora=datetime(2026,12,19,18,0,tzinfo=a.TZ)
        f={"url":"https://abc.es/a","texto":"El museo ha abierto este sábado sus nuevas salas.","publicada":"2026-12-19T17:00:00+01:00","publicada_verificada":True}
        usadas=[{**f,"rol_editorial":"hecho"}]
        prueba={"id":1,"fecha":"2026-12-19","evidencia":"ha abierto este sábado sus nuevas salas"}
        self.assertTrue(r.validar_novedad(prueba,[f],usadas,ahora))
        for fecha in ("2026-12-17","2026-12-18","2026-12-18T17:59:59+01:00","2026-12-19T18:01:00+01:00","2026-12-19T17:30:00+01:00"):
            self.assertIsNone(r.validar_novedad({**prueba,"fecha":fecha},[f],usadas,ahora),fecha)
        self.assertIsNone(r.validar_novedad({**prueba,"evidencia":"una frase inventada por el verificador"},[f],usadas,ahora))
        self.assertIsNone(r.validar_novedad(prueba,[f],[{**f,"rol_editorial":"contexto"}],ahora))
        self.assertIsNone(r.validar_novedad(prueba, [{**f,"publicada_verificada":False}],usadas,ahora))

    def test_portada_ventana_y_fuentes_sin_contador(self):
        from datetime import timedelta
        from types import SimpleNamespace
        import build
        ahora=datetime(2026,12,19,18,0,tzinfo=a.TZ)
        arts=[SimpleNamespace(fecha=ahora-timedelta(hours=h), actualizado=ahora) for h in (1,24,24.01,48,-1)]
        self.assertEqual(build.actualidad_portada(arts,ahora),arts[:2])
        root=Path(__file__).resolve().parents[1]
        for codigo in ("es","en"):
            self.assertNotIn("meta__fuentes",(root/f"templates/{codigo}/_macros.html").read_text())
            self.assertIn("for f in a.fuentes",(root/f"templates/{codigo}/articulo.html").read_text())

    def test_fecha_original_sin_hora_no_se_rejuvenece_con_rss(self):
        rss="2026-12-19T17:00:00+01:00"
        html='<meta property="article:published_time" content="2026-12-16">'
        self.assertEqual(a.fecha_comprobada(rss,html),"2026-12-16T00:00:00+01:00")
        self.assertEqual(a.fecha_comprobada(None,html),"")
        self.assertEqual(a.fecha_comprobada(rss,'<meta property="article:published_time" content="2026-12-19">'),rss)
