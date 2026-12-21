import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"redaccion"/"servidor"))
import redactor as r
import control_editorial as c


class PoliticaEditorial(unittest.TestCase):
    def test_cinco_por_medio_y_seccion(self):
        ahora = datetime.now(r.TZ)
        items = [{"url":f"https://abc.es/{sec}/{i}", "seccion":sec, "medio":"ABC", "publicada":(ahora-timedelta(minutes=i)).isoformat()} for sec in ("deportes","cultura") for i in range(9)]
        res = r.limitar_seleccion(items)
        self.assertEqual(len(res),10)
        self.assertTrue(all(int(x["url"].split("/")[-1])<5 for x in res))
        self.assertEqual(len(items),18)

    def test_portada_reparte_temas(self):
        ahora=datetime.now(r.TZ).isoformat()
        items=[{"url":f"https://abc.es/{sec}/{i}", "seccion":"general","medio":"ABC","publicada":ahora} for sec in ("deportes","cultura") for i in range(7)]
        with mock.patch.object(r,"EDICION","es"):
            self.assertEqual(len(r.limitar_seleccion(items)),10)

    def test_agencia_no_es_independencia_pero_permite_atribucion(self):
        texto="Reuters: El museo abre una sala nueva para conservar sus colecciones y presenta visitas."
        fuentes=[{"url":f"https://{dom}/nota", "texto":texto, "origen_agencia":"reuters"} for dom in ("abc.es","elmundo.es")]
        grupo=lambda u:u.split("/")[2]
        self.assertEqual(len(c.clusters(fuentes,grupo)),1)
        self.assertEqual(c.corroboracion(fuentes,grupo,permite_agencia=True,cuerpo="Según Reuters, el museo abre una sala.")[0],"agencia_atribuida")
        # Prensa confidencial (16/12): la agencia verificada vale sin nombrarla en el cuerpo.
        self.assertEqual(c.corroboracion(fuentes,grupo,permite_agencia=True,cuerpo="El museo abre una sala.")[0],"agencia_atribuida")
        with mock.patch.object(c,"PRENSA_CONFIDENCIAL",False):
            self.assertEqual(c.corroboracion(fuentes,grupo,permite_agencia=True,cuerpo="El museo abre una sala.")[0],"")
        self.assertEqual(c.corroboracion(fuentes,grupo,permite_agencia=False,cuerpo="Según Reuters.")[0],"")

    def test_agencia_inventada_no_basta(self):
        fuentes=[{"url":f"https://{dom}/nota","texto":"El museo abre una sala nueva","origen_agencia":"reuters"} for dom in ("abc.es","elmundo.es")]
        self.assertEqual(c.corroboracion(fuentes,lambda u:u.split("/")[2],permite_agencia=True,cuerpo="Según Reuters.")[0],"")

    def test_vigencia_agencia(self):
        ahora=datetime.now(r.TZ)
        fs=[{"url":f"https://{dom}/nota","publicada":ahora.isoformat()} for dom in ("abc.es","elmundo.es")]
        control={"modo_corroboracion":"agencia_atribuida","agencia":"reuters.com","agencia_urls":[f["url"] for f in fs]}
        self.assertTrue(r.evidencia_vigente(fs,control,ahora))
        fs[1]["publicada"]=(ahora-timedelta(hours=25)).isoformat()
        self.assertFalse(r.evidencia_vigente(fs,control,ahora))
