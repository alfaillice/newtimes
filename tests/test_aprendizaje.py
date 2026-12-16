"""Aprendizaje de la redacción: lecciones a partir de los descartes (sin red ni API)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion" / "servidor"))
import aprendizaje  # noqa: E402


class AprendizajeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig = aprendizaje.ESTADO, aprendizaje.DOC
        aprendizaje.ESTADO = Path(self.tmp.name)
        aprendizaje.DOC = Path(self.tmp.name) / "aprendizaje.md"

    def tearDown(self):
        aprendizaje.ESTADO, aprendizaje.DOC = self.orig
        self.tmp.cleanup()

    def test_categorias(self):
        self.assertEqual(aprendizaje.categoria("cifras que no están en las fuentes: 12"), "cifras")
        self.assertEqual(aprendizaje.categoria("la verificación encontró datos sin sostén: x"), "verificacion")
        self.assertEqual(aprendizaje.categoria("menos de 3 medios distintos: tema"), "pocas_fuentes")
        self.assertEqual(aprendizaje.categoria("algo raro"), "otro")

    def test_un_error_aislado_no_es_leccion(self):
        aprendizaje.registrar("es", "economia", "alberto-rodrigo", "cifras que no están en las fuentes: 12")
        self.assertEqual(aprendizaje.lecciones_redactor("es", "economia"), "")

    def test_errores_repetidos_dan_leccion_con_ejemplos(self):
        for _ in range(2):
            aprendizaje.registrar("es", "economia", "alberto-rodrigo",
                                  "la verificación encontró datos sin sostén: el cargo de Cuerpo no figura; la fecha 3 de mayo no está")
        aprendizaje.registrar("es", "deportes", "pedro-gonzalez", "cifras que no están en las fuentes: 90")
        lec = aprendizaje.lecciones_redactor("es", "economia")
        self.assertIn("LECCIONES", lec)
        self.assertIn("(2×)", lec)
        self.assertIn("el cargo de Cuerpo no figura", lec)
        self.assertEqual(aprendizaje.lecciones_redactor("es", "deportes"), "")

    def test_lecciones_del_jefe_y_documento(self):
        for _ in range(3):
            aprendizaje.registrar("es", "cultura", "jesus-lozano", "menos de 3 medios distintos: concierto")
        aprendizaje.registrar("es", "cultura", "jesus-lozano", "", resultado="publicada")
        self.assertIn("cultura (3×)", aprendizaje.lecciones_jefe("es"))
        doc = aprendizaje.documentar(("es",)).read_text(encoding="utf-8")
        self.assertIn("| cultura | 1 | 3 | pocas_fuentes (3) |", doc)
        self.assertIn("### Jefe de redacción", doc)

    def test_documento_publico_sin_medios(self):
        import re
        aprendizaje.PATRONES_MEDIOS = [re.compile(r"El País|Reuters")]
        try:
            for _ in range(2):
                aprendizaje.registrar("es", "espana", "alvaro-luna", "la verificación encontró datos sin sostén: "
                                      "la cita solo está en El País (elpais.com/x) y no en Reuters; el INE (ine.es) da otra cifra")
            doc = aprendizaje.documentar(("es",)).read_text(encoding="utf-8")
        finally:
            aprendizaje.PATRONES_MEDIOS = []
        self.assertNotIn("El País", doc)
        self.assertNotIn("elpais.com", doc)
        self.assertNotIn("Reuters", doc)
        self.assertIn("ine.es", doc)


if __name__ == "__main__":
    unittest.main()
