import unittest
from types import SimpleNamespace
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import control_medios as CM
import control_editorial as CE
import vinetas


class ControlMedios(unittest.TestCase):
    def test_palacio_rusia_no_es_westminster(self):
        art = SimpleNamespace(titulo="Reino Unido sufre ciberataques", entradilla="Westminster", etiquetas=[])
        sol = {"buscar": ["Palace of Westminster"], "alt": "Palacio de Westminster"}
        img = {"archivo_commons": "File:Menshikovsky Palace in Oranienbaum.jpg", "descripcion_commons": "Russian palace"}
        self.assertFalse(CM.correspondencia(art, sol, img)[0])

    def test_universidad_no_es_retrato(self):
        art = SimpleNamespace(titulo="Universidad Pablo Olavide", entradilla="", etiquetas=[])
        sol = {"buscar": ["Pablo Olavide university building"], "alt": "Edificio de la Universidad Pablo Olavide"}
        img = {"archivo_commons": "File:Mayor and rector Pablo Olavide.jpg", "descripcion_commons": "Mayor and rector"}
        self.assertFalse(CM.correspondencia(art, sol, img)[0])

    def test_licencia(self):
        self.assertFalse(CM.evidencia_licencia({"url": "https://example.com/f.jpg", "licencia": "cc-by", "autor": "Fulano"}))
        f = {"autor": "A / Wikimedia Commons", "licencia": "cc-by", "fuente": "https://commons.wikimedia.org/wiki/File:A.jpg",
             "licencia_url": "https://creativecommons.org/licenses/by/4.0/"}
        self.assertTrue(CM.evidencia_licencia(f, commons_api=True))
        self.assertFalse(CM.evidencia_licencia({**f, "licencia_url": ""}, commons_api=True))

    def test_huella_y_short(self):
        self.assertTrue(CM.repetida({"archivo": "B", "huella": 1025}, {"A"}, [1024]))
        self.assertFalse(CM.short_acreditado({"creditos": ["Foto: autor"]}))
        self.assertFalse(CM.short_acreditado({"medios": [{"archivo": "A", "autor": "A", "licencia": "CC BY", "sha256": "a"*64}]}))
        self.assertTrue(CM.short_acreditado({"sha256_video": "a"*64, "audio": {"modelo":"piper","licencia":"CC0","fuente":"https://example.org/modelo","sha256_modelo":"a"*64}, "medios": [{"archivo": "vineta:a", "autor": "NewTimes.news", "licencia": "ilustración propia", "sha256": "a"*64, "ilustracion": True}]}))

    def test_vineta_rechaza_nan(self):
        self.assertFalse(vinetas.validar([{"t":"rect", "p":[0,0,float("nan"),10],"c":"#000000"}]*3))


class ControlFuentes(unittest.TestCase):
    def test_sindicado_y_url(self):
        texto = "Reuters — " + " ".join("palabra"+str(i) for i in range(60))
        f = [{"url": "https://medio1.com/n/1", "texto": texto}, {"url": "https://medio2.com/n/2", "texto": texto}]
        self.assertEqual(len(CE.clusters(f, lambda u: u.split("/")[2])), 1)
        self.assertEqual(CE.canonica("https://www.example.org/x?utm_source=a#b"), "https://example.org/x")
        self.assertFalse(CE.url_publica("https://1.2.3.4/x"))

    def test_evidencias_y_medio_propio(self):
        f = [{"url": "https://uno.es/a", "texto": "El museo abre una sala nueva hoy."},
             {"url": "https://dos.es/b", "texto": "El nuevo espacio expositivo abre hoy.", "medio_propio": True}]
        d = {"titulo": "El museo abre una sala", "cuerpo": "La ampliación permite mostrar colecciones hasta ahora almacenadas."}
        resp = {"problemas": [], "fuentes": [{"id": 1, "rol": "hecho", "evidencia": "El museo abre una sala nueva hoy"},
                                           {"id": 2, "rol": "hecho", "evidencia": "El nuevo espacio expositivo abre hoy"}],
                "aporte": {"tipo": "contexto", "fragmento": d["cuerpo"]}}
        c = CE.evaluar_verificacion(d, f, resp, lambda u: u.split("/")[2], set())
        self.assertEqual(c["grupos"], 1)
        self.assertTrue(c["problemas"])


if __name__ == "__main__":
    unittest.main()
