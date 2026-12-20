"""Evidencia compartida efímera ES/EN, independiente del juicio de publicación."""
import json
import sqlite3
import time
from pathlib import Path

TTL = 20 * 60


def _db(estado):
    estado = Path(estado)
    estado.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(estado / "evidencia-rss.sqlite3", timeout=5)
    con.execute("CREATE TABLE IF NOT EXISTS evidencias (url TEXT PRIMARY KEY, ts INTEGER, datos TEXT)")
    return con


def leer(estado, url):
    try:
        with _db(estado) as con:
            row = con.execute("SELECT datos FROM evidencias WHERE url=? AND ts>=?",
                              (url, int(time.time()) - TTL)).fetchone()
        return json.loads(row[0]) if row else None
    except (sqlite3.Error, OSError, ValueError):
        return None


def guardar(estado, url, evidencia):
    # No guardar HTML completo, claves, prompts ni veredictos de publicación.
    datos = {k: evidencia[k] for k in ("texto_verificado", "publicada", "agencia_metadata", "titulo_verificado", "origen_detectado") if k in evidencia}
    if not datos.get("texto_verificado") or not datos.get("publicada"):
        return
    try:
        with _db(estado) as con:
            ahora = int(time.time())
            con.execute("INSERT OR REPLACE INTO evidencias VALUES (?,?,?)", (url, ahora, json.dumps(datos, ensure_ascii=False)))
            con.execute("DELETE FROM evidencias WHERE ts < ?", (ahora - TTL,))
            con.execute("DELETE FROM evidencias WHERE url IN (SELECT url FROM evidencias ORDER BY ts DESC LIMIT -1 OFFSET 1500)")
    except (sqlite3.Error, OSError, ValueError):
        # Ante fallo de caché, se vuelve a leer la fuente.
        return
