#!/bin/bash
# Se ejecuta como usuario newtimes, dentro del flock de cada unidad.
set -euo pipefail
cd /srv/newtimes/redactor
if [ -e /srv/newtimes/.editorial-local ]; then
  [ "$(cat /srv/newtimes/.editorial-local)" = /srv/newtimes/editorial.git ]
  [ "$(git remote get-url origin)" = /srv/newtimes/editorial.git ]
  git pull -q --ff-only origin main
else
  git pull -q --rebase origin main
fi
exec /usr/bin/python3 redaccion/servidor/redactor.py "$@"
