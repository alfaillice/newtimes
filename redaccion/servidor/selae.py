#!/usr/bin/env python3
"""Resultados de Loterías y Apuestas del Estado para la sección Loterías (/seccion/loterias/).

La web de SELAE no responde a nuestro servidor ni deja mostrarse en un marco, así que (por decisión de
Jose, 13/12/2026) los números, extras, botes y premios se toman de las páginas públicas de cada juego en
combinacionganadora.com, que los copia de SELAE. Su robots.txt permite esas páginas (/euromillones/, …);
no se tocan las rutas que veta (resultados, comprobar, data…).

Lo llama deploy/actualizar.sh tras cada construcción (cada 5 minutos). Solo descarga un juego cuando
falta el resultado de su último sorteo o, durante las 36 horas siguientes al sorteo, como mucho una vez
por hora para completar la tabla de premios. Cada resultado se valida (cuántos números y en qué rango)
antes de guardarse; si algo no cuadra o la web no responde, se mantiene el último resultado bueno.
No usa la API de Claude.

Uso: python3 redaccion/servidor/selae.py --salida /srv/newtimes/public [--archivo EMIL=prueba.html ...]
"""
from __future__ import annotations

import argparse
import html as html_mod
import json
import re
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import loterias_historico as historico

BASE = "https://www.combinacionganadora.com/"
CACHE = Path("/srv/newtimes/.selae.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; NewTimesBot/1.0; +https://newtimes.news/como-trabajamos/)"}
TZ = ZoneInfo("Europe/Madrid")
RAIZ = Path(__file__).resolve().parents[2]

# id -> página del juego y reglas para validar el resultado. «tipo»: bolas (combinación y extras),
# decimos (Lotería Nacional y del Niño) o partidos (Quiniela y Quinigol). «cada»: minutos entre
# descargas para los juegos sin días fijos de sorteo en config/loterias.yaml.
JUEGOS = {
    "EMIL": {"pagina": "euromillones", "tipo": "bolas", "n": 5, "max": 50, "extras": {"Estrellas": (2, 1, 12)}},
    "LAPR": {"pagina": "primitiva", "tipo": "bolas", "n": 6, "max": 49,
             "extras": {"Complementario": (1, 1, 49), "Reintegro": (1, 0, 9)}},
    "BONO": {"pagina": "bonoloto", "tipo": "bolas", "n": 6, "max": 49,
             "extras": {"Complementario": (1, 1, 49), "Reintegro": (1, 0, 9)}},
    "ELGR": {"pagina": "elgordo", "tipo": "bolas", "n": 5, "max": 54, "extras": {"Clave": (1, 0, 9)}},
    "EDMS": {"pagina": "eurodreams", "tipo": "bolas", "n": 6, "max": 40, "extras": {"Sueño": (1, 1, 5)}},
    "LOTU": {"pagina": "lototurf", "tipo": "bolas", "n": 6, "max": 31,
             "extras": {"Caballos": (1, 1, 12), "Reintegro": (1, 0, 9)}},
    "QUPL": {"pagina": "quintupleplus", "tipo": "bolas", "n": 5, "max": 20, "repetidos": True,
             "extras": {"Plus": (1, 1, 20)}},
    "LNAC": {"pagina": "loteria-nacional", "tipo": "decimos"},
    "NINO": {"pagina": "loteria-nino", "tipo": "decimos", "cada": 720},
    "LAQU": {"pagina": "quiniela", "tipo": "partidos", "partidos": 15, "cada": 60},
    "QGOL": {"pagina": "quinigol", "tipo": "partidos", "partidos": 6, "cada": 60},
}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def _limpio(h: str) -> str:
    h = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", "", h, flags=re.S | re.I)
    return re.sub(r"\s+", " ", h)


def _texto(fragmento: str) -> str:
    return html_mod.unescape(re.sub(r"<[^>]+>", " ", fragmento)).replace("\xa0", " ").strip()


def _euros(t: str):
    t = _texto(t).replace("€", "").replace(" ", "")
    if not re.fullmatch(r"[\d.]+(,\d+)?", t):
        return None
    return float(t.replace(".", "").replace(",", "."))


def _entero(t: str):
    t = _texto(t).replace(".", "")
    return int(t) if t.isdigit() else None


