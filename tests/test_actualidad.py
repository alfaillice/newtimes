import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / 'redaccion' / 'servidor'))
import actualidad as AC
import redactor
import build
import vinetas_ia


class ActualidadTest(unittest.TestCase):
    def test_fecha_y_ventana(self):
        ahora = datetime(2026, 12, 19, 12, 0, tzinfo=AC.TZ)
        self.assertTrue(AC.reciente('2026-12-19T10:00:00+01:00', ahora))
        for fecha in ('2026-12-18T11:59:59+01:00', '2026-12-19', '2026-12-19T11:00:00', '', '2026-12-19T12:01:00+01:00'):
            self.assertFalse(AC.reciente(fecha, ahora, horas=24), fecha)
        madrugada = ahora.replace(hour=0, minute=20)
        self.assertTrue(AC.reciente('2026-12-18T23:59:00+01:00', madrugada))

    def test_fecha_original_prevalece(self):
        nuevo = '2026-12-19T11:10:00+01:00'
        viejo = '2026-12-18T11:10:00+01:00'
        pag = f'<meta property="article:modified_time" content="{nuevo}"><script type="application/ld+json">{{"@type":"NewsArticle","datePublished":"{viejo}"}}</script>'
        self.assertEqual(AC.fecha_comprobada(nuevo, pag), viejo)
        self.assertEqual(AC.fecha_comprobada(None, f'<meta property="article:modified_time" content="{nuevo}">'), '')

    def test_lectura_rss_orden_y_rechazos(self):
        ahora = datetime.now(AC.TZ)
        reciente = (ahora - timedelta(minutes=5)).isoformat() if ahora.minute >= 5 else ahora.isoformat()
        viejo = (ahora - timedelta(hours=25)).isoformat()
        futuro = (ahora + timedelta(hours=1)).isoformat()
        xml = f'<rss><channel><item><title>A</title><link>https://elpais.com/a</link><pubDate>{viejo}</pubDate></item><item><title>B</title><link>https://elpais.com/b</link><pubDate>{reciente}</pubDate></item><item><title>C</title><link>https://elpais.com/c</link><updated>{reciente}</updated></item><item><title>D</title><link>https://elpais.com/d</link><pubDate>{futuro}</pubDate></item><item><title>E</title><link>https://elpais.com/e</link><pubDate>{ahora.isoformat()}</pubDate></item></channel></rss>'
        # Reloj fijo: evita que la prueba dependa de medianoche.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'config').mkdir()
            (root/'config/fuentes_rss.yaml').write_text('espana:\n  - {medio: El País, url: "https://example.org/rss"}\n', encoding='utf-8')
            with mock.patch.object(redactor, 'RAIZ', root), mock.patch.object(redactor, 'descargar', return_value=xml.encode()), mock.patch.object(redactor, 'datetime', wraps=datetime) as reloj:
                reloj.now.return_value = ahora
                items = redactor.leer_feeds(24)
        self.assertEqual({i['titulo'] for i in items}, {'B','E'})
        self.assertEqual(items[0]['titulo'], 'E' if reciente != ahora.isoformat() else 'B')

    def test_independencia_y_fecha(self):
        ahora = datetime.now(AC.TZ)
        a = {'url':'https://elpais.com/a','publicada':ahora.isoformat(),'texto':'Reuters: mismo hecho','origen_agencia':'reuters'}
        b = {'url':'https://elmundo.es/b','publicada':ahora.isoformat(),'texto':'Reuters: mismo hecho','origen_agencia':'reuters'}
        self.assertEqual(redactor.grupos_actuales([a,b], ahora), 1)
        b['origen_agencia']=''; b['texto']='Información obtenida por otra vía'; self.assertEqual(redactor.grupos_actuales([a,b], ahora), 2)
        b['publicada']=(ahora-timedelta(hours=25)).isoformat(); self.assertEqual(redactor.grupos_actuales([a,b], ahora), 1)

    def test_equilibrio_diario_y_cupo(self):
        ahora = datetime.now(AC.TZ).isoformat()
        items = [{"id": i, "url": u, "publicada": ahora} for i, u in enumerate(["https://elpais.com/a", "https://elmundo.es/b", "https://rtve.es/c", "https://abc.es/d"])]
        datos = '{"temas":[{"seccion":"economia","ids":[0,1],"tema":"A"},{"seccion":"cultura","ids":[2,3],"tema":"B"}]}'
        with mock.patch.object(redactor, "claude", return_value=datos):
            temas = redactor._elegir(items, "", "", {"economia":1,"cultura":0}, ["economia","cultura"], 2, "", "")
            self.assertEqual([t["seccion"] for t in temas], ["cultura","economia"])
            temas = redactor._elegir(items, "", "", {"economia":redactor.MAX_DIARIO_SECCION,"cultura":0}, ["economia","cultura"], 2, "", "")
            self.assertEqual([t["seccion"] for t in temas], ["cultura"])

    def test_foto_fuente_y_fallback(self):
        self.assertEqual(AC.commons_de_fuente('<meta property="og:image" content="https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Foo_bar.jpg/800px-Foo_bar.jpg">'), 'File:Foo bar.jpg')
        self.assertIsNone(AC.commons_de_fuente('<meta property="og:image" content="https://example.org/foto.jpg">'))
        a = SimpleNamespace(imagen={'buscar':['Foo'], 'commons_fuente':['File:Foo.jpg']}, imagenes=[])
        with mock.patch.object(build, '_preparar_imagen', side_effect=[None, {'original':'fallback'}]) as f:
            build.preparar_foto(a, Path('.'), Path('.'), [])
        self.assertEqual(f.call_args_list[0].args[1]['commons'], 'File:Foo.jpg')
        self.assertEqual(a.foto['original'], 'fallback')

    def test_temporizador_vinetas_no_api(self):
        with mock.patch.object(sys, 'argv', ['vinetas_ia.py','--max','30']), mock.patch.object(vinetas_ia, 'pedir') as pedir:
            self.assertEqual(vinetas_ia.main(), 0)
            pedir.assert_not_called()

    def test_maximo_dos_intentos_manuales(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(vinetas_ia.vinetas,'VINETAS_DIR',Path(tmp)), mock.patch.object(sys,'argv',['vinetas_ia.py','--prueba','Editorial']), mock.patch.dict('os.environ',{'OPENROUTER_API_KEY':'test'}), mock.patch.object(vinetas_ia,'pedir',return_value=None) as pedir:
            for _ in range(3):
                vinetas_ia.main()
            self.assertEqual(pedir.call_count, 2)


if __name__ == '__main__':
    unittest.main()
