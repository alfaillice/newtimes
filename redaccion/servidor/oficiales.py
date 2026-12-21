"""Organismos oficiales: qué fuentes se citan y cuáles se buscan primero (config/fuentes_oficiales.yaml).

Política (Jose, 16/12/2026): las fuentes de prensa son confidenciales y no se citan; los organismos oficiales sí.
Lo usan redactor.py (prioridad y búsqueda del documento oficial) y build.py (bloque «Fuentes oficiales»).
Sin red ni API.
"""
import functools
import re
import urllib.parse
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "config/fuentes_oficiales.yaml"


@functools.lru_cache(maxsize=1)
def cargar() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}


def _host(url: str) -> str:
    return (urllib.parse.urlsplit(str(url)).hostname or "").lower().removeprefix("www.")


def _ruta(url: str) -> str:
    p = urllib.parse.urlsplit(str(url))
    return f"{_host(url)}{p.path}".lower()


def oficial(url: str) -> dict | None:
    """Organismo oficial al que pertenece la URL, o None si no es oficial (prensa, revistas, etc.).

    Devuelve {"nombre", "nombre_en", "dominio", "prioritario"}. Gana la coincidencia más concreta:
    ec.europa.eu/eurostat es Eurostat, ecb.europa.eu es el BCE y el resto de europa.eu, la Unión Europea."""
    cfg = cargar()
    host, ruta = _host(url), _ruta(url)
    if not host:
        return None
    for p in cfg.get("prioritarios") or []:
        if p.get("prefijo"):
            if ruta.startswith(p["prefijo"].lower()):
                return {"nombre": p["nombre"], "nombre_en": p.get("nombre_en", p["nombre"]),
                        "dominio": p["dominio"], "prioritario": True}
            continue
        d = p["dominio"]
        if host == d or host.endswith("." + d):
            return {"nombre": p["nombre"], "nombre_en": p.get("nombre_en", p["nombre"]),
                    "dominio": d, "prioritario": True}
    otros = cfg.get("otros") or {}
    for d in sorted(otros, key=len, reverse=True):
        if host == d or host.endswith("." + d):
            es, en = (list(otros[d]) + [d, d])[:2]
            return {"nombre": es, "nombre_en": en, "dominio": d, "prioritario": False}
    return None


def nombre(url: str, edicion: str = "es") -> str | None:
    o = oficial(url)
    return None if not o else (o["nombre_en"] if edicion == "en" else o["nombre"])


def prioritarios_para(texto: str) -> list[dict]:
    """Organismos prioritarios cuyo ámbito toca el texto (titular, tema o texto de las fuentes),
    del que más palabras clave reúne al que menos. Lista vacía si ninguno encaja."""
    t = " " + re.sub(r"\s+", " ", (texto or "").lower()) + " "
    puntuados = []
    for p in cargar().get("prioritarios") or []:
        hits = sum(1 for k in p.get("temas") or []
                   if re.search(r"(?<!\w)" + re.escape(str(k).lower()) + r"(?!\w)", t))
        if hits:
            puntuados.append((hits, p))
    return [p for _, p in sorted(puntuados, key=lambda x: -x[0])]


def publicas(fuentes: list, edicion: str = "es") -> list[dict]:
    """Fuentes que se muestran al lector: solo las de organismos oficiales, con el nombre del organismo.
    Las de prensa quedan fuera (son confidenciales). Sin duplicar la misma URL."""
    out, vistas = [], set()
    for f in fuentes or []:
        url = str(f.get("url", "")) if isinstance(f, dict) else ""
        o = oficial(url)
        if not o or url in vistas:
            continue
        vistas.add(url)
        out.append({"medio": o["nombre_en"] if edicion == "en" else o["nombre"],
                    "titulo": f.get("titulo") or url, "url": url})
    return out
