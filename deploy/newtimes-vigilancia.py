#!/usr/bin/env python3
"""Comprueba frescura local, portada y RSS reales; no confunde HTTP 200 con publicar."""
import email.utils
import json
import os
import subprocess
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo
import yaml

TZ = ZoneInfo("Europe/Madrid")
ROOT = Path("/srv/newtimes/redactor/content")
STATE = Path("/var/lib/newtimes-vigilancia/estado.json")
MARCA_LOCAL = Path("/srv/newtimes/.editorial-local")
SERVICIOS = {"es": "newtimes-redactor.service", "en": "newtimes-redactor-en.service", "web": "newtimes-actualizar.service"}
AUTORES = (*SERVICIOS.values(), "newtimes-recuperacion-es.service", "newtimes-encargos.service",
           "newtimes-ampliar.service", "newtimes-editor-multimedia.service", "newtimes-curiosidades.service",
           "newtimes-vinetas.service", "newtimes-shorts.service")
EXCLUIR = {"curiosidades", "curiosities", "loterias", "lotteries"}
HOST = "https://newtimes.news"


def normal(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto or "").lower()) if not unicodedata.combining(c))


def activo(unidad):
    r = subprocess.run(["/usr/bin/systemctl", "show", unidad, "-p", "ActiveState", "--value"],
                       capture_output=True, text=True, timeout=10)
    # Si no puede comprobarse, no se arranca otro escritor.
    return r.returncode != 0 or r.stdout.strip() in {"active", "activating", "reloading", "deactivating"}


def lanzar(clave, anterior, ahora):
    # La reparación automática solo cuando el diario local ya fue activado
    # y el actualizador seguro está instalado y validado en ese corte.
    if os.environ.get("NEWTIMES_VIGILANCIA_RECUPERAR") != "1":
        return False
    try:
        if MARCA_LOCAL.read_text().strip() != "/srv/newtimes/editorial.git":
            return False
    except OSError:
        return False
    ultimo = anterior.get(clave)
    if ultimo and ahora - datetime.fromisoformat(ultimo) < timedelta(minutes=60):
        return False
    if activo(SERVICIOS[clave]):
        return False
    if clave != "web" and any(activo(u) for u in AUTORES if u != SERVICIOS[clave]):
        return False
    r = subprocess.run(["/usr/bin/systemctl", "start", "--no-block", SERVICIOS[clave]],
                       capture_output=True, text=True, timeout=15)
    if r.returncode == 0:
        anterior[clave] = ahora.isoformat()
        return True
    return False


def reciente(ed, ahora):
    noticias = []
    for dia in (ahora.date(), (ahora - timedelta(days=1)).date()):
        for p in (ROOT / ed / dia.strftime("%Y/%m/%d")).glob("*.md"):
            try:
                marca = p.read_text(encoding="utf-8").split("\n---", 1)[0][3:]
                m = yaml.safe_load(marca)
                if normal(m.get("seccion")) in EXCLUIR or m.get("borrador") or m.get("draft"):
                    continue
                f = datetime.fromisoformat(str(m["fecha"]))
                if f.tzinfo and f <= ahora:
                    f = f.astimezone(TZ)
                    prefijo = "/en" if ed == "en" else ""
                    ruta = f"{prefijo}/{f:%Y/%m/%d}/{p.stem}/"
                    noticias.append((f, ruta))
            except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError):
                continue
    return max(noticias, default=None)


def ruta_publica(url):
    try:
        p = urllib.parse.urlsplit(urllib.parse.urljoin(HOST + "/", url))
        if p.scheme != "https" or p.hostname != "newtimes.news" or p.username or p.password or p.port not in (443, None):
            return None
        return p.path.rstrip("/") + "/"
    except (ValueError, TypeError):
        return None


