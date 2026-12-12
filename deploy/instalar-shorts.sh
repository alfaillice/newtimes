#!/usr/bin/env bash
# Instala el generador de vídeos cortos (después de instalar-redactor.sh).
# Uso:  sudo bash /srv/newtimes/redactor/deploy/instalar-shorts.sh   (se puede repetir)
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecútalo con sudo"; exit 1; }
DIR="/srv/newtimes/redactor"
PIPER="/opt/newtimes/piper"
echo "==> 1/3 ffmpeg, fuente Inter y voz Piper (es_ES davefx, licencia CC0)"
DEBIAN_FRONTEND=noninteractive apt-get install -y -q ffmpeg fonts-inter >/dev/null
install -d "$PIPER"
[ -x "$PIPER/venv/bin/piper" ] || { python3 -m venv "$PIPER/venv"; "$PIPER/venv/bin/pip" install -q piper-tts; }
for e in onnx onnx.json; do
  [ -s "$PIPER/es_ES-davefx-medium.$e" ] || curl -sfL -o "$PIPER/es_ES-davefx-medium.$e" \
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.$e"
done
chmod -R a+rX "$PIPER"
echo "==> 2/3 Carpeta de vídeos (fuera de Git)"
install -d -o newtimes -g newtimes -m 755 /srv/newtimes/videos /srv/newtimes/videos/es
echo "==> 3/3 Temporizador"
install -m 644 "$DIR/deploy/newtimes-shorts.service" "$DIR/deploy/newtimes-shorts.timer" /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q --now newtimes-shorts.timer
echo "Listo. Prueba sin publicar:"
echo "  sudo -u newtimes env \$(cat /etc/newtimes/redactor.env | xargs) python3 $DIR/redaccion/servidor/shorts.py --prueba"
