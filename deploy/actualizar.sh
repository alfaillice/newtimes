#!/usr/bin/env bash
# Lo ejecuta el temporizador cada 5 minutos (usuario newtimes).
# Descarga cambios del origen editorial (local tras la migración) y reconstruye si hay novedades,
# y en cualquier caso al menos una vez por hora.
set -euo pipefail
REPO="/srv/newtimes/repo"
WEB="/srv/newtimes/public"
MARCA="/srv/newtimes/.ultima-construccion"

cd "$REPO"
# La actualización del árbol y el render comparten el bloqueo con Vega.
exec 9>/srv/newtimes/.multimedia.lock
/usr/bin/flock -w 110 9
if [ -e /srv/newtimes/.editorial-local ]; then
  [ "$(cat /srv/newtimes/.editorial-local)" = /srv/newtimes/editorial.git ]
  [ "$(git remote get-url origin)" = /srv/newtimes/editorial.git ]
fi
if [ -n "$(git status --porcelain)" ]; then
  echo "ERROR: árbol de producción no limpio; no se descarta ningún cambio" >&2
  exit 1
fi
git fetch -q origin main
ANTES=$(git rev-parse HEAD)
DESPUES=$(git rev-parse origin/main)
CAMBIOS=0
if [ "$ANTES" != "$DESPUES" ]; then
  git merge -q --ff-only origin/main
  [ "$(git rev-parse HEAD)" = "$DESPUES" ]
  CAMBIOS=1
  echo "nuevo commit: $(git log -1 --format='%h %s')"
fi

VIEJA=1
if [ -f "$MARCA" ] && [ -n "$(find "$MARCA" -mmin -60)" ]; then VIEJA=0; fi

ULTIMO_OK=$(cat "$MARCA" 2>/dev/null || true)
MEDIA=0
if [ -f /srv/newtimes/.media-pendiente ] && [ /srv/newtimes/.media-pendiente -nt "$MARCA" ]; then MEDIA=1; fi
if [ "$CAMBIOS" = 1 ] || [ "$VIEJA" = 1 ] || [ "$MEDIA" = 1 ] || [ ! -d "$WEB" ] || [ "$ULTIMO_OK" != "$DESPUES" ]; then
  python3 "$REPO/build.py" --out "$WEB"
  printf '%s\n' "$DESPUES" > "$MARCA"
  python3 "$REPO/deploy/indexnow.py" "$WEB" "/srv/newtimes/.indexnow.json" || true
fi

/usr/bin/flock -u 9

# Lotería de Navidad: vuelve a poner en la web los resultados guardados y, el día del sorteo,
# descarga los nuevos (como mucho cada 4 minutos). Si falla, la web sigue igual.
python3 "$REPO/redaccion/servidor/loteria.py" --salida "$WEB" || true
# Sección Loterías: resultados de la ONCE (como mucho una descarga cada 20 minutos)
python3 "$REPO/redaccion/servidor/once.py" --salida "$WEB" || true
# Resultados de Loterías y Apuestas del Estado (combinacionganadora.com): solo descarga lo que falta
python3 "$REPO/redaccion/servidor/selae.py" --salida "$WEB" || true
