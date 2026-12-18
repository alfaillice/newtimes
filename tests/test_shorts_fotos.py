import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "redaccion" / "servidor"))
import shorts  # noqa: E402

TITULO = "La selección femenina cae ante Montenegro (29-25) tras una ventaja de seis goles"
ENTRADILLA = "Estitxu Rodríguez y Danila So Delgado lideraron el ataque español."
ETIQUETAS = ["balonmano", "selección española", "Europeo 2026", "Montenegro"]
ECUADOR = "Presidencia de la República del Ecuador Europeo 2026 Category:Presidencia de Ecuador"


class FotosDelTitular(unittest.TestCase):
    def test_palabras_del_titular(self):
        p = shorts.palabras_titular(TITULO)
        self.assertIn(shorts._raiz("seleccion"), p)
        self.assertIn(shorts._raiz("femenina"), p)
        self.assertIn(shorts._raiz("montenegro"), p)
        self.assertNotIn("tras", p)  # palabra vacía
        self.assertNotIn("cae", p)   # demasiado corta
        self.assertNotIn("29", p)    # cifras fuera

    def test_raiz_une_formas_de_genero_y_numero(self):
        self.assertEqual(shorts._raiz("femenina"), shorts._raiz("femenino"))
        self.assertEqual(shorts._raiz("femeninas"), shorts._raiz("femenino"))
        self.assertEqual(shorts._raiz("goles"), shorts._raiz("gol"))

    def test_deporte_sale_de_la_etiqueta(self):
        self.assertEqual(shorts.deporte_de(TITULO, ENTRADILLA, *ETIQUETAS), ["balonmano", "handball"])
        self.assertIsNone(shorts.deporte_de("Ford plantea un ERTE en Almussafes"))

    def test_rechaza_fotos_de_la_presidencia_de_ecuador(self):
        p, d = shorts.palabras_titular(TITULO), shorts.deporte_de(TITULO, ENTRADILLA, *ETIQUETAS)
        self.assertFalse(shorts.encaja(ECUADOR, p, d))

    def test_acepta_la_foto_del_equipo_nombrada_como_el_titular(self):
        p, d = shorts.palabras_titular(TITULO), shorts.deporte_de(TITULO, ENTRADILLA, *ETIQUETAS)
        self.assertTrue(shorts.encaja("Selección femenina de balonmano de España en el Europeo 2026", p, d))

    def test_en_deportes_exige_el_deporte(self):
        p, d = shorts.palabras_titular(TITULO), shorts.deporte_de(TITULO, ENTRADILLA, *ETIQUETAS)
        # Dos palabras del titular pero ningún balonmano/handball: no es una foto del partido
        self.assertFalse(shorts.encaja("Selección femenina de España con Montenegro en la cumbre de la UE", p, d))

    def test_fuera_de_deportes_basta_con_dos_palabras_del_titular(self):
        p = shorts.palabras_titular("Ford plantea un ERTE para 4.100 trabajadores de Almussafes")
        self.assertTrue(shorts.encaja("Fábrica de Ford en Almussafes, plantilla", p, None))
        self.assertFalse(shorts.encaja("Ford Motor Company logo", p, None))

    def test_consultas_salen_del_titular(self):
        c = shorts.consultas_titular(TITULO, ["balonmano", "handball"])
        self.assertTrue(c[0].startswith("seleccion femenina"))
        self.assertIn("balonmano seleccion femenina", c)
        self.assertNotIn("europeo", " ".join(c))  # la etiqueta suelta no es búsqueda

    def test_fotos_libres_busca_con_el_titular_y_descarta_ecuador(self):
        a = SimpleNamespace(titulo=TITULO, entradilla=ENTRADILLA, etiquetas=ETIQUETAS,
                            seccion={"slug": "deportes"}, foto=None, fotos_extra=[])
        licencia = next(iter(shorts.LIBRES))
        candidatas = [
            {"url": "u1", "archivo_commons": "File:Presidencia Ecuador Europeo 2026.jpg", "texto": ECUADOR},
            {"url": "u2", "archivo_commons": "File:Selección femenina balonmano España.jpg",
             "texto": "Selección femenina de balonmano de España Europeo 2026"},
        ]
        consultas_vistas = []

        def fake_buscar(consulta, n=12):
            consultas_vistas.append(consulta)
            return [dict(c) for c in candidatas]

        def fake_preparar(art, img, salida, cache, avisos):
            return {**img, "original": "x", "licencia": licencia, "archivo": img["archivo_commons"]}

        with mock.patch.object(shorts.build, "preparar_foto", lambda *a, **k: None), \
             mock.patch.object(shorts, "buscar_commons", fake_buscar), \
             mock.patch.object(shorts.build, "_preparar_imagen", fake_preparar), mock.patch.object(shorts, "_huella", return_value=12345):
            fotos = shorts.fotos_libres(a)
        nombres = [f["archivo"] for f in fotos]
        self.assertEqual(nombres, ["File:Selección femenina balonmano España.jpg"])
        self.assertTrue(consultas_vistas and consultas_vistas[0].startswith("seleccion"))


if __name__ == "__main__":
    unittest.main()

