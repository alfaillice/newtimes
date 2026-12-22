#!/usr/bin/env python3
"""Resultados de la Lotería de Navidad para el comprobador de /loteria-de-navidad/.

Lo llama deploy/actualizar.sh cada 5 minutos, después de construir la web. No usa la API de Claude.
- Fuera del día del sorteo (y de los 3 días siguientes, si la lista no está completa) no descarga nada:
  solo vuelve a poner en la web los resultados guardados en /srv/newtimes/.loteria-resultados.json.
- El día del sorteo, desde las 8:30, descarga los resultados de Loterías y Apuestas del Estado (SELAE),
  como mucho una vez cada 4 minutos, y los mezcla con los de config/loteria_navidad.yaml.
- Nunca borra datos: un resultado nuevo solo sustituye al guardado si tiene al menos lo mismo.

El lector es tolerante con la forma del JSON de SELAE (no está documentado): busca números de cinco cifras
junto a claves que nombran el premio (primer, segundo, tercer, cuarto, quinto, pedrea o «cinco cifras»)
y comprueba al final que las cuentas cuadran (1 primero, 1 segundo, 1 tercero, 2 cuartos, 8 quintos, 1.794 pedreas).

Uso: python3 redaccion/servidor/loteria.py --salida /srv/newtimes/public [--forzar] [--archivo prueba.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

RAIZ = Path(__file__).resolve().parents[2]
TZ = ZoneInfo("Europe/Madrid")
CONFIG = RAIZ / "config" / "loteria_navidad.yaml"
CACHE = Path("/srv/newtimes/.loteria-resultados.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; NewTimesBot/1.0; +https://newtimes.news/como-trabajamos/)",
      "Accept": "application/json, text/plain, */*"}
ESPERADOS = {"cuartos": 2, "quintos": 8, "pedrea": 1794}
CINCO = re.compile(r"^\d{5}$")


def log(*a):
    print(datetime.now(TZ).strftime("%H:%M:%S"), "loteria:", *a, flush=True)


def urls_selae(fecha: date) -> list[str]:
    d = fecha.strftime("%Y%m%d")
    return [f"https://www.loteriasyapuestas.es/servicios/buscadorSorteos?game_id=LNAC&celebrados=true"
            f"&fechaInicioInclusiva={d}&fechaFinInclusiva={d}"]


# SELAE responde 403 a nuestro servidor; la página pública de combinacionganadora.com (fuente elegida
# por Jose para la sección Loterías) da los premios mayores en cuanto salen del bombo.
URL_CG = "https://www.combinacionganadora.com/loteria-navidad/"


def descargar(url: str) -> object:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        cuerpo = r.read(20_000_000)
    return cuerpo.decode("utf-8", "replace") if url == URL_CG else json.loads(cuerpo)


def leer_html(h: str) -> dict:
    """Premios de la página de combinacionganadora.com: bloques <dl class="numbers plain"> con su título
    («Primer premio», «Cuartos premios», «Quintos premios»…) y los números («46.081»); «?????» = aún no ha salido."""
    h = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S | re.I)
    datos: dict = {}
    for dl in re.findall(r'<dl class="numbers plain"[^>]*>(.*?)</dl>', h, flags=re.S):
        dt = re.search(r"<dt[^>]*>(.*?)</dt>", dl, flags=re.S)
        dd = re.search(r"<dd[^>]*>(.*)</dd>", dl, flags=re.S)
        if not dt or not dd:
            continue
        nums = [re.sub(r"\D", "", x) for x in re.findall(r"\d{2}\.?\d{3}", re.sub(r"<[^>]+>", " ", dd.group(1)))]
        if nums:
            datos.setdefault(re.sub(r"<[^>]+>|\s+", " ", dt.group(1)).strip(), []).extend(nums)
    return leer(datos)


def _numero(v, enteros: bool = False) -> str:
    """El número de cinco cifras de un nodo: texto, o diccionario con decimo/numero/combinacion.
    Un entero solo cuenta bajo esas claves: un importe suelto (6000) no es un número premiado."""
    if enteros and isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 99999:
        return f"{v:05d}"
    if isinstance(v, str) and CINCO.match(v.strip()):
        return v.strip()
    if isinstance(v, dict):
        for k in ("decimo", "numero", "number", "combinacion", "num"):
            if k in v:
                n = _numero(v[k], enteros=True)
                if n:
                    return n
    return ""


def _categoria(clave: str) -> str | None:
    c = clave.lower()
    if "aprox" in c or "centena" in c or "terminac" in c or "reintegro" in c or "cifras" in c and "cinco" not in c:
        return None
    if "primer" in c or c in ("gordo", "premio1"):
        return "primero"
    if "segund" in c:
        return "segundo"
    if "tercer" in c:
        return "tercero"
    if "cuart" in c:
        return "cuartos"
    if "quint" in c:
        return "quintos"
    if "pedrea" in c or "cinco" in c:
        return "pedrea"
    return None


def leer(datos: object) -> dict:
    """Recorre el JSON y reparte los números por premio según la clave bajo la que aparecen."""
    res = {"primero": "", "segundo": "", "tercero": "", "cuartos": [], "quintos": [], "pedrea": []}

    def poner(cat: str, n: str):
        if not n:
            return
        if cat in ("primero", "segundo", "tercero"):
            res[cat] = res[cat] or n
        elif n not in res[cat]:
            res[cat].append(n)

    def recorrer(nodo, cat=None):
        if isinstance(nodo, dict):
            n = _numero(nodo) if cat else ""
            if n:
                poner(cat, n)
            for k, v in nodo.items():
                nueva = _categoria(k) if isinstance(k, str) else None
                recorrer(v, nueva or (cat if k not in ("decimo", "numero") else None))
        elif isinstance(nodo, list):
            for x in nodo:
                recorrer(x, cat)
        elif cat:
            poner(cat, _numero(nodo))

    recorrer(datos)
    # Un número mayor no cuenta además como pedrea
    mayores = {res["primero"], res["segundo"], res["tercero"], *res["cuartos"], *res["quintos"]}
    res["pedrea"] = sorted(n for n in res["pedrea"] if n not in mayores)
    res["cuartos"] = res["cuartos"][:2]
    res["quintos"] = res["quintos"][:8]
    return res


def tamano(r: dict) -> int:
    return sum(bool(r.get(k)) for k in ("primero", "segundo", "tercero")) + sum(len(r.get(k) or []) for k in ESPERADOS)


def completo(r: dict) -> bool:
    return (all(r.get(k) for k in ("primero", "segundo", "tercero"))
            and all(len(r.get(k) or []) == n for k, n in ESPERADOS.items()))


def mezclar(base: dict, nuevo: dict) -> dict:
    """Se queda con el conjunto más completo, campo a campo; nunca pierde datos."""
    out = dict(base)
    for k in ("primero", "segundo", "tercero"):
        out[k] = base.get(k) or nuevo.get(k) or ""
    for k in ESPERADOS:
        a, b = base.get(k) or [], nuevo.get(k) or []
        out[k] = sorted(set(a) | set(b)) if k == "pedrea" else (a if len(a) >= len(b) else b)
    return out


def toca_descargar(cfg: dict, ahora: datetime, guardado: dict, forzar: bool) -> bool:
    if forzar:
        return True
    sorteo = date.fromisoformat(str(cfg["fecha"]))
    hoy = ahora.date()
    if hoy == sorteo:
        return ahora.time() >= datetime.strptime(cfg.get("hora_inicio", "08:30"), "%H:%M").time()
    return sorteo < hoy <= sorteo + timedelta(days=3) and not completo(guardado)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True, help="carpeta pública de la web (la que construye build.py)")
    ap.add_argument("--forzar", action="store_true", help="descarga aunque no sea el día del sorteo")
    ap.add_argument("--archivo", help="lee un JSON local en vez de descargar (pruebas)")
    ap.add_argument("--cache", default=str(CACHE))
    a = ap.parse_args()

    destino = Path(a.salida) / "loteria-de-navidad" / "resultados.json"
    if not destino.exists():
        return 0
    publicado = json.loads(destino.read_text(encoding="utf-8"))
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    cache = Path(a.cache)
    guardado = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    if guardado.get("anio") != cfg["anio"]:
        guardado = {}
    res = mezclar(publicado.get("resultados") or {}, guardado.get("resultados") or {})

    ahora = datetime.now(TZ)
    reciente = cache.exists() and time.time() - cache.stat().st_mtime < 240
    if a.archivo or (toca_descargar(cfg, ahora, res, a.forzar) and not reciente and not completo(res)):
        fuentes = [a.archivo] if a.archivo else [URL_CG, *urls_selae(date.fromisoformat(str(cfg["fecha"])))]
        for url in fuentes:
            try:
                if a.archivo:
                    texto = Path(url).read_text(encoding="utf-8")
                    datos = texto if url.endswith(".html") else json.loads(texto)
                else:
                    datos = descargar(url)
            except Exception as e:  # la web sigue con lo que tenga; se reintenta en 5 minutos
                log(f"no se pudo leer {url}: {e}")
                continue
            leido = leer_html(datos) if isinstance(datos, str) else leer(datos)
            log(f"leídos {tamano(leido)} números de {url}")
            res = mezclar(res, leido)
        guardado = {"anio": cfg["anio"], "resultados": res}
        res["actualizado"] = ahora.isoformat(timespec="minutes")
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(guardado, ensure_ascii=False), encoding="utf-8")

    res["completo"] = completo(res) or bool((publicado.get("resultados") or {}).get("completo"))
    res.setdefault("actualizado", (guardado.get("resultados") or {}).get("actualizado", ""))
    if tamano(res) > tamano(publicado.get("resultados") or {}) or res["completo"] != (publicado.get("resultados") or {}).get("completo"):
        publicado["resultados"] = res
        destino.write_text(json.dumps(publicado, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log(f"resultados en la web: {tamano(res)} números" + (" (lista completa)" if res["completo"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
