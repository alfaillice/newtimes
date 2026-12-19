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
