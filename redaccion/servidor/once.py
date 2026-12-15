#!/usr/bin/env python3
"""Resultados de la ONCE para la sección Loterías (/seccion/loterias/).

Lee el XML público de resultados de la ONCE (https://www.juegosonce.es/rss/sorteos2.xml), como mucho
una vez cada 20 minutos, y deja /loterias/once.json en la web. Lo llama deploy/actualizar.sh después de
cada construcción; si la ONCE no responde, la web conserva el último resultado guardado.
No usa la API de Claude.

Uso: python3 redaccion/servidor/once.py --salida /srv/newtimes/public [--archivo prueba.xml]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import loterias_historico as historico

URL = "https://www.juegosonce.es/rss/sorteos2.xml"
CACHE = Path("/srv/newtimes/.once.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; NewTimesBot/1.0; +https://newtimes.news/como-trabajamos/)"}
TZ = ZoneInfo("Europe/Madrid")
# Orden en la web: primero los sorteos de número y serie, después los demás
ORDEN = ["Cupón Diario", "Cuponazo", "Sueldazo Fin de Semana", "Eurojackpot", "Super Once", "Triplex de la ONCE",
         "Dupla de la ONCE", "Mi Día"]
NOMBRES = {"Super 11": "Super Once"}  # el XML llama «Super 11» al SuperOnce


def _texto(item, etiqueta: str) -> str:
    nodo = item.find(etiqueta)
    return html.unescape((nodo.text or "").strip()) if nodo is not None else ""


def leer(xml: bytes) -> list[dict]:
    raiz = ET.fromstring(xml)
    juegos: dict = {}
    for item in raiz.iter("item"):
        tipo = _texto(item, "tipo")
        tipo = NOMBRES.get(tipo, tipo)
        fecha = _texto(item, "fecha")
        numero = _texto(item, "numero")
        if not tipo or not numero:
            continue
        m = re.search(r"(\d{2})/(\d{2})/(\d{4})", fecha)
        sorteo = re.search(r"Sorteo\s+(\d+)", fecha)
        ent = {
            "numero": numero, "serie": _texto(item, "serie"), "adicional": _texto(item, "adic"),
            "sorteo": int(sorteo.group(1)) if sorteo else None,
        }
        bote = _texto(item, "importebote")
        j = juegos.setdefault(tipo, {"juego": tipo, "fecha_texto": re.sub(r",\s*Sorteo\s+\d+", "", fecha),
                                     "fecha": f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else "",
                                     "bote": int(bote) if bote.isdigit() and int(bote) > 0 else 0,
                                     "resultados": []})
        j["resultados"].append(ent)
    lista = sorted(juegos.values(), key=lambda j: ORDEN.index(j["juego"]) if j["juego"] in ORDEN else 99)
    for j in lista:
        j["resultados"].sort(key=lambda r: r["sorteo"] or 0)
    return lista


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    ap.add_argument("--archivo")
    ap.add_argument("--cache", default=str(CACHE))
    ap.add_argument("--historico", default=str(historico.DIR))
    a = ap.parse_args()
    cache = Path(a.cache)
    destino = Path(a.salida) / "loterias" / "once.json"
    if not destino.parent.exists():
        return 0
    if a.archivo or not cache.exists() or time.time() - cache.stat().st_mtime > 1200:
        try:
            if a.archivo:
                datos = Path(a.archivo).read_bytes()
            else:
                with urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=20) as r:
                    datos = r.read(2_000_000)
            juegos = leer(datos)
            if juegos:
                cache.write_text(json.dumps({"actualizado": datetime.now(TZ).isoformat(timespec="minutes"),
                                             "fuente": URL, "juegos": juegos}, ensure_ascii=False), encoding="utf-8")
        except Exception as e:  # noqa: BLE001  la web sigue con el último resultado guardado
            print(f"once: no se pudo leer {URL}: {e}", file=sys.stderr)
            if cache.exists():
                cache.touch()  # no reintentar en cada pasada de 5 minutos
    if cache.exists():
        destino.write_text(cache.read_text(encoding="utf-8"), encoding="utf-8")
        # Buscador de sorteos anteriores: cada resultado queda guardado por juego y fecha
        for j in json.loads(cache.read_text(encoding="utf-8")).get("juegos", []):
            historico.guardar(Path(a.historico), historico.clave_once(j["juego"]), j["juego"], j.get("fecha", ""), j)
        historico.publicar(Path(a.historico), Path(a.salida))
    return 0


if __name__ == "__main__":
    sys.exit(main())
