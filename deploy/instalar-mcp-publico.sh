#!/usr/bin/env bash
# Instala el conector MCP PÚBLICO de NewTimes.news para ChatGPT (solo lectura) en el VPS.
# Uso:  sudo bash /srv/newtimes/repo/deploy/instalar-mcp-publico.sh   (se puede repetir)
#
# Deja el servidor en 127.0.0.1:3003 (servicio newtimes-mcp-publico) y lo publica en
# https://newtimes.news/mcp a través de nginx.
#
# Si alguna comprobación falla (el servidor no responde por HTTP, no responde a través de nginx,
# o cambia el estado del MCP administrativo), el script deshace lo que haya hecho en esta ejecución
# (para y desactiva el servicio, retira la unidad y el cambio de nginx) y termina con error.
#
# No toca el MCP administrativo (newtimes-mcp.service, su código, su configuración ni su sitio de nginx):
# usa otro nombre de servicio, otro puerto, otro entorno de Python y otro fragmento de nginx.
#
# Las rutas se pueden cambiar con variables de entorno solo para probar el script (tests/test_instalar_mcp_publico.py).
set -euo pipefail
REPO="${MCP_PUBLICO_REPO:-/srv/newtimes/repo}"
VENV="${MCP_PUBLICO_VENV:-/srv/newtimes/mcp-publico-venv}"
SITIO="${MCP_PUBLICO_SITIO:-/etc/nginx/sites-available/newtimes}"
FRAGMENTO="${MCP_PUBLICO_FRAGMENTO:-/etc/nginx/snippets/newtimes-mcp-publico.conf}"
UNIDADES="${MCP_PUBLICO_UNIDADES:-/etc/systemd/system}"
DOMINIO="${MCP_PUBLICO_DOMINIO:-newtimes.news}"
SERVICIO="newtimes-mcp-publico.service"
PUERTO=3003
[ "$(id -u)" -eq 0 ] || [ -n "${MCP_PUBLICO_PRUEBA:-}" ] || { echo "Ejecútalo con sudo" >&2; exit 1; }

# --- Marcha atrás ----------------------------------------------------------------------------
# Se apunta lo que existía antes, para devolverlo exactamente a ese estado si algo falla.
UNIDAD_PREVIA=""; FRAGMENTO_PREVIO=""; SITIO_PREVIO=""; ACTIVO_ANTES=0; HABILITADO_ANTES=0
TMP=$(mktemp -d)
COMPLETADO=0

deshacer() {
  local codigo=$?
  [ "$COMPLETADO" = 1 ] && { rm -rf "$TMP"; return; }
  echo "ERROR: la instalación del MCP público ha fallado; se deshacen los cambios." >&2
  set +e
  if [ -n "$SITIO_PREVIO" ]; then
    cp "$SITIO_PREVIO" "$SITIO"
  fi
  if [ -n "$FRAGMENTO_PREVIO" ]; then cp "$FRAGMENTO_PREVIO" "$FRAGMENTO"; else rm -f "$FRAGMENTO"; fi
  nginx -t >/dev/null 2>&1 && systemctl reload nginx
  if [ -n "$UNIDAD_PREVIA" ]; then
    cp "$UNIDAD_PREVIA" "$UNIDADES/$SERVICIO"
    systemctl daemon-reload
    [ "$HABILITADO_ANTES" = 1 ] || systemctl disable -q "$SERVICIO"
    if [ "$ACTIVO_ANTES" = 1 ]; then systemctl restart "$SERVICIO"; else systemctl stop "$SERVICIO"; fi
  else
    systemctl stop "$SERVICIO"
    systemctl disable -q "$SERVICIO"
    rm -f "$UNIDADES/$SERVICIO"
    systemctl daemon-reload
  fi
  rm -rf "$TMP"
  echo "Cambios deshechos. Revisa: journalctl -u $SERVICIO -n 50" >&2
  exit "$([ "$codigo" -ne 0 ] && echo "$codigo" || echo 1)"
}
trap deshacer EXIT

falla() { echo "ERROR: $*" >&2; exit 1; }

