#!/usr/bin/env bash
# Instala el conector MCP de NewTimes.news para ChatGPT en el VPS.
# Uso:  sudo bash /srv/newtimes/repo/deploy/instalar-mcp.sh   (se puede repetir)
# Deja el servidor en 127.0.0.1:3003 y lo publica en https://newtimes.news/mcp a través de nginx.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecútalo con sudo"; exit 1; }
REPO="/srv/newtimes/repo"
VENV="/srv/newtimes/mcp-venv"
SITIO="/etc/nginx/sites-available/newtimes"

# 1. Entorno de Python propio (no toca los paquetes del sistema)
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r "$REPO/conector_mcp/requirements.txt"

# 2. Servicio
install -m 644 "$REPO/deploy/newtimes-mcp.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q newtimes-mcp.service
systemctl restart newtimes-mcp.service

# 3. nginx: añade «location = /mcp» al sitio si aún no está; si nginx -t falla, se deshace
install -m 644 "$REPO/deploy/nginx-mcp.conf" /etc/nginx/snippets/newtimes-mcp.conf
if ! grep -q "newtimes-mcp.conf" "$SITIO"; then
  cp "$SITIO" "$SITIO.antes-mcp"
  # se inserta una vez, justo antes del bloque del panel de supervisión (dentro del server de 443)
  sed -i '0,/location \^~ \/supervision\//s||include /etc/nginx/snippets/newtimes-mcp.conf;\n\n    location ^~ /supervision/|' "$SITIO"
  if ! grep -q "newtimes-mcp.conf" "$SITIO" || ! nginx -t; then
    mv "$SITIO.antes-mcp" "$SITIO"
    echo "No se pudo añadir /mcp a nginx; se ha dejado la configuración como estaba." >&2
    exit 1
  fi
fi
nginx -t && systemctl reload nginx

sleep 2
systemctl --no-pager --lines=5 status newtimes-mcp.service || true
echo
echo "Listo. Comprueba que responde:"
echo "  curl -s -X POST https://newtimes.news/mcp -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \\"
echo "    -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}'"
echo "URL para ChatGPT: https://newtimes.news/mcp"
