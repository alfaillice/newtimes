"""Revisión editorial humana de NewTimes.news (config/revision.yaml).

Un solo criterio para todo el sistema:
- build.py no publica una noticia «retener» pendiente y la saca de la web si se rechaza;
- el redactor del servidor anota el resultado en el front matter al escribir la noticia;
- el panel de supervisión muestra la cola (pestaña «Revisión») y graba la decisión.

El estado se guarda en el front matter de la noticia:

    revision:
      nivel: retener | revisar
      estado: pendiente | aprobada | rechazada
      motivos: [menores, suicidio, ...]
      revisor: jose            # al decidir
      revisado: 2026-12-17T10:02:00+01:00

Si una noticia nueva (fecha >= desde) no lleva `revision` pero casa con una regla, se trata como
pendiente igualmente: así da igual quién la escriba (redactor del servidor, jefe de redacción o un agente).
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent
NIVELES = ("retener", "revisar")
ESTADOS = ("pendiente", "aprobada", "rechazada")


def configuracion(raiz: str = str(RAIZ)) -> dict:
    ruta = Path(raiz) / "config/revision.yaml"
    if not ruta.exists():
        return {"activa": False, "reglas": []}
    return _cargar(str(ruta), ruta.stat().st_mtime)   # se relee si el archivo cambia (el panel vive días)


@lru_cache(maxsize=8)
def _cargar(ruta_txt: str, _mtime: float) -> dict:
    ruta = Path(ruta_txt)
    cfg = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    reglas = []
    for r in cfg.get("reglas") or []:
        if r.get("nivel") not in NIVELES:
            raise ValueError(f"config/revision.yaml: regla {r.get('id')} con nivel no válido")
        reglas.append({**r, "re": re.compile(r["patron"], re.IGNORECASE | re.DOTALL)})
    cfg["reglas"] = reglas
    desde = cfg.get("desde")
    cfg["desde"] = desde if isinstance(desde, date) else date.fromisoformat(str(desde or "2100-01-01"))
    return cfg


def clasificar(meta: dict, cuerpo: str, raiz: str = str(RAIZ)) -> dict | None:
    """Devuelve {'nivel', 'motivos'} si la noticia necesita revisión humana, o None."""
    cfg = configuracion(raiz)
    if not cfg.get("activa") or meta.get("propio") is True:
        return None
    seccion = str(meta.get("seccion") or "")
    if seccion in (cfg.get("excluir_secciones") or []):
        return None
    texto = f"{meta.get('titulo', '')}\n{meta.get('entradilla', '')}\n{cuerpo or ''}"
    casadas = [r for r in cfg["reglas"]
               if not (r.get("secciones") and seccion not in r["secciones"]) and r["re"].search(texto)]
    if not casadas:
        return None
    nivel = "retener" if any(r["nivel"] == "retener" for r in casadas) else "revisar"
    return {"nivel": nivel, "motivos": [r["id"] for r in casadas]}


def _fecha(meta: dict) -> datetime | None:
    f = meta.get("fecha")
    if isinstance(f, str):
        try:
            f = datetime.fromisoformat(f)
        except ValueError:
            return None
    return f if isinstance(f, datetime) else None


def estado(meta: dict, cuerpo: str, raiz: str = str(RAIZ)) -> dict | None:
    """Estado efectivo de revisión: el anotado en el front matter o, si no hay, el que dan las reglas
    (para noticias con fecha >= desde). None si la noticia no necesita revisión."""
    anotado = meta.get("revision")
    if isinstance(anotado, dict) and anotado.get("estado") in ESTADOS:
        nivel = anotado.get("nivel") if anotado.get("nivel") in NIVELES else "retener"
        return {**anotado, "nivel": nivel}
    cfg = configuracion(raiz)
    f = _fecha(meta)
    if not cfg.get("activa") or not f or f.date() < cfg["desde"]:
        return None
    c = clasificar(meta, cuerpo, raiz)
    return {**c, "estado": "pendiente"} if c else None


def publicable(meta: dict, cuerpo: str, raiz: str = str(RAIZ)) -> tuple[bool, str]:
    """(se puede publicar, motivo si no)."""
    st = estado(meta, cuerpo, raiz)
    if not st:
        return True, ""
    if st["estado"] == "rechazada":
        return False, "rechazada en la revisión editorial"
    if st["estado"] == "pendiente" and st["nivel"] == "retener":
        return False, "retenida hasta su revisión editorial (" + ", ".join(st.get("motivos") or []) + ")"
    return True, ""


def caducada(meta: dict, ahora: datetime, raiz: str = str(RAIZ)) -> bool:
    f = _fecha(meta)
    horas = configuracion(raiz).get("caduca_horas") or 24
    return bool(f and f.tzinfo and ahora - f > timedelta(hours=horas))


def anotar(meta: dict, cuerpo: str, raiz: str = str(RAIZ)) -> dict:
    """Para el redactor: añade 'revision' al front matter si hace falta (no toca una ya decidida)."""
    if isinstance(meta.get("revision"), dict):
        return meta
    c = clasificar(meta, cuerpo, raiz)
    if c:
        meta["revision"] = {"nivel": c["nivel"], "estado": "pendiente", "motivos": c["motivos"]}
    return meta


def motivo_legible(regla_id: str, raiz: str = str(RAIZ)) -> str:
    for r in configuracion(raiz)["reglas"]:
        if r["id"] == regla_id:
            return r.get("motivo") or regla_id
    return regla_id