# --- 0. Estado previo -------------------------------------------------------------------------
ADMIN_ANTES=$(systemctl is-active newtimes-mcp.service 2>/dev/null || true)
systemctl is-active -q "$SERVICIO" 2>/dev/null && ACTIVO_ANTES=1
systemctl is-enabled -q "$SERVICIO" 2>/dev/null && HABILITADO_ANTES=1
[ -f "$UNIDADES/$SERVICIO" ] && { cp "$UNIDADES/$SERVICIO" "$TMP/unidad"; UNIDAD_PREVIA="$TMP/unidad"; }
[ -f "$FRAGMENTO" ] && { cp "$FRAGMENTO" "$TMP/fragmento"; FRAGMENTO_PREVIO="$TMP/fragmento"; }
[ -f "$SITIO" ] || falla "no existe $SITIO"

# El puerto tiene que estar libre (o ser ya de este mismo servicio)
if [ "$ACTIVO_ANTES" = 0 ] && ss -ltnH "sport = :$PUERTO" | grep -q .; then
  falla "el puerto $PUERTO ya está en uso por otro programa"
fi

# --- 1. Entorno de Python propio --------------------------------------------------------------
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r "$REPO/conector_mcp/requirements.txt"

# --- 2. Servicio ------------------------------------------------------------------------------
install -m 644 "$REPO/deploy/$SERVICIO" "$UNIDADES/"
systemctl daemon-reload
systemctl enable -q "$SERVICIO"
systemctl restart "$SERVICIO"

# --- 3. nginx: «location = /mcp» en el sitio newtimes.news -------------------------------------
install -m 644 "$REPO/deploy/nginx-mcp-publico.conf" "$FRAGMENTO"
if ! grep -q "newtimes-mcp-publico.conf" "$SITIO"; then
  cp "$SITIO" "$TMP/sitio"; SITIO_PREVIO="$TMP/sitio"
  # se inserta una vez, justo antes del bloque del panel de supervisión (dentro del server de 443)
  sed -i "0,/location \^~ \/supervision\//s||include $FRAGMENTO;\n\n    location ^~ /supervision/|" "$SITIO"
  grep -q "newtimes-mcp-publico.conf" "$SITIO" || falla "no se encontró dónde añadir /mcp en $SITIO"
fi
nginx -t || falla "nginx -t no acepta la configuración"
systemctl reload nginx

# --- 4. Comprobaciones: si falla alguna, se deshace todo --------------------------------------
LISTA='{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
comprobar() {  # $1: URL; resto: opciones de curl
  local url=$1; shift
  curl -fsS --max-time 10 "$@" -X POST "$url" -H 'Content-Type: application/json' \
       -H 'Accept: application/json, text/event-stream' -d "$LISTA" 2>/dev/null | grep -q '"ultimas_noticias"'
}
LOCAL_OK=0
for _ in $(seq 1 15); do
  if comprobar "http://127.0.0.1:$PUERTO/mcp" -H "Host: $DOMINIO"; then LOCAL_OK=1; break; fi
  sleep 1
done
[ "$LOCAL_OK" = 1 ] || falla "el MCP público no responde en 127.0.0.1:$PUERTO"
echo "Comprobación 1/3: el MCP público responde en 127.0.0.1:$PUERTO"

comprobar "https://$DOMINIO/mcp" --resolve "$DOMINIO:443:127.0.0.1" \
  || falla "el MCP público no responde a través de nginx en https://$DOMINIO/mcp"
echo "Comprobación 2/3: responde a través de nginx en https://$DOMINIO/mcp"

ADMIN_DESPUES=$(systemctl is-active newtimes-mcp.service 2>/dev/null || true)
[ "$ADMIN_ANTES" = "$ADMIN_DESPUES" ] \
  || falla "el estado del MCP administrativo ha cambiado (antes=$ADMIN_ANTES, ahora=$ADMIN_DESPUES)"
echo "Comprobación 3/3: MCP administrativo (newtimes-mcp.service) sin cambios: $ADMIN_DESPUES"

COMPLETADO=1
echo
echo "Listo. URL para ChatGPT: https://$DOMINIO/mcp"