def leer(h: str, id_juego: str) -> dict | None:
    """Saca de la página de un juego su último resultado. None si aún no hay resultado o no se entiende."""
    reglas = JUEGOS[id_juego]
    h = _limpio(h)
    i = h.find("data-gameNumbers")
    if i < 0:
        return None
    fin = h.find("data-playArea", i)
    bloque = h[i:fin if fin > 0 else i + 20000]
    m = re.search(r"/comprobar/(\d{4}-\d\d-\d\d)/", h)
    if m:
        fecha = m.group(1)
    else:  # Quiniela y Quinigol: «Domingo, 13 diciembre 2026» encima de los partidos
        m = re.search(r"(\d{1,2}) (" + "|".join(MESES) + r") (\d{4})", _texto(h[max(0, i - 3000):i])[-400:])
        if not m:
            return None
        fecha = f"{m.group(3)}-{MESES.index(m.group(2)) + 1:02d}-{int(m.group(1)):02d}"
    r: dict = {"id": id_juego, "fecha": fecha, "combinacion": [], "extras": [], "destacados": []}
    if reglas["tipo"] == "partidos":
        r["partidos"] = _partidos(bloque)
        if any(not p["final"] for p in r["partidos"]):
            r["provisional"] = True

    ul = re.search(r'<ul class="numbers[^"]*"[^>]*>(.*?)</ul>', bloque)
    if ul:
        extras: dict = {}
        for li in re.findall(r"<li[^>]*>(.*?)</li>", ul.group(1)):
            titulo = re.search(r'title="([^"]+)"', li)
            valor = _texto(re.sub(r"<span.*?</span>", "", li))
            if not valor.isdigit():
                return None  # «?»: el sorteo de hoy aún no tiene resultado
            if titulo:
                extras.setdefault(html_mod.unescape(titulo.group(1)), []).append(int(valor))
            else:
                r["combinacion"].append(int(valor))
        r["extras"] = [{"etiqueta": k, "valores": v} for k, v in extras.items()]

    for dl in re.findall(r'<dl class="numbers[^"]*"[^>]*>(.*?)</dl>', bloque):
        dt = re.search(r"<dt[^>]*>(.*?)</dt>", dl)
        dd = re.search(r"<dd[^>]*>(.*)</dd>", dl)
        if not dt or not dd:
            continue
        lis = re.findall(r"<li[^>]*>(.*?)</li>", dd.group(1))
        valor = " · ".join(_texto(x) for x in lis) if lis else _texto(dd.group(1))
        if valor and "?" not in valor:
            r["destacados"].append({"etiqueta": _texto(dt.group(1)), "valor": valor})

    tabla = re.search(r'<table class="escrutinioTable">(.*?)</table>', h)
    premios = []
    if tabla:
        cab = [_texto(x) for x in re.findall(r"<th[^>]*>(.*?)</th>", tabla.group(1))]
        col_acert = cab.index("Acertantes") if "Acertantes" in cab else None
        for fila in re.findall(r"<tr>(.*?)</tr>", tabla.group(1)):
            celdas = re.findall(r"<td[^>]*>(.*?)</td>", fila)
            if len(celdas) != len(cab) or not celdas:
                continue
            premios.append({"categoria": _texto(celdas[0]),
                            "acertantes": _entero(celdas[col_acert]) if col_acert is not None else None,
                            "premio": _euros(celdas[-1])})
    if any(p["premio"] is not None for p in premios):
        r["premios"] = premios

    juego = h.find("data-playArea")
    if juego > 0:
        b = re.search(r'class="jackpot[^"]*"[^>]*>.*?hide-for-small-only">([\d.]+)<', h[juego:juego + 3000])
        if b:
            r["bote"] = int(b.group(1).replace(".", ""))
    return r if valido(r) else None


def _partidos(bloque: str) -> list[dict]:
    """Filas de la Quiniela o el Quinigol: equipos, marcador, si ha terminado y signo (o goles) acertado."""
    filas = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", bloque):
        num = re.search(r"data-match-num[^>]*>(.*?)</td>", tr)
        m1 = re.search(r"<span data-m1[^>]*>(.*?)</span>", tr)
        m2 = re.search(r"<span data-m2[^>]*>(.*?)</span>", tr)
        if not (num and m1 and m2):
            continue
        r1 = re.search(r"<span data-r1>(.*?)</span>", tr)
        r2 = re.search(r"<span data-r2>(.*?)</span>", tr)
        minuto = re.search(r"data-min>(.*?)</div>", tr)
        signos = [_texto(x) for x in re.findall(r'<span class="[^"]*is-active[^"]*"[^>]*>(.*?)</span>', tr)]
        marcador = f"{_texto(r1.group(1))}-{_texto(r2.group(1)).lstrip('-')}" if r1 and r2 else ""
        estado = _texto(minuto.group(1)) if minuto else ""
        filas.append({"n": _texto(num.group(1)), "local": _texto(m1.group(1)), "visitante": _texto(m2.group(1)),
                      "marcador": marcador if re.fullmatch(r"\d+-\d+", marcador) else "",
                      "final": estado.startswith("Fin"), "estado": estado, "signo": "-".join(signos)})
    return filas


def valido(r: dict) -> bool:
    reglas = JUEGOS[r["id"]]
    try:
        date.fromisoformat(r["fecha"])
    except ValueError:
        return False
    if reglas["tipo"] == "decimos":
        primero = next((d["valor"] for d in r["destacados"] if d["etiqueta"].lower().startswith("primer")), "")
        return bool(re.fullmatch(r"\d{2}\.?\d{3}", primero))
    if reglas["tipo"] == "partidos":
        p = r.get("partidos") or []
        return len(p) == reglas["partidos"] and all(x["signo"] for x in p if x["final"]) and any(x["final"] for x in p)
    c = r["combinacion"]
    if len(c) != reglas["n"] or (not reglas.get("repetidos") and len(set(c)) != len(c)) \
            or not all(1 <= x <= reglas["max"] for x in c):
        return False
    ex = {e["etiqueta"]: e["valores"] for e in r["extras"]}
    for nombre, (cuantos, mn, mx) in reglas["extras"].items():
        v = ex.get(nombre)
        if not v or len(v) != cuantos or not all(mn <= x <= mx for x in v):
            return False
    return True


