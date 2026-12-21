import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'redaccion/servidor'))
import autonomia as a
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vinetas
from types import SimpleNamespace


class Autonomia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'config').mkdir()
        self.now = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)
        self.commits = []

    def publicar(self, hechos, archivos, mensaje):
        self.commits.append((hechos, archivos, mensaje))

    def test_confirmacion_doble(self):
        self.assertEqual(a.fase(self.root), 'observacion')
        p = self.root / a.CONFIG
        p.write_text('fase: servidor\nclaude_pausado_confirmado: false\n')
        self.assertEqual(a.fase(self.root), 'observacion')
        p.write_text('fase: servidor\nclaude_pausado_confirmado: true\n')
        self.assertEqual(a.fase(self.root), 'servidor')

    def test_mensual_una_vez_persistente(self):
        self.assertFalse(a.preparar_mensual(self.root, self.now, 'observacion', self.publicar))
        self.assertTrue(a.preparar_mensual(self.root, self.now, 'servidor', self.publicar))
        self.assertEqual(len(self.commits), 1)
        p = next((self.root / 'redaccion/encargos/pendientes').glob('*.yaml'))
        self.assertTrue(a.autorizado(p, yaml.safe_load(p.read_text()), 'servidor'))
        p.unlink()  # ya procesado, la marca evita duplicarlo tras reinicio
        self.assertFalse(a.preparar_mensual(self.root, self.now + timedelta(days=1), 'servidor', self.publicar))
        self.assertFalse(a.preparar_mensual(self.root, self.now.replace(day=8), 'servidor', self.publicar))
        self.assertTrue(a.preparar_mensual(self.root, self.now.replace(month=2), 'servidor', self.publicar))

    def test_retener_legado_sin_borrar(self):
        p = self.root / 'redaccion/encargos/pendientes/claude.yaml'
        p.parent.mkdir(parents=True)
        p.write_text('tipo: lanzamiento-youtube\n')
        self.assertFalse(a.autorizado(p, yaml.safe_load(p.read_text()), 'servidor'))
        self.assertTrue(a.autorizado(p, yaml.safe_load(p.read_text()), 'observacion'))
        self.assertIsNone(a.plan_mensual(self.root, self.now, 'servidor'))
        self.assertTrue(p.exists())
        self.assertTrue(a.autorizado(p, {'origen':'manual','aprobado_por':'editor'}, 'servidor'))

    def test_cola_vinetas_no_pierde_entradas(self):
        cola = self.root / 'vinetas'
        def art(n):
            return SimpleNamespace(ruta_fuente=f'content/es/2027/01/01/{n}.md', titulo=n, entradilla='', seccion={'nombre':'Cultura'}, edicion='es', fecha_iso='2027-01-01')
        with patch.object(vinetas, 'VINETAS_DIR', cola):
            vinetas.pendiente(art('uno'))
            vinetas.pendiente(art('dos'))
            vinetas.pendiente(art('uno'))
            previa = vinetas.leer_cola()
            self.assertEqual(len(previa), 2)
            clave = next(iter(previa))
            vinetas._json_atomico(cola / f'{clave}.json', {'formas':[]})
            self.assertEqual(vinetas.limpiar_cola(), 1)
            self.assertNotIn(clave, vinetas.leer_cola())

    def test_reserva_sin_subir_tope(self):
        self.assertTrue(a.cupo_edicion(100, 73, 2, 20))
        self.assertFalse(a.cupo_edicion(100, 74, 2, 20))
        self.assertTrue(a.cupo_edicion(100, 74, 2, 21))

    def test_telemetria_48h(self):
        a.registrar_ciclo(self.root, self.now - timedelta(hours=49), 'en', 2, 1, 'publicado', 5)
        a.registrar_ciclo(self.root, self.now, 'es', 4, 2, 'publicado', 20)
        a.registrar_ciclo(self.root, self.now, 'en', 2, 0, 'sin_publicacion', 20)
        r = a.resumen_ciclos(self.root, self.now)
        self.assertEqual(r['por_edicion']['es']['publicados'], 2)
        self.assertEqual(r['por_edicion']['en']['ciclos'], 1)

    def test_auditoria_no_finge_exito(self):
        with patch.object(a.subprocess, 'run', return_value=type('P', (), {'returncode':1})()):
            self.assertFalse(a.auditar_diario(self.root, self.now, 'observacion', self.publicar, lambda _: None))
        self.assertEqual(self.commits, [])

    def test_informe_solo_agregado(self):
        def simular(*args, **kwargs):
            a.guardar_json(self.root / '.estado/autonomia/hemeroteca/resumen.json', {'articulos':4, 'medios_renderizados':{'recursos':4}})
            return type('P', (), {'returncode':0})()
        with patch.object(a.subprocess, 'run', side_effect=simular):
            self.assertTrue(a.auditar_diario(self.root, self.now, 'observacion', self.publicar, lambda _: None))
            self.assertFalse(a.auditar_diario(self.root, self.now + timedelta(hours=1), 'observacion', self.publicar, lambda _: None))
        self.assertEqual(self.commits[0][1], [a.INFORME])
        self.assertEqual(json.loads((self.root / a.INFORME).read_text())['fase'], 'observacion')
        self.assertNotIn('hemeroteca', json.loads((self.root / a.INFORME).read_text()))
        self.assertTrue((self.root / '.estado/autonomia/hemeroteca/informe-interno.json').is_file())


if __name__ == '__main__':
    unittest.main()
