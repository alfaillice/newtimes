"""deploy/instalar-mcp-publico.sh con systemctl, nginx, ss y curl simulados.

Comprueba que, si una comprobación falla, el instalador termina con error y no deja nada activo
(servicio parado y desactivado, unidad retirada, nginx como estaba) y que nunca actúa sobre el MCP
administrativo (newtimes-mcp.service). No necesita root, systemd ni red.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / "deploy/instalar-mcp-publico.sh"

SITIO = """server {
    listen 443 ssl http2 default_server;
    server_name newtimes.news;
    location / { try_files $uri $uri/ =404; }

    # Panel de supervisión
    location ^~ /supervision/ {
        proxy_pass http://127.0.0.1:3002;
    }
}
"""

# Cada orden simulada apunta su llamada en $ESTADO/llamadas y lee su comportamiento de variables FALLA_*.
SYSTEMCTL = r"""#!/usr/bin/env bash
echo "systemctl $*" >> "$ESTADO/llamadas"
op=$1; shift
[ "$op" = "-q" ] && { op=$1; shift; }
[ "${1:-}" = "-q" ] && shift
unidad=${1:-}
case "$op" in
  is-active)
    if [ "$unidad" = newtimes-mcp.service ]; then
      n=$(cat "$ESTADO/admin-consultas" 2>/dev/null || echo 0); echo $((n+1)) > "$ESTADO/admin-consultas"
      if [ -n "${FALLA_ADMIN:-}" ] && [ "$n" -ge 1 ]; then echo inactive; exit 3; fi
      echo active; exit 0
    fi
    [ -f "$ESTADO/activo-$unidad" ] && { echo active; exit 0; }; echo inactive; exit 3 ;;
  is-enabled) [ -f "$ESTADO/habilitado-$unidad" ] && exit 0; exit 1 ;;
  enable) touch "$ESTADO/habilitado-$unidad" ;;
  disable) rm -f "$ESTADO/habilitado-$unidad" ;;
  start|restart) touch "$ESTADO/activo-$unidad" ;;
  stop) rm -f "$ESTADO/activo-$unidad" ;;
  daemon-reload|reload) ;;
esac
exit 0
"""
NGINX = """#!/usr/bin/env bash
echo "nginx $*" >> "$ESTADO/llamadas"
[ -n "${FALLA_NGINX_T:-}" ] && grep -q newtimes-mcp-publico "$MCP_PUBLICO_SITIO" && exit 1
exit 0
"""
SS = """#!/usr/bin/env bash
[ -n "${PUERTO_OCUPADO:-}" ] && echo "LISTEN 0 4096 127.0.0.1:3003 0.0.0.0:*"
exit 0
"""
CURL = """#!/usr/bin/env bash
echo "curl $*" >> "$ESTADO/llamadas"
case "$*" in
  *127.0.0.1:3003*) [ -n "${FALLA_LOCAL:-}" ] && exit 7 ;;
  *https://*) [ -n "${FALLA_NGINX_HTTP:-}" ] && exit 22 ;;
