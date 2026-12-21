"""Guías, prompts y verificador siguen la misma política de fuentes (prensa confidencial)."""
import sys
import unittest
import json
from unittest import mock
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
            # Política del 16/12 (confirmada el 21/12): prensa confidencial, organismos oficiales citados.
            ("GUIA.md", r._prompts_es, "Atribución transparente", "Fuentes de prensa confidenciales"),
            ("GUIDE.md", r._prompts_en, "Transparent attribution", "Press sources are confidential"),
        ]:
            guia = (r.RAIZ / "redaccion" / archivo).read_text()
            sistema, usuario = prompt(agente, tema, guia, ahora, "")
            self.assertNotIn(prohibicion, sistema)
            self.assertIn(atribucion, sistema)
            self.assertNotIn("hables de las fuentes en el texto", usuario)
            self.assertNotIn("or mention the sources in the text", usuario)


    def test_articulo_actualidad_menos_de_300_palabras_no_publica(self):
        tema = {"seccion":"espana", "tema":"Hecho", "actualidad_estricta":True}
        d = {"titulo":"Hecho de actualidad", "cuerpo":"Texto contrastado. " * 120}
        with mock.patch.object(r, "claude", return_value=json.dumps(d)), mock.patch.object(r, "verificar_editorial") as verificar:
            self.assertIsNone(r._escribir(tema, {}, [], "s", "u", datetime.now(r.TZ)))
        verificar.assert_not_called()
