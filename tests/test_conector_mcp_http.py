"""Prueba de extremo a extremo del conector MCP público por HTTP real.

Arranca conector_mcp/servidor.py como proceso aparte, en un puerto libre de 127.0.0.1, contra una web
de muestra en una carpeta temporal (sin red, sin VPS), y le habla por HTTP de dos formas:
  1. peticiones JSON-RPC a mano (lo que hace ChatGPT): initialize, tools/list, tools/call;
  2. el cliente MCP oficial (mcp.client.streamable_http) si está instalado.

Necesita el paquete mcp (conector_mcp/requirements.txt); si falta, se omite.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_conector_mcp import crear_web_muestra  # noqa: E402

try:
    import mcp  # noqa: F401
    HAY_MCP = True
except ImportError:
    HAY_MCP = False

CABECERAS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
             "MCP-Protocol-Version": "2025-06-18", "Host": "newtimes.news"}


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@unittest.skipUnless(HAY_MCP, "falta el paquete mcp (pip install -r conector_mcp/requirements.txt)")
class ConectorMCPPorHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        crear_web_muestra(Path(cls.tmp.name))
        cls.puerto = puerto_libre()
        cls.url = f"http://127.0.0.1:{cls.puerto}/mcp"
        entorno = dict(os.environ, NEWTIMES_MCP_PUBLICO_ORIGEN=cls.tmp.name, NEWTIMES_MCP_PUBLICO_HOSTS="newtimes.news")
        cls.registro = open(Path(cls.tmp.name) / "servidor.log", "w+")
        cls.proc = subprocess.Popen([sys.executable, str(RAIZ / "conector_mcp/servidor.py"), "--puerto", str(cls.puerto)],
                                    env=entorno, stdout=cls.registro, stderr=subprocess.STDOUT)
        limite = time.monotonic() + 20
        while time.monotonic() < limite:
            if cls.proc.poll() is not None:
                break
            try:
                with socket.create_connection(("127.0.0.1", cls.puerto), timeout=0.5):
                    return
            except OSError:
                time.sleep(0.2)
        cls.registro.seek(0)
        salida = cls.registro.read()
        cls.tearDownClass()
        raise RuntimeError("el servidor MCP no arrancó:\n" + salida)

    @classmethod
    def tearDownClass(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
        cls.registro.close()
        cls.tmp.cleanup()

    def rpc(self, metodo, params=None, cabeceras=None):
        cuerpo = {"jsonrpc": "2.0", "id": 1, "method": metodo}
        if params is not None:
            cuerpo["params"] = params
        peticion = urllib.request.Request(self.url, data=json.dumps(cuerpo).encode(), method="POST",
                                          headers=cabeceras or CABECERAS)
        with urllib.request.urlopen(peticion, timeout=10) as r:
            return json.loads(r.read())

    def herramienta(self, nombre, argumentos):
        r = self.rpc("tools/call", {"name": nombre, "arguments": argumentos})["result"]
        return r, (json.loads(r["content"][0]["text"]) if not r.get("isError") else r["content"][0]["text"])

    def test_inicio_y_lista_de_herramientas(self):
        info = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                       "clientInfo": {"name": "prueba", "version": "1"}})["result"]
        self.assertEqual(info["serverInfo"]["name"], "newtimes")
        herramientas = {t["name"]: t for t in self.rpc("tools/list")["result"]["tools"]}
        self.assertEqual(set(herramientas), {"search", "fetch", "ultimas_noticias", "secciones"})
        for t in herramientas.values():
            self.assertTrue(t["annotations"]["readOnlyHint"], t["name"])

    def test_buscar_y_leer(self):
        _, datos = self.herramienta("search", {"query": "Coudet", "edicion": "es"})
        self.assertEqual(datos["results"][0]["id"], "/2026/12/20/elche-ficha-coudet/")
        self.assertEqual(datos["results"][0]["url"], "https://newtimes.news/2026/12/20/elche-ficha-coudet/")
        _, noticia = self.herramienta("fetch", {"id": datos["results"][0]["id"]})
        self.assertEqual(noticia["title"], "El Elche ficha a Coudet")
        self.assertIn("Primer párrafo", noticia["text"])
        self.assertEqual(noticia["metadata"]["fuentes"][0]["medio"], "El País")

    def test_ultimas_y_secciones(self):
        _, ultimas = self.herramienta("ultimas_noticias", {"edicion": "es", "limite": 5})
        self.assertEqual(ultimas["noticias"][0]["autor"], "Pedro González")
        _, secciones = self.herramienta("secciones", {"edicion": "en"})
        self.assertEqual(secciones["secciones"][0]["seccion"], "Sport")

    def test_errores_controlados(self):
        r, texto = self.herramienta("fetch", {"id": "/../../etc/passwd"})
        self.assertTrue(r["isError"])
        self.assertIn("id no válido", texto)
        r, texto = self.herramienta("fetch", {"id": "/2026/01/01/no-existe/"})
        self.assertTrue(r["isError"])
        self.assertIn("no existe", texto)

    def test_rechaza_host_ajeno(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.rpc("tools/list", cabeceras=dict(CABECERAS, Host="atacante.example"))
        self.assertEqual(e.exception.code, 421)

    def test_cliente_mcp_oficial(self):
        import anyio
        from mcp import ClientSession
        from mcp.client.streamable_http import streamable_http_client

        async def usar():
            async with streamable_http_client(self.url) as transporte:
                leer, escribir = transporte[0], transporte[1]
                async with ClientSession(leer, escribir) as sesion:
                    await sesion.initialize()
                    nombres = {t.name for t in (await sesion.list_tools()).tools}
                    r = await sesion.call_tool("search", {"query": "lotería navidad"})
                    return nombres, json.loads(r.content[0].text)

        nombres, datos = anyio.run(usar)
        self.assertIn("fetch", nombres)
        self.assertEqual(datos["results"][0]["id"], "/2026/12/22/loteria-navidad-gordo/")


if __name__ == "__main__":
    unittest.main()
