"""Datos NewTimes (datos_newtimes.py) y revisión editorial humana (revision_editorial.py)."""
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import datos_newtimes as D  # noqa: E402
import revision_editorial as R  # noqa: E402

TZ = ZoneInfo("Europe/Madrid")
INE = {"organismo": "INE", "url": "https://www.ine.es/dyngs/Prensa/IPC1126.htm", "fecha": "2026-12-15"}


class FuentesOficiales(unittest.TestCase):
    def test_organismos_prioritarios(self):
        for url in ("https://www.ine.es/x", "https://www.boe.es/diario_boe/", "https://opendata.aemet.es/a",
                    "https://www.nasa.gov/a", "https://ec.europa.eu/eurostat/web/main", "https://www.bde.es/wbe/es/"):
            self.assertTrue(D.organismo_de(url)["prioritario"], url)

    def test_medios_no_valen(self):
        for url in ("https://elpais.com/economia/", "https://www.ine.es.falso.com/", "http://www.ine.es/", "https://efe.com/"):
            self.assertIsNone(D.organismo_de(url), url)

    def test_bloque_con_fuente_no_oficial_falla(self):
        with self.assertRaisesRegex(ValueError, "organismo oficial"):
            D.validar([{"tipo": "cronologia", "titulo": "x", "entradas": [{"fecha": "a", "texto": "b"}] * 2,
                        "fuente": {"organismo": "El País", "url": "https://elpais.com/a"}}])


class Calculos(unittest.TestCase):
    def bloque(self, **k):
        return {"tipo": "calculo", "titulo": "t", "fuente": INE, **k}

    def test_media_pensiones(self):
        vals = [2.9, 2.3, 2.3, 3.4, 3.2, 3.2, 3.2, 3.6, 4.3, 4.9, 4.9, 4.0]
        b = D.validar([self.bloque(operacion="media", valores=vals, esperado=3.5)])[0]
        self.assertAlmostEqual(b["resultado"]["valor"], 3.5167, places=3)

    def test_esperado_que_no_cuadra_falla(self):
        with self.assertRaisesRegex(ValueError, "el cálculo da"):
            D.validar([self.bloque(operacion="media", valores=[1, 2], esperado=2)])

    def test_operaciones(self):
        self.assertAlmostEqual(D.calcular({"operacion": "variacion", "valores": [200, 250]})["valor"], 25)
        self.assertAlmostEqual(D.calcular({"operacion": "diferencia", "valores": [4.1, 3.7]})["valor"], 0.4)
        self.assertAlmostEqual(D.calcular({"operacion": "proporcion", "valores": [1, 4]})["valor"], 25)
        self.assertAlmostEqual(D.calcular({"operacion": "aplicar_porcentaje", "valores": [100, 4]})["valor"], 104)

    def test_texto_no_es_numero(self):
        with self.assertRaisesRegex(ValueError, "no es un número"):
            D.validar([self.bloque(operacion="media", valores=["4,9"])])

    def test_formato_espanol(self):
        self.assertEqual(D.formato(4.0), "4,0")
        self.assertEqual(D.formato(1234.5), "1234,5")
        self.assertEqual(D.formato(12345.5), "12.345,5")
        self.assertEqual(D.formato(4.0, 1, "en"), "4.0")


class Dibujo(unittest.TestCase):
    def test_grafico_tabla_y_marcas(self):
        bloques = D.validar([
            {"tipo": "grafico", "titulo": "IPC", "unidad": " %", "categorias": ["a", "b", "c"],
             "series": [{"nombre": "General", "valores": [3.0, 4.9, 4.0]}], "fuente": INE},
            {"tipo": "tabla", "titulo": "UE", "columnas": ["Mes", "España", "Zona euro"],
             "filas": [["nov", 4.1, 3.7]], "diferencia": {"columnas": [2, 3]}, "fuente": INE},
        ])
        html = D.insertar("<p>Uno</p>\n<p>[[datos:2]]</p>\n<p>Dos</p>\n<h2>Claves</h2>\n<ul></ul>", bloques)
        self.assertLess(html.index("dn--tabla"), html.index("Dos"))          # la tabla, en su marca
        self.assertLess(html.index("dn--grafico"), html.index("<h2>Claves"))  # el gráfico, antes de Claves
        self.assertIn("+0,4", html)                                           # diferencia calculada
        self.assertIn("<svg", html)
        self.assertNotIn("</p>", html.split("dn--grafico")[1].split("</figure>")[0])  # sin párrafos: no desordena anuncios

    def test_fuentes_oficiales_sin_repetir(self):
        b = {"titulo": "x", "fuente": INE}
        self.assertEqual(len(D.fuentes_oficiales([b, b])), 1)


