#!/bin/bash
# Se ejecuta como usuario newtimes, dentro del flock de cada unidad.
set -euo pipefail
cd /srv/newtimes/redactor
git pull -q --rebase origin main
exec /usr/bin/python3 redaccion/servidor/redactor.py "$@"
