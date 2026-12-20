#!/usr/bin/env bash
# Instala el conector MCP PÚBLICO de NewTimes.news para ChatGPT (solo lectura) en el VPS.
# Uso:  sudo bash /srv/newtimes/repo/deploy/instalar-mcp-publico.sh   (se puede repetir)
#
# Deja el servidor en 127.0.0.1:3003 (servicio newtimes-mcp-publico) y lo publica en
# https://newtimes.news/mcp a través de nginx.
#
# No toca el MCP administrativo (newtimes-mcp.service, su código, su configuración ni su sitio de nginx):
# usa otro nombre de servicio, otro puerto, otro entorno de Python y otro fragmento de nginx.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecútalo con sudo"; exit 1; }
REPO="/srv/newtimes/repo"
VENV="/srv/newtimes/mcp-publico-venv"
SITIO="/etc/nginx/sites-available/newtimes"
SERVICIO="newtimes-mcp-publico.service"
FRAGMENTO="/etc/nginx/snippets/newtimes-mcp-publico.conf"
PUERTO=3003

# 0. Estado previo del MCP administrativo, para comprobar al final que sigue igual
ADMIN_ANTES=$(systemctl is-active newtimes-mcp.service 2>/dev/null || true)

# El puerto tiene que estar libre (o ser ya de este mismo servicio)
if ss -ltnH "sport = :$PUERTO" | grep -q . && ! systemctl is-active -q "$SERVICIO"; then
  echo "El puerto $PUERTO ya está en uso por otro programa; no se instala nada." >&2
  exit 1
fi

# 1. Entorno de Python propio (no toca los paquetes del sistema ni los del MCP administrativo)
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r "$REPO/conector_mcp/requirements.txt"

# 2. Servicio
install -m 644 "$REPO/deploy/$SERVICIO" /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q "$SERVICIO"
systemctl restart "$SERVICIO"

# 3. nginx: añade «location = /mcp» al sitio newtimes.news si aún no está; si nginx -t falla, se deshace
install -m 644 "$REPO/deploy/nginx-mcp-publico.conf" "$FRAGMENTO"
if ! grep -q "newtimes-mcp-publico.conf" "$SITIO"; then
  cp "$SITIO" "$SITIO.antes-mcp-publico"
  # se inserta una vez, justo antes del bloque del panel de supervisión (dentro del server de 443)
  sed -i "0,/location \^~ \/supervision\//s||include $FRAGMENTO;\n\n    location ^~ /supervision/|" "$SITIO"
  if ! grep -q "newtimes-mcp-publico.conf" "$SITIO" || ! nginx -t; then
    mv "$SITIO.antes-mcp-publico" "$SITIO"
    echo "No se pudo añadir /mcp a nginx; se ha dejado la configuración como estaba." >&2
    exit 1
  fi
fi
nginx -t && systemctl reload nginx

# 4. Comprobaciones: el público responde y el administrativo sigue como estaba
sleep 2
systemctl --no-pager --lines=5 status "$SERVICIO" || true
LISTA='{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
if curl -fsS -X POST "http://127.0.0.1:$PUERTO/mcp" -H 'Host: newtimes.news' -H 'Content-Type: application/json' \
     -H 'Accept: application/json, text/event-stream' -d "$LISTA" | grep -q '"ultimas_noticias"'; then
  echo "MCP público: responde en 127.0.0.1:$PUERTO"
else
  echo "AVISO: el MCP público no responde; mira journalctl -u $SERVICIO" >&2
fi
ADMIN_DESPUES=$(systemctl is-active newtimes-mcp.service 2>/dev/null || true)
echo "MCP administrativo (newtimes-mcp.service): antes=$ADMIN_ANTES, ahora=$ADMIN_DESPUES"
[ "$ADMIN_ANTES" = "$ADMIN_DESPUES" ] || echo "AVISO: el estado del MCP administrativo ha cambiado" >&2
echo
echo "URL para ChatGPT: https://newtimes.news/mcp"
