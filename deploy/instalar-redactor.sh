#!/usr/bin/env bash
# Instala el redactor automático en el servidor (ejecutar después de instalar.sh).
# Uso:  sudo bash /srv/newtimes/repo/deploy/instalar-redactor.sh
# Se puede ejecutar varias veces.
set -euo pipefail
USUARIO="newtimes"
DIR="/srv/newtimes/redactor"
REPO_SSH="git@github.com:alfaillice/newtimes.git"
ENV="/etc/newtimes/redactor.env"
[ "$(id -u)" -eq 0 ] || { echo "Ejecútalo con sudo"; exit 1; }
[ ! -e /srv/newtimes/.editorial-local ] || { echo "Diario local activo: no ejecutar el instalador histórico de GitHub"; exit 1; }

# Carpeta personal real del usuario: puede no existir si el usuario es anterior al instalador
CASA="$(getent passwd "$USUARIO" | cut -d: -f6)"
if [ -z "$CASA" ] || [ "$CASA" = "/nonexistent" ]; then
  CASA="/home/$USUARIO"
  usermod -d "$CASA" "$USUARIO"
fi
[ -d "$CASA" ] || install -d -o "$USUARIO" -g "$USUARIO" -m 755 "$CASA"
install -d -o "$USUARIO" -g "$USUARIO" -m 700 "$CASA/.ssh"
CLAVE="$CASA/.ssh/id_redactor"

echo "==> 1/4 Clave de API"
mkdir -p /etc/newtimes
if [ ! -f "$ENV" ]; then
  umask 077
  read -rsp "Clave OpenRouter de NewTimes (no se muestra): " K; echo
  [ -n "$K" ] || { echo "No se ha configurado una clave"; exit 1; }
  printf 'OPENROUTER_API_KEY=%s\nNEWTIMES_OPENROUTER_MODELO=openrouter/free\nNEWTIMES_OPENROUTER_LIMITE_DIARIO=50\nNEWTIMES_MAX=2\n' "$K" > "$ENV"
  unset K
elif ! grep -qE '^(OPENROUTER_API_KEY|NEWTIMES_OLLAMA_URL)=.' "$ENV"; then
  echo "El entorno existente no configura IA gratuita/local. Revisar con sudoedit; no se modifica ni se arrancan servicios."
  exit 1
fi
chown root:"$USUARIO" "$ENV"; chmod 640 "$ENV"

echo "==> 2/4 Clave SSH con permiso de escritura en GitHub"
if [ ! -f "$CLAVE" ]; then
  sudo -u "$USUARIO" ssh-keygen -q -t ed25519 -N "" -C "newtimes-redactor-escritura" -f "$CLAVE"
fi
sudo -u "$USUARIO" sh -c "ssh-keyscan -t ed25519 github.com >> ~/.ssh/known_hosts 2>/dev/null; sort -u -o ~/.ssh/known_hosts ~/.ssh/known_hosts"
export GIT_SSH_COMMAND="ssh -i $CLAVE -o IdentitiesOnly=yes"
if ! sudo -u "$USUARIO" GIT_SSH_COMMAND="$GIT_SSH_COMMAND" git ls-remote "$REPO_SSH" >/dev/null 2>&1; then
  echo
  echo "Añade esta clave en GitHub > alfaillice/newtimes > Settings > Deploy keys > Add deploy key"
  echo "y MARCA 'Allow write access':"
  echo; cat "$CLAVE.pub"; echo
  read -rp "Pulsa Intro cuando la hayas añadido... " _
fi

echo "==> 3/4 Copia de trabajo del redactor"
if [ ! -d "$DIR/.git" ]; then
  sudo -u "$USUARIO" GIT_SSH_COMMAND="$GIT_SSH_COMMAND" git clone -q "$REPO_SSH" "$DIR"
fi
sudo -u "$USUARIO" git -C "$DIR" config core.sshCommand "$GIT_SSH_COMMAND"
sudo -u "$USUARIO" git -C "$DIR" config user.name "NewTimes Redactor"
sudo -u "$USUARIO" git -C "$DIR" config user.email "redaccion@newtimes.news"
sudo -u "$USUARIO" git -C "$DIR" pull -q --rebase origin main

echo "==> 4/4 Temporizador"
for u in newtimes-redactor newtimes-redactor-en newtimes-ampliar newtimes-encargos newtimes-titulares newtimes-salud newtimes-salud-api; do
  install -m 644 "$DIR/deploy/$u.service" /etc/systemd/system/
  install -m 644 "$DIR/deploy/$u.timer" /etc/systemd/system/
done
touch /srv/newtimes/.redactor.lock; chown "$USUARIO":"$USUARIO" /srv/newtimes/.redactor.lock
systemctl daemon-reload
systemctl enable -q --now newtimes-redactor.timer newtimes-redactor-en.timer newtimes-ampliar.timer newtimes-encargos.timer newtimes-titulares.timer newtimes-salud.timer newtimes-salud-api.timer
echo
echo "Temporizadores instalados. Las pruebas deben ejecutarse en una copia aislada; --prueba escribe archivos."
echo "Ver los registros con journalctl -u newtimes-redactor -u newtimes-redactor-en -u newtimes-encargos."
