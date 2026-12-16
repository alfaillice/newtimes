#!/usr/bin/env bash
# Instala las viñetas de NewTimes (carpeta fuera de Git y temporizador de dibujos con IA).
# Uso:  sudo bash /srv/newtimes/redactor/deploy/instalar-vinetas.sh   (se puede repetir)
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecútalo con sudo"; exit 1; }
DIR="/srv/newtimes/redactor"
install -d -o newtimes -g newtimes -m 755 /srv/newtimes/vinetas
install -m 644 "$DIR/deploy/newtimes-vinetas.service" "$DIR/deploy/newtimes-vinetas.timer" /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q --now newtimes-vinetas.timer
echo "Listo. Prueba sin guardar:"
echo "  sudo -u newtimes env \$(cat /etc/newtimes/redactor.env | xargs) python3 $DIR/redaccion/servidor/vinetas_ia.py --prueba 'Titular'"