esac
[ -f "$ESTADO/activo-newtimes-mcp-publico.service" ] || exit 7
echo '{"result":{"tools":[{"name":"search"},{"name":"ultimas_noticias"}]}}'
"""
NADA = "#!/usr/bin/env bash\nexit 0\n"


class InstaladorMCPPublico(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.bin = self.tmp / "bin"
        self.estado = self.tmp / "estado"
        for d in (self.bin, self.estado, self.tmp / "unidades", self.tmp / "snippets", self.tmp / "venv/bin"):
            d.mkdir(parents=True)
        for nombre, contenido in (("systemctl", SYSTEMCTL), ("nginx", NGINX), ("ss", SS), ("curl", CURL),
                                  ("sleep", NADA)):
            (self.bin / nombre).write_text(contenido)
            (self.bin / nombre).chmod(0o755)
        for nombre in ("python", "pip"):  # entorno de Python ya creado, pip simulado
            (self.tmp / "venv/bin" / nombre).write_text(NADA)
            (self.tmp / "venv/bin" / nombre).chmod(0o755)
        self.sitio = self.tmp / "sitio-newtimes"
        self.sitio.write_text(SITIO)
        self.unidad = self.tmp / "unidades/newtimes-mcp-publico.service"
        self.fragmento = self.tmp / "snippets/newtimes-mcp-publico.conf"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def instalar(self, **fallos):
        entorno = dict(os.environ, PATH=f"{self.bin}:{os.environ['PATH']}", ESTADO=str(self.estado),
                       MCP_PUBLICO_PRUEBA="1", MCP_PUBLICO_REPO=str(RAIZ), MCP_PUBLICO_VENV=str(self.tmp / "venv"),
                       MCP_PUBLICO_SITIO=str(self.sitio), MCP_PUBLICO_FRAGMENTO=str(self.fragmento),
                       MCP_PUBLICO_UNIDADES=str(self.tmp / "unidades"), **{k: "1" for k in fallos})
        return subprocess.run(["bash", str(SCRIPT)], env=entorno, capture_output=True, text=True, timeout=60)

    def llamadas(self):
        f = self.estado / "llamadas"
        return f.read_text().splitlines() if f.exists() else []

    def assert_nada_activo(self, r):
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(self.unidad.exists(), "la unidad sigue instalada")
        self.assertFalse((self.estado / "activo-newtimes-mcp-publico.service").exists(), "el servicio sigue activo")
        self.assertFalse((self.estado / "habilitado-newtimes-mcp-publico.service").exists(), "sigue habilitado")
        self.assertFalse(self.fragmento.exists(), "el fragmento de nginx sigue instalado")
        self.assertEqual(self.sitio.read_text(), SITIO, "nginx no ha vuelto a como estaba")

    def assert_admin_intacto(self):
        for linea in self.llamadas():
            if "newtimes-mcp.service" in linea:
                self.assertTrue(linea.startswith("systemctl is-active"), linea)

    def test_instalacion_correcta(self):
        r = self.instalar()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(self.unidad.exists())
        self.assertTrue((self.estado / "activo-newtimes-mcp-publico.service").exists())
        self.assertIn("include " + str(self.fragmento), self.sitio.read_text())
        self.assertLess(self.sitio.read_text().index("newtimes-mcp-publico"), self.sitio.read_text().index("/supervision/"))
        self.assertIn("Comprobación 3/3", r.stdout)
        self.assertTrue(any("https://newtimes.news/mcp" in l and "--resolve" in l for l in self.llamadas()))
        self.assert_admin_intacto()
        # repetirla no duplica el include
        self.assertEqual(self.instalar().returncode, 0)
        self.assertEqual(self.sitio.read_text().count("newtimes-mcp-publico.conf"), 1)

    def test_falla_si_no_responde_en_local(self):
        r = self.instalar(FALLA_LOCAL=1)
        self.assert_nada_activo(r)
        self.assertIn("no responde en 127.0.0.1:3003", r.stderr)
        self.assert_admin_intacto()

    def test_falla_si_no_responde_por_nginx(self):
        r = self.instalar(FALLA_NGINX_HTTP=1)
        self.assert_nada_activo(r)
        self.assertIn("a través de nginx", r.stderr)
        self.assert_admin_intacto()

    def test_falla_si_nginx_rechaza_la_configuracion(self):
        r = self.instalar(FALLA_NGINX_T=1)
        self.assert_nada_activo(r)
        self.assertIn("nginx -t", r.stderr)

    def test_falla_si_cambia_el_mcp_administrativo(self):
        r = self.instalar(FALLA_ADMIN=1)
        self.assert_nada_activo(r)
        self.assertIn("MCP administrativo ha cambiado", r.stderr)
        self.assert_admin_intacto()

    def test_no_instala_nada_si_el_puerto_esta_ocupado(self):
        r = self.instalar(PUERTO_OCUPADO=1)
        self.assert_nada_activo(r)
        self.assertIn("puerto 3003", r.stderr)
        self.assertFalse(any(l.startswith("systemctl enable") for l in self.llamadas()))

    def test_fallo_en_reinstalacion_deja_la_version_anterior(self):
        self.assertEqual(self.instalar().returncode, 0)
        sitio_bueno = self.sitio.read_text()
        r = self.instalar(FALLA_LOCAL=1)
        self.assertNotEqual(r.returncode, 0)
        self.assertTrue(self.unidad.exists())  # la que ya estaba
        self.assertTrue((self.estado / "activo-newtimes-mcp-publico.service").exists())
        self.assertEqual(self.sitio.read_text(), sitio_bueno)


if __name__ == "__main__":
    unittest.main()
