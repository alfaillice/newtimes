import importlib.util
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from email.utils import format_datetime
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "redaccion" / "servidor"))
import motor_ia as IA
import evidencia_cache as EC
import redactor as R
import curiosidades as C

spec = importlib.util.spec_from_file_location("vigilancia", ROOT / "deploy/newtimes-vigilancia.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)


def respuesta(coste=0, stop="stop"):
    return {"model": "ejemplo:free", "choices": [{"finish_reason": stop, "message": {"content": "ok"}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": coste}}


class Motor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "ficticia"}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_gratis_sin_herramientas_de_pago(self):
        with mock.patch.object(IA, "_peticion", return_value=respuesta()) as peticion:
            r = IA.generar("s", "u", 16000, self.raiz)
        url, cuerpo, _ = peticion.call_args.args
        self.assertEqual(url, IA.OPENROUTER)
        self.assertEqual(cuerpo["model"], "openrouter/free")
        self.assertLessEqual(cuerpo["max_tokens"], 6144)
        self.assertFalse({"tools", "plugins", "web_search_options", "models"} & cuerpo.keys())
        self.assertEqual(r.coste, 0)

    def test_modelo_pago_rechazado_antes_de_enviar(self):
        with mock.patch.dict(os.environ, {"NEWTIMES_OPENROUTER_MODELO": "anthropic/claude"}), mock.patch.object(IA, "_peticion") as p:
            with self.assertRaises(IA.ErrorMotor):
                IA.generar("s", "u", 100, self.raiz)
            p.assert_not_called()

    def test_cupo_reserva_compartida_y_fallos(self):
        with mock.patch.dict(os.environ, {"NEWTIMES_OPENROUTER_LIMITE_DIARIO": "10"}), mock.patch.object(IA, "_peticion", side_effect=IA.ErrorMotor("fallo")) as p:
            for _ in range(5):
                with self.assertRaises(IA.ErrorMotor):
                    IA.generar("s", "u", 100, self.raiz, "es")
            with self.assertRaises(IA.ErrorMotor):
                IA.generar("s", "u", 100, self.raiz, "es")
            self.assertEqual(p.call_count, 5)
            with self.assertRaises(IA.ErrorMotor):
                IA.generar("s", "u", 100, self.raiz, "en")
            self.assertEqual(p.call_count, 6)

    def test_429_no_repite_y_usa_ollama_local_si_configurado(self):
        e = IA.ErrorMotor("HTTP 429"); e.codigo = 429
        with mock.patch.dict(os.environ, {"NEWTIMES_OLLAMA_URL":"http://127.0.0.1:11434"}), mock.patch.object(IA,"_peticion",side_effect=[e,respuesta(),respuesta()]) as p:
            self.assertEqual(IA.generar("s","u",100,self.raiz).proveedor, "ollama")
            self.assertEqual(IA.generar("s","u",100,self.raiz).proveedor, "ollama")
            self.assertEqual(p.call_count,3)
            self.assertTrue(p.call_args.args[0].startswith("http://127.0.0.1:"))

    def test_ollama_no_acepta_host_publico(self):
        with mock.patch.dict(os.environ, {"NEWTIMES_IA_PROVEEDOR":"ollama","NEWTIMES_OLLAMA_URL":"http://example.org:11434"}), mock.patch.object(IA,"_peticion") as p:
            with self.assertRaises(IA.ErrorMotor):
                IA.generar("s","u",100,self.raiz)
            p.assert_not_called()

    def test_respuesta_incompleta_o_cobro_rechazados(self):
        for resp in (respuesta(stop="length"),respuesta(coste=.05)):
            with mock.patch.object(IA, "_peticion", return_value=resp):
                with self.assertRaises(IA.ErrorMotor):
                    IA.generar("s","u",100,self.raiz)

    def test_cache_compartida_expira(self):
        fecha = datetime.now(R.TZ).isoformat()
        dato = {"publicada": fecha, "texto_verificado":"x"*700, "titulo_verificado":"Noticia", "privado":"no guardar"}
        EC.guardar(self.raiz,"https://abc.es/a",dato)
        self.assertNotIn("privado", EC.leer(self.raiz,"https://abc.es/a"))
        with mock.patch.object(EC.time, "time", return_value=EC.time.time()+EC.TTL+1):
            self.assertIsNone(EC.leer(self.raiz,"https://abc.es/a"))

    def test_documentacion_no_admite_url_inventada(self):
        catalogo = [{"titulo":"Historia real", "url":"https://abc.es/a", "resumen":"dato"}]
        datos = {"candidatas":[{"tema":"x","fuentes":[{"url":"https://abc.es/a"},{"url":"https://abc.es/inventada"}]}]}
        with mock.patch.object(R,"archivo_compartido",return_value=catalogo), mock.patch.object(R,"claude",return_value=json.dumps(datos)):
            r=json.loads(C.claude_con_busqueda("s","u"))
        self.assertEqual(r["candidatas"][0]["fuentes"],[{"url":"https://abc.es/a"}])


class Vigilancia(unittest.TestCase):
    def prueba(self, edad, edad_local, visible=True):
        ahora = datetime.now(V.TZ).replace(microsecond=0)
        fecha = ahora - timedelta(minutes=edad)
        ruta = "/2026/12/20/articulo/"
        rss = f"<rss><channel><item><link>https://newtimes.news{ruta}</link><pubDate>{format_datetime(fecha)}</pubDate><category>España</category></item></channel></rss>"
        html = f'<a href="{ruta}">artículo</a>' if visible else "<html></html>"
        local = (ahora-timedelta(minutes=edad_local), ruta)
        with mock.patch.object(V,"descargar",side_effect=[html.encode(),rss.encode()]):
            return V.comprobar_publica("es",ahora,local)

    def test_http_200_sin_actualidad_no_es_publicacion(self):
        self.assertFalse(self.prueba(300,300)["publicacion_verificada"])

    def test_portada_no_contiene_noticia_reciente(self):
        self.assertFalse(self.prueba(15,15,False)["publicacion_verificada"])

    def test_local_mas_reciente_bloquea_verde(self):
        self.assertFalse(self.prueba(60,5)["publicacion_verificada"])

    def test_publica_coincide_con_local(self):
        self.assertTrue(self.prueba(15,15)["publicacion_verificada"])

    def test_observacion_no_lanza_procesos(self):
        with mock.patch.dict(os.environ,{},clear=True), mock.patch.object(V.subprocess,"run") as p:
            self.assertFalse(V.lanzar("web",{},datetime.now(V.TZ)))
            p.assert_not_called()
