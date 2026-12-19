"""Las guías no pueden prohibir la atribución que exige el verificador."""
import sys
import unittest
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "redaccion" / "servidor"))
import redactor as r


class AtribucionEditorialTests(unittest.TestCase):
    def test_prompts_es_en(self):
        agente = {"nombre": "Prueba", "estilo": "neutro"}
        tema = {"seccion": "espana", "tema": "Hecho"}
        ahora = datetime.now(r.TZ)
        for archivo, prompt, prohibicion, atribucion in [
            ("GUIA.md", r._prompts_es, "Los medios no se nombran", "Atribución transparente"),
            ("GUIDE.md", r._prompts_en, "Sources appear only", "Transparent attribution"),
        ]:
            guia = (r.RAIZ / "redaccion" / archivo).read_text()
            sistema, usuario = prompt(agente, tema, guia, ahora, "")
            self.assertNotIn(prohibicion, sistema)
            self.assertIn(atribucion, sistema)
            self.assertNotIn("hables de las fuentes en el texto", usuario)
            self.assertNotIn("or mention the sources in the text", usuario)