class Enlaces(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rutas = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            ruta = ruta_publica(dict(attrs).get("href", ""))
            if ruta:
                self.rutas.add(ruta)


class RedirPublica(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not ruta_publica(newurl):
            raise OSError("redirección fuera de NewTimes")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def descargar(ruta):
    req = urllib.request.Request(HOST + ruta, headers={"User-Agent": "NewTimesBot/1.0", "Cache-Control": "no-cache"})
    with urllib.request.build_opener(RedirPublica()).open(req, timeout=8) as r:
        if r.status != 200:
            raise OSError(f"HTTP {r.status}")
        cuerpo = r.read(4_000_001)
        if len(cuerpo) > 4_000_000:
            raise ValueError("respuesta demasiado grande")
        return cuerpo


def comprobar_publica(ed, ahora, local):
    portada = "/en/" if ed == "en" else "/"
    parser = Enlaces()
    parser.feed(descargar(portada).decode("utf-8", "replace"))
    rss = ET.fromstring(descargar(portada + "rss.xml"))
    if rss.tag != "rss" or rss.find("channel") is None:
        raise ValueError("RSS inválido")
    items = {}
    for it in rss.findall("./channel/item"):
        try:
            if normal(it.findtext("category", "")) in EXCLUIR:
                continue
            url = ruta_publica(it.findtext("link", ""))
            fecha = email.utils.parsedate_to_datetime(it.findtext("pubDate", ""))
            if url and fecha.tzinfo and fecha <= ahora:
                items[url] = fecha
        except (ValueError, TypeError, OverflowError):
            continue
    publico = max(items.values(), default=None)
    edad = (ahora - publico).total_seconds() / 60 if publico else None
    local_visible = bool(local and local[1] in items and local[1] in parser.rutas)
    local_mas_nueva = bool(local and (not publico or local[0] > publico))
    publica_mas_nueva = bool(publico and (not local or publico > local[0]))
    # Un HTTP 200 es insuficiente. Se exige el artículo más reciente de la
    # edición en el RSS y que la portada contenga una noticia reciente.
    frescas = {url for url, fecha in items.items() if ahora - fecha <= timedelta(minutes=90)}
    portada_fresca = bool(frescas & parser.rutas)
    return {"ultima_publica": publico.isoformat() if publico else None,
            "silencio_publico_min": edad, "ultima_local_visible": local_visible,
            "local_mas_nueva": local_mas_nueva, "publica_mas_nueva": publica_mas_nueva,
            "portada_fresca": portada_fresca,
            "publicacion_verificada": bool(edad is not None and edad <= 90 and portada_fresca
                and local_visible and not publica_mas_nueva and not local_mas_nueva)}


def comprobar():
    ahora = datetime.now(TZ)
    try:
        viejo = json.loads(STATE.read_text())
    except (OSError, ValueError):
        viejo = {}
    lanzados = viejo.get("lanzados") or {}
    datos = {"generado": ahora.isoformat(), "lanzados": lanzados, "ediciones": {}}
    pendientes = []
    reparar_web = False
    for ed in ("es", "en"):
        local = reciente(ed, ahora)
        edad_local = (ahora-local[0]).total_seconds()/60 if local else None
        resultado = {"ultima_local": local[0].isoformat() if local else None, "silencio_local_min": edad_local}
        try:
            resultado.update(comprobar_publica(ed, ahora, local))
            if not resultado["publicacion_verificada"]:
                if resultado["publica_mas_nueva"]:
                    resultado["bloqueo"] = "La publicación pública es más reciente que el clon; comprobar otros escritores"
                elif resultado["local_mas_nueva"] or (local and edad_local is not None and edad_local <= 90 and
                     not resultado["ultima_local_visible"]) or (resultado["silencio_publico_min"] is not None and
                     resultado["silencio_publico_min"] <= 90 and not resultado["portada_fresca"]):
                    reparar_web = True
                elif edad_local is None or edad_local > 90:
                    pendientes.append(ed)
        except (OSError, ValueError, ET.ParseError) as e:
            resultado.update({"publicacion_verificada": False, "error": type(e).__name__})
            reparar_web = True
        datos["ediciones"][ed] = resultado
    if reparar_web:
        datos["reparar_web"] = lanzar("web", lanzados, ahora)
    elif pendientes:
        # Un solo escritor de recuperación en este ciclo.
        for ed in pendientes:
            if lanzar(ed, lanzados, ahora):
                datos["ediciones"][ed]["recuperacion"] = True
                break
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False))
    tmp.replace(STATE)
    print(json.dumps(datos, ensure_ascii=False))
    return all(r["publicacion_verificada"] for r in datos["ediciones"].values())


if __name__ == "__main__":
    raise SystemExit(0 if comprobar() else 1)