class Revision(unittest.TestCase):
    def meta(self, titulo, seccion="sociedad", dias=0, **k):
        fecha = datetime(2026, 12, 23, 10, 0, tzinfo=TZ) + timedelta(days=dias)
        return {"titulo": titulo, "entradilla": "", "seccion": seccion, "fecha": fecha.isoformat(), **k}

    def test_retener_suicidio(self):
        m = self.meta("Un estudio analiza el suicidio entre adolescentes")
        self.assertEqual(R.clasificar(m, "")["nivel"], "retener")
        self.assertFalse(R.publicable(m, "")[0])

    def test_revisar_detenido_se_publica(self):
        m = self.meta("La Guardia Civil detiene a un concejal", "espana")
        c = R.clasificar(m, "El concejal fue detenido este martes.")
        self.assertEqual(c, {"nivel": "revisar", "motivos": ["acusaciones"]})
        self.assertTrue(R.publicable(m, "El concejal fue detenido este martes.")[0])

    def test_alto_el_fuego_no_es_violencia_sexual(self):
        self.assertIsNone(R.clasificar(self.meta("Rusia denuncia una violación del alto el fuego", "internacional"), ""))

    def test_aprobada_se_publica_y_rechazada_no(self):
        base = self.meta("Un menor de edad muere en un accidente")
        self.assertFalse(R.publicable(base, "")[0])
        self.assertTrue(R.publicable({**base, "revision": {"nivel": "retener", "estado": "aprobada"}}, "")[0])
        self.assertFalse(R.publicable({**base, "revision": {"nivel": "revisar", "estado": "rechazada"}}, "")[0])

    def test_noticias_antiguas_no_se_tocan(self):
        self.assertTrue(R.publicable(self.meta("Un estudio sobre el suicidio", dias=-30), "")[0])

    def test_curiosidades_y_propios_quedan_fuera(self):
        self.assertIsNone(R.clasificar(self.meta("La leyenda del suicidio de Cleopatra", "curiosidades"), ""))
        self.assertIsNone(R.clasificar(self.meta("Suicidio y prensa", propio=True), ""))

    def test_salud_solo_en_sus_secciones(self):
        self.assertEqual(R.clasificar(self.meta("Aprobado un nuevo fármaco contra la migraña", "ciencia-salud"), "")["nivel"], "retener")
        self.assertIsNone(R.clasificar(self.meta("La farmacéutica sube en bolsa tras su nuevo fármaco", "economia"), ""))

    def test_anotar(self):
        m = R.anotar(self.meta("Detenido un hombre por una agresión sexual"), "")
        self.assertEqual(m["revision"]["estado"], "pendiente")
        self.assertEqual(m["revision"]["nivel"], "retener")


class RedactorDatos(unittest.TestCase):
    """El redactor del servidor solo acepta datos con cifras que estén en el texto de la fuente oficial."""
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion/servidor"))
        import redactor
        cls.R = redactor

    def test_cifras_contra_la_fuente_oficial(self):
        txt = "La tasa anual del IPC se sitúa en el 4,0% en noviembre; en octubre fue del 4,9 %."
        fuentes = [{"url": "https://www.ine.es/x", "texto": txt}, {"url": "https://elpais.com/a", "texto": "7,7"}]
        ok = {"tipo": "grafico", "titulo": "t", "categorias": ["oct", "nov"],
              "series": [{"nombre": "IPC", "valores": [4.9, 4.0]}], "fuente": {"organismo": "INE", "url": "https://www.ine.es/x"}}
        inventada = {**ok, "series": [{"nombre": "IPC", "valores": [4.9, 7.7]}]}
        de_un_medio = {**ok, "fuente": {"organismo": "El País", "url": "https://elpais.com/a"}}
        buenos = self.R.datos_verificados([inventada, ok, de_un_medio], fuentes)
        self.assertEqual([i for i, _ in buenos], [2])

    def test_marcas_renumeradas(self):
        c = "Uno.\n\n[[datos:1]]\n\nDos.\n\n[[datos:2]]\n\nTres."
        self.assertEqual(self.R.renumerar_marcas(c, [(2, {})]), "Uno.\n\nDos.\n\n[[datos:1]]\n\nTres.")


if __name__ == "__main__":
    unittest.main()