def ultimo_sorteo(dias: dict, ahora: datetime) -> date | None:
    """Igual que ultimoSorteo() de static/js/loterias.js: último día con sorteo cuya hora ya pasó."""
    for i in range(9):
        f = ahora.date() - timedelta(days=i)
        hora = dias.get(f.isoformat(), dias.get(str((f.isoweekday()) % 7)))
        if not hora:
            continue
        hh, mm = map(int, hora.split(":"))
        if i > 0 or ahora.hour * 60 + ahora.minute >= hh * 60 + mm:
            return f
    return None


def toca(id_juego: str, guardado: dict | None, dias: dict, ahora: datetime, revisado: float) -> bool:
    if not dias:  # sin días fijos (Quiniela, Quinigol, Niño): cada cierto tiempo
        return time.time() - revisado > JUEGOS[id_juego].get("cada", 60) * 60
    esperado = ultimo_sorteo(dias, ahora)
    if guardado is None or (esperado and guardado["fecha"] < esperado.isoformat()):
        return time.time() - revisado > 600  # falta el resultado: como mucho cada 10 minutos
    sorteo = datetime.fromisoformat(guardado["fecha"]).replace(tzinfo=TZ)
    if ahora - sorteo < timedelta(hours=36):
        return time.time() - revisado > 3600  # completar premios y bote
    return False


def _config() -> list[dict]:
    import yaml
    return yaml.safe_load((RAIZ / "config" / "loterias.yaml").read_text(encoding="utf-8"))["selae"]


def _dias() -> dict:
    return {j["id"]: {**{str(k): v for k, v in (j.get("dias") or {}).items()}, **(j.get("excepciones") or {})} for j in _config()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    ap.add_argument("--archivo", action="append", default=[], help="ID=fichero.html para probar sin red")
    ap.add_argument("--cache", default=str(CACHE))
    ap.add_argument("--historico", default=str(historico.DIR))
    a = ap.parse_args()
    destino = Path(a.salida) / "loterias" / "selae.json"
    if not destino.parent.exists():
        return 0
    cache = Path(a.cache)
    datos = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    juegos: dict = datos.get("juegos_por_id", {})
    revisado: dict = datos.get("revisado", {})
    archivos = dict(x.split("=", 1) for x in a.archivo)
    ahora = datetime.now(TZ)
    dias = _dias()
    cambio = False
    for id_juego, reglas in JUEGOS.items():
        if archivos:
            if id_juego not in archivos:
                continue
        elif not toca(id_juego, juegos.get(id_juego), dias.get(id_juego, {}), ahora, revisado.get(id_juego, 0)):
            continue
        revisado[id_juego] = time.time()
        cambio = True
        try:
            if archivos:
                pagina = Path(archivos[id_juego]).read_text(encoding="utf-8")
            else:
                url = BASE + reglas["pagina"] + "/"
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as resp:
                    pagina = resp.read(3_000_000).decode("utf-8", "replace")
                time.sleep(2)
            r = leer(pagina, id_juego)
        except Exception as e:  # noqa: BLE001  la web sigue con el último resultado bueno
            print(f"selae: {id_juego}: {e}", file=sys.stderr)
            continue
        viejo = juegos.get(id_juego)
        if r and (viejo is None or r["fecha"] > viejo["fecha"]
                  or (r["fecha"] == viejo["fecha"] and (viejo.get("provisional") or not r.get("provisional")))):
            if viejo and viejo["fecha"] == r["fecha"]:
                r.setdefault("premios", viejo.get("premios"))  # nunca perder una tabla ya completa
                r.setdefault("bote", viejo.get("bote"))
            juegos[id_juego] = {k: v for k, v in r.items() if v not in (None, [], "")}
    if cambio:
        cache.write_text(json.dumps({"juegos_por_id": juegos, "revisado": revisado}, ensure_ascii=False),
                         encoding="utf-8")
    salida = {"actualizado": ahora.isoformat(timespec="minutes"),
              "juegos": [juegos[k] for k in JUEGOS if k in juegos]}
    destino.write_text(json.dumps(salida, ensure_ascii=False), encoding="utf-8")
    # Buscador de sorteos anteriores: cada resultado definitivo queda guardado por fecha
    nombres = {j["id"]: j["nombre"] for j in _config()}
    for id_juego, r in juegos.items():
        if not r.get("provisional"):
            historico.guardar(Path(a.historico), id_juego, nombres.get(id_juego, id_juego), r["fecha"], r)
    historico.publicar(Path(a.historico), Path(a.salida))
    return 0


if __name__ == "__main__":
    sys.exit(main())
