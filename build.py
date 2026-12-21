#!/usr/bin/env python3
"""Generador estático de NewTimes.news.

Uso:
  python3 build.py            construye la web en public/
  python3 build.py --check    solo valida los artículos (sale con error si alguno falla)
  python3 build.py --out DIR  construye en otra carpeta

Cada noticia es un archivo Markdown en content/<edición>/AAAA/MM/DD/<slug>.md
con metadatos YAML al principio (ver redaccion/GUIA.md).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import os
import random
import re
from collections import Counter
import shutil
import sys
import time
import unicodedata
import urllib.request
from io import BytesIO
from urllib.parse import urljoin, urlparse
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.utils import format_datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
import control_medios as CM

RAIZ = Path(__file__).resolve().parent
# Límite de trabajo de red por construcción: el temporizador impone 600 segundos.
# Los módulos que importan build (shorts/tests) conservan sus propios límites.
_LIMITE_RED = None
_RESTANTES_RED = None


def timeout_imagen(maximo=20):
    global _RESTANTES_RED
    if _LIMITE_RED is None:
        return maximo
    resto = _LIMITE_RED - time.monotonic()
    if resto <= 1 or _RESTANTES_RED <= 0:
        raise TimeoutError("presupuesto de red de imágenes agotado: ilustración provisional")
    _RESTANTES_RED -= 1
    return min(maximo, resto)

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
# Rutas de cada edición (las de la española son las de siempre; cada edición puede
# traducirlas en config/site.yaml > ediciones > <código> > rutas)
# Banner fotográfico de cada sección de la portada (static/img/banners/<nombre>.jpg, con créditos en creditos.json).
BANNER_ES = {"espana": "espana", "internacional": "internacional", "economia": "economia", "sociedad": "sociedad",
             "ciencia-salud": "ciencia-salud", "tecnologia": "tecnologia", "cultura": "cultura", "deportes": "deportes", "curiosidades": "curiosidades"}
BANNER_EN = {"spain": "espana", "world": "internacional", "business": "economia", "society": "sociedad",
             "science-health": "ciencia-salud", "technology": "tecnologia", "culture": "cultura", "curiosities": "curiosidades"}
PORTADA_POR_SECCION = 12  # rejilla de cada sección en la portada: 3 columnas en escritorio, 1 en móvil
RUTAS_POR_DEFECTO = {"seccion": "seccion", "tema": "tema", "hemeroteca": "hemeroteca", "buscar": "buscar",
                     "directo": "directo", "equipo": "equipo"}
CAMPOS_OBLIGATORIOS = ["titulo", "entradilla", "seccion", "fecha", "fuentes"]
# Calidad para indexación y publicidad: una noticia con menos palabras que esto no se indexa
# (noindex, fuera de los sitemaps) y no lleva anuncios. Criterio de la política de
# AdSense sobre contenido de poco valor. Mismo umbral que el de la validación de noticias.
PALABRAS_MINIMAS_INDEXAR = 300
# Y al menos dos medios distintos admitidos (misma regla que el redactor): una noticia de una sola
# fuente no se indexa ni lleva anuncios, aunque sea larga. Son las noticias antiguas que aún no
# tenían segunda fuente.
FUENTES_MINIMAS_INDEXAR = 2
# Aportación propia (auditoría de contenido del 16/12/2026). Pasar los dos mínimos no basta: una noticia de
# agente se indexa solo si además aporta algo que no está en un solo medio: el apartado «Claves», al menos
# FUENTES_APORTACION medios distintos, PALABRAS_APORTACION palabras o una fuente oficial o científica (no una agencia). Las que no lo
# cumplen quedan con noindex, salen de portada, secciones y temas, y redactor.py --ampliar las rehace.
FUENTES_APORTACION = 3
PALABRAS_APORTACION = 450   # extensión que pide la guía: con ella hay contexto además del hecho
CLAVES_RE = re.compile(r"<h2[^>]*>\s*(?:Claves|Key points)\s*</h2>", re.I)
AGENCIAS = frozenset({"efe.com", "europapress.es", "reuters.com", "afp.com", "apnews.com"})
# Webs que reproducen teletipos de agencias. No están en la lista de redaccion/GUIA.md:
# hay que enlazar la nota original (efe.com, europapress.es, fuente oficial...). Solo avisa.
REPRODUCCIONES = ("infobae.com", "yahoo.com", "msn.com", "unitel.bo", "diariosigloxxi.com")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LICENCIAS = {
    "cc0": "CC0",
    "cc-by": "CC BY",
    "cc-by-sa": "CC BY-SA",
    "dominio-publico": "Dominio público",
    "pexels": "Licencia Pexels",
    "unsplash": "Licencia Unsplash",
    "uso-oficial": "Uso libre con atribución",
    "kit-de-prensa": "Material de prensa",
    "propia": "NewTimes.news",
    "video-oficial": "Imagen del vídeo oficial",
}
LICENSES_EN = {**LICENCIAS, "dominio-publico": "Public domain", "pexels": "Pexels licence",
               "unsplash": "Unsplash licence", "uso-oficial": "Free use with attribution",
               "kit-de-prensa": "Press material", "video-oficial": "Still from the official video"}
LICENCIAS_VALIDAS = set(LICENCIAS)
# Auditoría de licencias (16/12/2026, orden de Jose): solo se publica una imagen descargada de otra web si su
# licencia está acreditada (una de LICENCIAS, con autor). Las fotos de los medios fuente (og:image) y las URL
# pegadas sin autor ni licencia ya no se publican: se sustituyen por Commons o, si ya existe, por una viñeta propia de NewTimes.
LICENCIAS_ACREDITADAS = LICENCIAS_VALIDAS


def normalizar_video(v) -> dict | None:
    """'video' admite el identificador de YouTube o un bloque {id, autor, titulo}."""
    if not v:
        return None
    if not isinstance(v, dict):
        v = {"id": v}
    vid = str(v.get("id") or "").strip()
    if not VIDEO_RE.match(vid):
        raise ValueError(f"'video' debe llevar el identificador de YouTube de 11 caracteres, no '{vid}'")
    return {"id": vid, "autor": str(v.get("autor") or "").strip(), "titulo": str(v.get("titulo") or "").strip()}


SHORT_RE = re.compile(r"^[0-9]{8}-[a-z0-9-]+$")
# Los vídeos cortos (MP4, póster y subtítulos) viven fuera de Git, en el servidor; build.py los copia a /v/
VIDEOS_DIR = Path(os.environ.get("NEWTIMES_VIDEOS", "/srv/newtimes/videos"))


def normalizar_short(s) -> dict | None:
    if not s:
        return None
    if not isinstance(s, dict) or not SHORT_RE.match(str(s.get("archivo", ""))):
        raise ValueError("'short' necesita 'archivo' con el formato AAAAMMDD-slug (lo escribe redaccion/servidor/shorts.py)")
    return {"archivo": str(s["archivo"]), "duracion": float(s.get("duracion") or 0),
            "guion": str(s.get("guion") or ""), "creditos": [str(c) for c in s.get("creditos") or []],
            "medios": s.get("medios") or [],
             "audio": s.get("audio") or {}, "sha256_video": str(s.get("sha256_video") or ""),
            "generado": str(s.get("generado") or "")}


VIDEO_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")   # identificador de un vídeo de YouTube
AGENTE_CABECERA = {"User-Agent": "NewTimesBot/1.0 (+https://newtimes.news/como-trabajamos/; redaccion@newtimes.news)"}


# ---------------------------------------------------------------- utilidades

def slugify(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:80].strip("-")


def fecha_larga(d: datetime) -> str:
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def fecha_corta(d: datetime) -> str:
    return f"{d.day} {MESES[d.month - 1][:3]}"


def fecha_dia(d) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def date_long(d: datetime) -> str:
    return f"{DAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1]} {d.year}"


def date_short(d: datetime) -> str:
    return f"{d.day} {MONTHS[d.month - 1][:3]}"


def date_day(d) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


FILTROS_FECHA = {
    "es": dict(fecha_larga=fecha_larga, fecha_corta=fecha_corta, fecha_dia=fecha_dia),
    "en": dict(fecha_larga=date_long, fecha_corta=date_short, fecha_dia=date_day),
}


def leer_markdown(ruta: Path) -> tuple[dict, str]:
    texto = ruta.read_text(encoding="utf-8")
    if not texto.startswith("---"):
        raise ValueError("falta el bloque de metadatos (---) al principio")
    partes = texto.split("\n---", 1)
    if len(partes) != 2:
        raise ValueError("el bloque de metadatos no está cerrado con ---")
    meta = yaml.safe_load(partes[0][3:]) or {}
    if not isinstance(meta, dict):
        raise ValueError("los metadatos no son un diccionario YAML")
    cuerpo = partes[1].lstrip("-").lstrip("\n")
    return meta, cuerpo


PATRON_QUIENES = re.compile(r"qui[eé]nes somos", re.I)


def enlazar_quienes_somos(htmltxt: str, href: str) -> str:
    """Enlaza «quiénes somos» dentro del texto (nunca dentro de un enlace ya existente)."""
    partes = re.split(r"(<a\b[^>]*>.*?</a>|<[^>]+>)", htmltxt, flags=re.S)
    return "".join(p if p.startswith("<") else PATRON_QUIENES.sub(
        lambda m: f'<a href="{href}">{m.group(0)}</a>', p) for p in partes)


def md_a_html(texto: str) -> str:
    # El texto lo escriben agentes: no se permite HTML incrustado.
    seguro = texto.replace("<", "&lt;")
    return markdown.markdown(seguro, extensions=["extra", "sane_lists"], output_format="html")


def tras_parrafo(htmltxt: str, bloque, n: int = 3) -> str:
    """Inserta un bloque (p. ej. un anuncio) tras el párrafo n, solo si quedan al menos
    dos párrafos detrás, para no cortar noticias cortas."""
    bloque = str(bloque or "").strip()
    partes = htmltxt.split("</p>")
    if not bloque or len(partes) - 1 < n + 2:
        return htmltxt
    return "</p>".join(partes[:n]) + "</p>\n" + bloque + "\n" + "</p>".join(partes[n:]).lstrip("\n")


def con_medios(htmltxt: str, bloques) -> str:
    """Reparte fotos y vídeos dentro del texto sin pegarlos a la foto de cabecera ni al anuncio
    (que va tras el párrafo 3): tras el párrafo 5, 7, 9...; en noticias cortas, antes del último
    párrafo. Cada bloque necesita al menos un párrafo detrás; los que no caben se omiten."""
    bloques = [str(b).strip() for b in (bloques or []) if str(b or "").strip()]
    partes = htmltxt.split("</p>")
    total = len(partes) - 1
    if not bloques or total < 2:
        return htmltxt
    huecos = list(range(5, total, 2)) if total >= 6 else [total - 1]
    huecos += [h for h in (2, 1) if h < total and h not in huecos and h != 3]
    sitio = dict(zip(huecos, bloques))
    salida = []
    for i, trozo in enumerate(partes):
        salida.append(trozo)
        if i < total:
            salida.append("</p>")
            if i + 1 in sitio:
                salida.append("\n" + sitio[i + 1] + "\n")
    return "".join(salida)


def texto_plano(htmltxt: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", htmltxt)).strip()


# ---------------------------------------------------------------- modelo

@dataclass
class Articulo:
    edicion: str
    slug: str
    titulo: str
    entradilla: str
    seccion: dict
    fecha: datetime
    actualizado: datetime | None
    fuentes: list
    cuerpo_html: str
    palabras: int
    etiquetas: list = field(default_factory=list)
    destacado: bool = False
    lugar: str = ""
    imagen: dict | None = None
    autor: str = "JM Triviño"
    agente: dict | None = None
    foto: dict | None = None     # imagen ya optimizada y servida desde la web
    video: dict | None = None    # vídeo de YouTube: {id, autor, titulo}
    short: dict | None = None    # vídeo corto propio (redaccion/servidor/shorts.py): {archivo, duracion, guion, creditos}
    imagenes: list = field(default_factory=list)      # imágenes adicionales (mismo formato que 'imagen')
    fotos_extra: list = field(default_factory=list)   # imágenes adicionales ya optimizadas
    control_editorial: dict = field(default_factory=dict)

    @property
    def video_arriba(self) -> bool:
        """El vídeo ocupa el lugar de la foto si no hay foto o si la foto es un fotograma suyo."""
        if not self.video:
            return False
        return not self.foto or (self.imagen or {}).get("licencia") == "video-oficial"

    @property
    def fotos(self) -> list:
        return ([self.foto] if self.foto else []) + self.fotos_extra
    propio: bool = False       # escrito por una persona, no por un agente de IA
    autor_bio: str = ""
    ruta_fuente: str = ""
    url: str = ""          # ruta relativa al sitio, empieza y acaba en /
    og: str = ""           # ruta de la imagen para compartir

    @property
    def minutos(self) -> int:
        return max(1, math.ceil(self.palabras / 220))

    @property
    def fecha_iso(self) -> str:
        return self.fecha.isoformat()


def fuentes_distintas(fuentes: list) -> int:
    """Número de medios distintos y admitidos de una noticia. Un subdominio cuenta como su dominio
    (cincodias.elpais.com -> elpais.com), igual que en redaccion/servidor/redactor.py."""
    admitidos = _dominios_admitidos()
    grupos = set()
    for f in fuentes:
        host = (urlparse(str(f.get("url", ""))).hostname or "").removeprefix("www.")
        cand = [d for d in admitidos if host == d or host.endswith("." + d)]
        if cand:
            grupos.add(min(cand, key=len))
    return len(grupos)


@lru_cache(maxsize=1)
def _noindex_temporal() -> frozenset:
    datos = yaml.safe_load((RAIZ / "config/noindex_temporal.yaml").read_text(encoding="utf-8")) or {}
    return frozenset(datos.get("noindex_temporal") or [])


def es_indexable(a) -> bool:
    """Una noticia se indexa y lleva anuncios solo si tiene texto propio suficiente y al menos dos medios,
    y no está en la lista temporal de noindex (config/noindex_temporal.yaml)."""
    if f"{a.edicion}/{a.slug}" in _noindex_temporal():
        return False
    control = getattr(a, "control_editorial", {}) or {}
    agencia_valida = (control.get("modo_corroboracion") == "agencia_atribuida"
                      and control.get("agencia") in {"efe.com", "europapress.es", "reuters.com", "afp.com", "apnews.com"}
                      and a.palabras >= PALABRAS_MINIMAS_INDEXAR and len(set(control.get("agencia_urls") or [])) >= 2)
    if control.get("version") == 2 and (control.get("tipo") == "servicio" or
            (not a.propio and ((control.get("grupos_evidencia", 0) < FUENTES_MINIMAS_INDEXAR and not agencia_valida) or not control.get("aporte")))):
        return False
    if a.propio:  # artículo escrito por una persona (panel de supervisión): las fuentes son opcionales
        return a.palabras >= PALABRAS_MINIMAS_INDEXAR
    return (a.palabras >= PALABRAS_MINIMAS_INDEXAR and fuentes_distintas(a.fuentes) >= FUENTES_MINIMAS_INDEXAR
            and aporta_valor(a))


def aporta_valor(a) -> bool:
    """Lo que la noticia añade a un resumen de otro medio: Claves, 3 o más medios, 450 palabras o una fuente oficial."""
    if (CLAVES_RE.search(a.cuerpo_html) or fuentes_distintas(a.fuentes) >= FUENTES_APORTACION
            or a.palabras >= PALABRAS_APORTACION):
        return True
    return tiene_fuente_oficial(a.fuentes)


@lru_cache(maxsize=1)
def _dominios_oficiales() -> tuple:
    datos = yaml.safe_load((RAIZ / "config/fuentes_admitidas.yaml").read_text(encoding="utf-8")) or {}
    return tuple(d for d in (datos.get("fuertes") or []) if d not in AGENCIAS)


def tiene_fuente_oficial(fuentes: list) -> bool:
    oficiales = _dominios_oficiales()
    for f in fuentes:
        host = (urlparse(str(f.get("url", ""))).hostname or "").removeprefix("www.")
        if any(host == d or host.endswith("." + d) for d in oficiales):
            return True
    return False


@lru_cache(maxsize=1)
def _dominios_admitidos() -> tuple:
    datos = yaml.safe_load((RAIZ / "config/fuentes_admitidas.yaml").read_text(encoding="utf-8")) or {}
    return tuple(d for seccion in ("fuertes", "medios") for d in (datos.get(seccion) or []))


def cargar_config() -> dict:
    cfg = yaml.safe_load((RAIZ / "config/site.yaml").read_text(encoding="utf-8"))
    for ed in cfg["ediciones"].values():
        ed["rutas"] = {**RUTAS_POR_DEFECTO, **(ed.get("rutas") or {})}
    return cfg


def cargar_agentes(codigo: str) -> list[dict]:
    ruta = RAIZ / "config/agentes.yaml"
    if not ruta.exists():
        return []
    return (yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}).get(codigo, [])


def comprobar_imagen(imagen, cfg: dict) -> None:
    if not isinstance(imagen, dict):
        raise ValueError("'imagen' debe ser un bloque (commons, buscar, url o archivo)")
    if imagen.get("commons") or imagen.get("buscar"):
        if imagen.get("commons") and not str(imagen["commons"]).startswith("File:"):
            raise ValueError("'commons' debe ser el nombre del archivo en Wikimedia Commons, empezando por 'File:'")
        return  # autor, licencia y, si falta, el texto alternativo se toman de Commons o del titular
    if imagen.get("url"):
        u = urlparse(str(imagen["url"]))
        if u.scheme != "https" or not u.hostname:
            raise ValueError("la URL de la imagen tiene que empezar por https://")
        return  # URL directa: no exige autor, licencia ni fuente
    lic = str(imagen.get("licencia", "")).lower()
    if lic not in LICENCIAS_VALIDAS:
        raise ValueError("licencia de imagen no válida. Usa una de: " + ", ".join(sorted(LICENCIAS_VALIDAS)))
    if not imagen.get("autor"):
        raise ValueError("la imagen necesita 'autor'")
    if imagen.get("url"):
        u = urlparse(str(imagen["url"]))
        if u.scheme != "https" or u.hostname not in cfg.get("imagenes_permitidas", []):
            raise ValueError(f"imagen de un servidor no permitido ({u.hostname}). Solo: "
                             + ", ".join(cfg.get("imagenes_permitidas", [])))
        # Fotograma de YouTube: solo como imagen del propio vídeo del que trata la noticia (ver cargar_articulos)
        if (u.hostname == "i.ytimg.com") != (lic == "video-oficial"):
            raise ValueError("las imágenes de i.ytimg.com solo valen con 'licencia: video-oficial', y esa licencia solo con ellas")
        if lic not in {"kit-de-prensa", "propia"} and not imagen.get("fuente"):
            raise ValueError("la imagen necesita 'fuente' (página donde figura su licencia)")
    elif imagen.get("archivo"):
        if not (RAIZ / "static" / str(imagen["archivo"]).lstrip("/")).is_file():
            raise ValueError(f"no existe la imagen static/{imagen['archivo']}")
    else:
        raise ValueError("la imagen necesita 'url' (descarga) o 'archivo' (en static/)")


def cargar_articulos(cfg: dict, codigo: str, tz: ZoneInfo, avisos: list, errores: list) -> list[Articulo]:
    ed = cfg["ediciones"][codigo]
    secciones = {s["slug"]: s for s in ed["secciones"]}
    agentes = cargar_agentes(codigo)
    por_slug = {a["slug"]: a for a in agentes}
    por_seccion = {a["seccion"]: a for a in agentes}
    base = RAIZ / "content" / codigo
    articulos: list[Articulo] = []
    vistos: dict[str, str] = {}
    for ruta in sorted(base.glob("[0-9][0-9][0-9][0-9]/[0-9][0-9]/[0-9][0-9]/*.md")):
        rel = ruta.relative_to(RAIZ).as_posix()
        try:
            meta, cuerpo = leer_markdown(ruta)
            if meta.get("retirada"):
                # Retirada por redactor.py --ampliar tras varios intentos sin fuentes suficientes: no se publica (404)
                continue
            propio = meta.get("propio") is True
            faltan = [c for c in CAMPOS_OBLIGATORIOS if not meta.get(c) and not (propio and c == "fuentes")]
            if propio and (not meta.get("autor") or meta.get("agente")):
                faltan.append("'autor' (los artículos propios llevan 'autor' y no llevan 'agente')")
            if faltan:
                raise ValueError("faltan campos: " + ", ".join(faltan))
            slug = ruta.stem
            if not SLUG_RE.match(slug):
                raise ValueError(f"nombre de archivo no válido '{slug}': usa minúsculas, números y guiones")
            if meta["seccion"] not in secciones:
                raise ValueError(f"sección desconocida '{meta['seccion']}'. Válidas: {', '.join(secciones)}")
            fecha = meta["fecha"]
            if isinstance(fecha, str):
                fecha = datetime.fromisoformat(fecha)
            if not isinstance(fecha, datetime):
                raise ValueError("'fecha' debe incluir hora: AAAA-MM-DDTHH:MM:SS+01:00")
            if fecha.tzinfo is None:
                fecha = fecha.replace(tzinfo=tz)
            fecha = fecha.astimezone(tz)
            carpeta = ruta.parent.relative_to(base).as_posix()
            if carpeta != fecha.strftime("%Y/%m/%d"):
                raise ValueError(f"la carpeta {carpeta} no coincide con la fecha {fecha:%Y/%m/%d}")
            if fecha > datetime.now(tz) + timedelta(minutes=10):
                avisos.append(f"{rel}: fecha en el futuro, se publicará cuando llegue")
                continue
            act = meta.get("actualizado")
            if isinstance(act, str):
                act = datetime.fromisoformat(act)
            if isinstance(act, datetime):
                act = (act if act.tzinfo else act.replace(tzinfo=tz)).astimezone(tz)
            else:
                act = None
            fuentes = meta.get("fuentes") or []
            if not isinstance(fuentes, list) or (not fuentes and not propio):
                raise ValueError("'fuentes' debe ser una lista con al menos una fuente")
            for f in fuentes:
                if not isinstance(f, dict) or not f.get("medio") or not str(f.get("url", "")).startswith("https://"):
                    raise ValueError("cada fuente necesita 'medio' y 'url' (https://)")
            imagen = meta.get("imagen")
            if imagen:
                comprobar_imagen(imagen, cfg)
                if imagen.get("licencia"):
                    imagen["licencia"] = str(imagen["licencia"]).lower()
            else:
                avisos.append(f"{rel}: sin imagen")
            video = normalizar_video(meta.get("video"))
            short = normalizar_short(meta.get("short"))
            extras = meta.get("imagenes") or []
            if not isinstance(extras, list) or len(extras) > 4:
                raise ValueError("'imagenes' debe ser una lista de hasta 4 imágenes, con el mismo formato que 'imagen'")
            for im in extras:
                comprobar_imagen(im, cfg)
                if im.get("licencia"):
                    im["licencia"] = str(im["licencia"]).lower()
            for im in ([imagen] if imagen else []) + extras:
                if im.get("licencia") == "video-oficial" and (not video or f"/vi/{video['id']}/" not in str(im.get("url"))):
                    raise ValueError("una imagen 'video-oficial' tiene que ser un fotograma del vídeo indicado en 'video'")
            if imagen and not extras and fecha > datetime.now(tz) - timedelta(hours=6):
                avisos.append(f"{rel}: una sola imagen; la guía pide al menos dos cuando haya material (apartado 5)")
            agente = por_slug.get(str(meta.get("agente") or ""))
            if agentes and not propio:
                esperado = por_seccion.get(meta["seccion"])
                if not meta.get("agente"):
                    raise ValueError(f"falta la firma: 'agente: {esperado['slug'] if esperado else '?'}'")
                if not agente:
                    raise ValueError(f"agente desconocido '{meta.get('agente')}'. Válidos: {', '.join(por_slug)}")
                if esperado and agente["slug"] != esperado["slug"]:
                    raise ValueError(f"la sección {meta['seccion']} la firma {esperado['slug']}, no {agente['slug']}")
            cuerpo_html = md_a_html(cuerpo)
            cuerpo_html = enlazar_quienes_somos(cuerpo_html, "/sobre-nosotros/" if codigo == "es" else "/en/about/")
            palabras = len(texto_plano(cuerpo_html).split())
            if palabras < 120:
                # Noticias cuyo cuerpo quedó corto (p. ej. tras quitar párrafos con nombres de medios):
                # se mantienen para no romper sus URLs, pero no se indexan ni llevan anuncios.
                avisos.append(f"{rel}: cuerpo corto ({palabras} palabras); se publica sin indexar")
            if len(str(meta["titulo"])) > 140:
                raise ValueError(f"titular demasiado largo ({len(str(meta['titulo']))} caracteres; máximo 140)")
            if len(str(meta["entradilla"])) > 320:
                raise ValueError(f"entradilla demasiado larga ({len(str(meta['entradilla']))} caracteres; máximo 320)")
            if any("newtimes.news" in str(f.get("url", "")) for f in fuentes):
                raise ValueError("una fuente no puede ser la propia NewTimes.news")
            if fecha > datetime.now(tz) - timedelta(hours=6):
                for f in fuentes:
                    dominio = re.sub(r"^https://(www\.)?", "", str(f.get("url", ""))).split("/")[0]
                    if any(dominio == d or dominio.endswith("." + d) for d in REPRODUCCIONES):
                        avisos.append(f"{rel}: fuente {dominio} es una reproducción; enlaza la nota original "
                                      "de la agencia o fuente oficial (redaccion/GUIA.md, apartado 2)")
            url = f"/{ed['prefijo'] + '/' if ed['prefijo'] else ''}{fecha:%Y/%m/%d}/{slug}/"
            if url in vistos:
                raise ValueError(f"URL duplicada con {vistos[url]}")
            vistos[url] = rel
            articulos.append(Articulo(
                edicion=codigo, slug=slug, titulo=str(meta["titulo"]).strip(),
                entradilla=str(meta["entradilla"]).strip(), seccion=secciones[meta["seccion"]],
                fecha=fecha, actualizado=act, fuentes=fuentes, cuerpo_html=cuerpo_html,
                palabras=palabras, etiquetas=[str(e) for e in meta.get("etiquetas") or []],
                destacado=bool(meta.get("destacado")), lugar=str(meta.get("lugar") or ""),
                imagen=imagen or None, agente=agente, video=video, short=short, imagenes=extras,
                autor=agente["nombre"] if agente else str(meta.get("autor") or "JM Triviño"),
                propio=propio, autor_bio=str(meta.get("autor_bio") or "") if propio else "",
                 ruta_fuente=rel, url=url, control_editorial=meta.get("control_editorial") or {},
            ))
        except Exception as e:  # noqa: BLE001 — un artículo roto no debe tirar la web
            errores.append(f"{rel}: {e}")
    articulos.sort(key=lambda a: a.fecha, reverse=True)
    # Rigor: dos noticias casi iguales en 48 horas son un duplicado
    vistos_t: list = []
    for a in sorted(articulos, key=lambda x: x.fecha):
        palabras_t = {w for w in re.findall(r"\w+", slugify(a.titulo).replace("-", " ")) if len(w) > 3}
        palabras_c = {w for w in re.findall(r"\w+", slugify(f"{a.titulo} {a.entradilla}").replace("-", " ")) if len(w) > 3}
        for otro, otras_p, otras_c in vistos_t:
            distancia = abs((a.fecha - otro.fecha).total_seconds())
            if distancia < 48 * 3600 and palabras_t and otras_p:
                parecido = len(palabras_t & otras_p) / len(palabras_t | otras_p)
                if parecido >= 0.6:
                    errores.append(f"{a.ruta_fuente}: titular casi igual a {otro.ruta_fuente} "
                                   f"({parecido:.0%}); si hay novedades, cuenta el desarrollo con otro enfoque")
                    break
            # Mismo hecho con otras palabras: titular y entradilla muy parecidos, misma sección, mismo día
            if distancia < 24 * 3600 and a.seccion["slug"] == otro.seccion["slug"] and palabras_c and otras_c:
                parecido = len(palabras_c & otras_c) / len(palabras_c | otras_c)
                if parecido >= 0.45:
                    errores.append(f"{a.ruta_fuente}: titular y entradilla casi iguales a {otro.ruta_fuente} "
                                   f"({parecido:.0%}); si hay novedades, cuenta el desarrollo con otro enfoque")
                    break
        vistos_t.append((a, palabras_t, palabras_c))
    duplicados = {e.split(":")[0] for e in errores}
    articulos = [a for a in articulos if a.ruta_fuente not in duplicados]
    return articulos


def relacionados_de(a, articulos, misma_seccion, veces_etiqueta, n: int = 4) -> list:
    """Noticias del mismo asunto (etiquetas poco frecuentes en común); si faltan, las últimas de la sección."""
    propias = {e.lower() for e in a.etiquetas}
    puntuados = []
    for x in articulos:
        comunes = propias & {e.lower() for e in x.etiquetas}
        puntos = sum(1 / veces_etiqueta[e] for e in comunes)
        if x is not a and puntos >= 0.1:  # una etiqueta en común con 10 noticias o menos, o varias más amplias
            puntuados.append((puntos, x.fecha, x))
    puntuados.sort(key=lambda p: (p[0], p[1]), reverse=True)
    lista = [p[2] for p in puntuados[:n]]
    lista += [x for x in misma_seccion if x is not a and x not in lista][:n - len(lista)]
    return lista


def columna_lateral(a, articulos, seccion_nacional, n: int = 5) -> tuple[list, list]:
    """Noticias de la columna derecha del artículo: las últimas de España y las últimas del resto, sin repetir."""
    slug = (seccion_nacional or {}).get("slug")
    nacional = [x for x in articulos if x is not a and x.seccion["slug"] == slug][:n]
    ultimas = [x for x in articulos if x is not a and x not in nacional][:n]
    return nacional, ultimas


# ---------------------------------------------------------------- fotos

COMMONS_API = "https://commons.wikimedia.org/w/api.php"


def _licencia_commons(meta: dict) -> str | None:
    codigo = str((meta.get("License") or {}).get("value", "")).lower()
    corto = str((meta.get("LicenseShortName") or {}).get("value", "")).lower()
    for t in (codigo, corto):
        if t.startswith("cc-by-sa") or t.startswith("cc by-sa"):
            return "cc-by-sa"
        if t.startswith("cc-by") or t.startswith("cc by"):
            return "cc-by"
        if t.startswith("cc0") or t.startswith("cc-zero"):
            return "cc0"
        if t.startswith("pd") or "public domain" in t or "dominio público" in t:
            return "dominio-publico"
    return None


_REGLAS_IMG: dict | None = None


def reglas_imagenes() -> dict:
    """config/imagenes_personas.yaml: archivos de Commons vetados y foto fija por persona."""
    global _REGLAS_IMG
    if _REGLAS_IMG is None:
        ruta = RAIZ / "config" / "imagenes_personas.yaml"
        datos = (yaml.safe_load(ruta.read_text(encoding="utf-8")) if ruta.exists() else None) or {}
        _REGLAS_IMG = {"vetadas": {str(v.get("archivo") if isinstance(v, dict) else v).strip()
                                   for v in datos.get("vetadas") or []},
                       "patrones": [str(x).lower() for x in datos.get("vetadas_si_contiene") or []],
                       # Imágenes ya publicadas en /img/n/<clave>-1200.jpg que no se usan nunca más
                       "claves": {str(v.get("clave") if isinstance(v, dict) else v).strip()
                                  for v in datos.get("vetadas_web") or []},
                       "personas": [p for p in (datos.get("personas") or []) + (datos.get("temas") or [])
                                    if isinstance(p, dict)]}
    return _REGLAS_IMG


def persona_de(termino: str) -> dict | None:
    """La persona de las reglas a la que se refiere un término de búsqueda, si hay alguna."""
    t = " " + re.sub(r"[^\w]+", " ", str(termino).lower()) + " "
    for p in reglas_imagenes()["personas"]:
        if any(f" {str(x).lower()} " in t for x in p.get("excluir") or []):
            continue
        if any(f" {str(a).lower()} " in t for a in p.get("alias") or []):
            return p
    return None


def resolver_commons(img: dict, cache: Path, edicion: str = "es", descartar: frozenset = frozenset()) -> dict:
    """Busca en Wikimedia Commons y devuelve url, autor, licencia y fuente reales.
    El resultado se guarda para que la foto no cambie entre construcciones.
    Respeta config/imagenes_personas.yaml: nunca usa un archivo vetado y, para las personas
    con foto fija, usa esa foto (o su imagen de recurso si Commons no la sirve)."""
    reglas = reglas_imagenes()
    sufijo = str(img.get("commons")) if img.get("commons") else "buscar:" + json.dumps(img.get("buscar"), ensure_ascii=False)
    clave = "commons-v2:" + edicion + ":" + sufijo
    registro = cache / "commons.json"
    datos = json.loads(registro.read_text()) if registro.exists() else {}
    excluidas = reglas["vetadas"] | set(descartar)
    fija = None
    if not img.get("commons"):
        for t in (img["buscar"] if isinstance(img["buscar"], list) else [img["buscar"]]):
            fija = persona_de(t)
            if fija:
                break
    if fija and fija.get("url") and str(fija["url"]) not in excluidas:
        # Foto fija que no está en Commons (p. ej. una ya archivada en la web): se usa siempre,
        # antes que la caché, para que una búsqueda mala guardada no vuelva a salir.
        en = edicion == "en"
        foto = {"url": str(fija["url"]), "autor": fija.get("autor") or "", "licencia": fija.get("licencia") or "",
                "licencia_url": "", "fuente": fija.get("fuente") or "", "archivo_commons": str(fija["url"])}
        for campo in ("alt", "pie"):  # si la regla no trae texto, se queda el del artículo
            texto = (en and fija.get(f"{campo}_en")) or fija.get(campo)
            if texto:
                foto[campo] = texto
        return foto
    en_cache = str((datos.get(clave) or {}).get("archivo_commons", ""))
    if (clave in datos and en_cache not in excluidas and not any(x in en_cache.lower() for x in reglas["patrones"])
            and not (fija and fija.get("commons") and en_cache != str(fija["commons"]))):
        return datos[clave]
    # Reutilizar solo el resultado de la API anterior SI sigue acreditado y existe el archivo en la caché.
    # La comprobación de correspondencia/autor/huella V2 se ejecuta igualmente; no se hereda un visto bueno.
    viejo = datos.get("commons:" + sufijo) or {}
    archivo_viejo = str(viejo.get("archivo_commons", ""))
    url_vieja = str(viejo.get("url", ""))
    if (clave not in datos and archivo_viejo.startswith("File:") and archivo_viejo not in excluidas
            and not any(x in archivo_viejo.lower() for x in reglas["patrones"])
            and not (fija and fija.get("commons") and archivo_viejo != str(fija["commons"]))
            and urlparse(url_vieja).hostname == "upload.wikimedia.org"
            and CM.evidencia_licencia(viejo, commons_api=True)
            and (cache / (hashlib.sha1(url_vieja.encode()).hexdigest()[:16] + ".orig")).is_file()):
        return viejo
    from urllib.parse import urlencode
    base = {"action": "query", "format": "json", "prop": "imageinfo",
             "iiprop": "url|size|extmetadata|mime", "iiurlwidth": "1600", "iiextmetadatalanguage": edicion}
    personas = []
    if img.get("commons"):
        if str(img["commons"]) in reglas["vetadas"]:
            raise ValueError(f"{img['commons']} está vetada en config/imagenes_personas.yaml")
        consultas = [({**base, "titles": str(img["commons"])}, True)]
    else:
        # Varias búsquedas posibles; cada una se reintenta quitando palabras del final.
        # Si un término nombra a una persona con foto fija, se pide esa foto en su lugar.
        terminos = img["buscar"] if isinstance(img["buscar"], list) else [img["buscar"]]
        consultas, vistas = [], set()
        for t in terminos:
            persona = persona_de(t)
            if persona:
                if persona not in personas:
                    personas.append(persona)
                    if persona.get("commons") and str(persona["commons"]) not in excluidas:
                        consultas.append(({**base, "titles": str(persona["commons"])}, True))
                continue
            palabras = str(t).split()
            for n in range(len(palabras), max(1, min(2, len(palabras))) - 1, -1):
                q = " ".join(palabras[:n])
                if q.lower() not in vistas:
                    vistas.add(q.lower())
                    consultas.append(({**base, "generator": "search", "gsrnamespace": "6", "gsrlimit": "25",
                                       "gsrsearch": f"{q} filetype:bitmap"}, False))
    def api(url, parametros):
        pet = urllib.request.Request(url + "?" + urlencode(parametros), headers=AGENTE_CABECERA)
        with urllib.request.urlopen(pet, timeout=timeout_imagen(12)) as r:
            return json.load(r)

    buscador_saturado = False
    for params, exacto in consultas[:8]:
        try:
            if params.get("generator") == "search":
                q = params["gsrsearch"].replace(" filetype:bitmap", "")
                respuesta = {} if buscador_saturado else api(COMMONS_API, params)
                if buscador_saturado or respuesta.get("error"):
                    buscador_saturado = True
                    respuesta = api(COMMONS_API, {**base, "generator": "prefixsearch", "gpsnamespace": "6",
                                                "gpslimit": "15", "gpssearch": "File:" + q})
            else:
                respuesta = api(COMMONS_API, params)
        except (OSError, ValueError):
            continue
        paginas = sorted((respuesta.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
        paginas = [p for p in paginas if p.get("title") not in excluidas
                   and not any(x in str(p.get("title", "")).lower() for x in reglas["patrones"])]
        encontrado = _elegir_commons(paginas, exacto)
        if encontrado:
            datos[clave] = encontrado
            cache.mkdir(parents=True, exist_ok=True)
            registro.write_text(json.dumps(datos, ensure_ascii=False, indent=1))
            return encontrado
    # La búsqueda de Commons no cubre toda la actualidad y su índice puede
    # saturarse; las páginas enciclopédicas ofrecen nombres de archivos libres
    # que se verifican de nuevo como archivos exactos en Commons.
    if not img.get("commons"):
        terminos = img.get("buscar") or []
        if isinstance(terminos, str):
            terminos = [terminos]
        titulos = []
        for termino in terminos:
            palabras = str(termino).split()
            for n in (len(palabras), min(3, len(palabras)), min(2, len(palabras))):
                titulo = " ".join(palabras[:n])
                if titulo and titulo not in titulos:
                    titulos.append(titulo)
        for idioma in (edicion, "en" if edicion == "es" else "es"):
            try:
                resultado = api(f"https://{idioma}.wikipedia.org/w/api.php",
                                {"action":"query","format":"json","redirects":"1","titles":"|".join(titulos[:7]),
                                 "prop":"pageimages","piprop":"name","pilicense":"free"})
                archivos = list(dict.fromkeys("File:" + x["pageimage"].replace("_"," ") for x in
                            (resultado.get("query") or {}).get("pages",{}).values() if x.get("pageimage")))
                archivos = [a for a in archivos if a not in excluidas and not any(p in a.lower() for p in reglas["patrones"])]
                if not archivos:
                    continue
                resultado = api(COMMONS_API, {**base, "titles":"|".join(archivos)})
                encontrado = _elegir_commons(list((resultado.get("query") or {}).get("pages", {}).values()), True)
                if encontrado:
                    datos[clave] = encontrado
                    cache.mkdir(parents=True, exist_ok=True)
                    registro.write_text(json.dumps(datos, ensure_ascii=False, indent=1))
                    return encontrado
            except (OSError, ValueError):
                continue
    for persona in personas:
        defecto = persona.get("por_defecto") or {}
        if defecto.get("archivo"):
            en = edicion == "en"
            return {"archivo": str(defecto["archivo"]), "url": None, "autor": defecto.get("autor") or "NewTimes.news",
                    "licencia": defecto.get("licencia") or "propia", "licencia_url": "", "fuente": "",
                    "alt": (en and defecto.get("alt_en")) or defecto.get("alt") or "",
                    "pie": (en and defecto.get("pie_en")) or defecto.get("pie") or "",
                    "archivo_commons": ""}
    raise ValueError("Commons no devolvió ninguna imagen con licencia libre adecuada")


def _limpiar_html(valor) -> str:
    t = re.sub(r"<[^>]+>", " ", html.unescape(str(valor or "")))
    t = re.sub(r"\(\s*(talk|discusión|usuario|contribs|contribuciones)[^)]*\)", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


def _elegir_commons(paginas: list, exacto: bool) -> dict | None:
    for pag in paginas:
        info = (pag.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        lic = _licencia_commons(meta)
        if not lic or info.get("mime") not in {"image/jpeg", "image/png", "image/webp"}:
            continue
        if not exacto and (info.get("width", 0) < 900 or info.get("width", 0) < info.get("height", 0)):
            continue  # en búsquedas: solo fotos horizontales y con resolución suficiente
        autor = _limpiar_html((meta.get("Artist") or {}).get("value", ""))
        descripcion = _limpiar_html((meta.get("ImageDescription") or {}).get("value", ""))[:180]
        return {
            "url": info.get("thumburl") or info.get("url"),
            "autor": (autor or "Autor desconocido")[:120] + " / Wikimedia Commons",
            "licencia": lic,
            "licencia_url": str((meta.get("LicenseUrl") or {}).get("value", "")),
            "fuente": info.get("descriptionurl", ""),
            "archivo_commons": pag.get("title", ""),
            "descripcion_commons": descripcion,
        }
    return None


def _buscar_og(url: str) -> str:
    """Imagen principal (og:image o twitter:image) de una página de fuente. Vacío si no hay o falla."""
    try:
        pet = urllib.request.Request(url, headers=AGENTE_CABECERA)
        with urllib.request.urlopen(pet, timeout=timeout_imagen(8)) as r:
            texto = r.read(400 * 1024).decode("utf-8", "ignore")
        m = (re.search(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)["\']', texto, re.I)
             or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\']', texto, re.I))
        if not m:
            return ""
        absoluta = urljoin(url, html.unescape(m.group(1)).strip())
        if urlparse(absoluta).scheme != "https" or re.search(r"(?:^|[/_.-])(logo|placeholder|sprite|avatar|opengraph|generic|default-?(?:og|share|image))(?:[/_.-]|$)", absoluta, re.I):
            return ""
        return absoluta
    except Exception:  # noqa: BLE001 — una fuente que no responde no bloquea la portada
        return ""


_OG: dict | None = None


def og_de(url: str, cache: Path) -> str:
    """Imagen de la fuente (og:image) para una URL, con caché en cache/img/og.json; se consulta solo si hace falta."""
    global _OG
    cache.mkdir(parents=True, exist_ok=True)
    registro = cache / "og.json"
    if _OG is None:
        _OG = json.loads(registro.read_text(encoding="utf-8")) if registro.exists() else {}
    if url not in _OG:
        _OG[url] = _buscar_og(url)
        registro.write_text(json.dumps(_OG, ensure_ascii=False), encoding="utf-8")
    return _OG[url]


def imagen_de_video(art: Articulo, salida: Path, cache: Path, avisos: list) -> dict | None:
    """Insertar un vídeo no acredita derechos para descargar y rehostear su miniatura."""
    return None


def completar_imagenes(a: Articulo, salida: Path, cache: Path, avisos: list, vistas: set, huellas: list | None = None) -> None:
    """Imágenes adicionales de la noticia, sin repetir ninguna en otra noticia.
    Desde la auditoría de licencias (16/12/2026) ya no se toma la imagen principal de cada fuente
    (og:image): es una foto del medio sin licencia para NewTimes."""
    huellas = huellas if huellas is not None else []
    extras = []
    for f in a.fotos_extra:
        if not CM.repetida(f, vistas, huellas):
            CM.registrar(f, vistas, huellas)
            extras.append(f)
    a.fotos_extra = extras
    if a.foto is None and a.fotos_extra:
        a.foto = a.fotos_extra.pop(0)


def preparar_foto(art: Articulo, salida: Path, cache: Path, avisos: list) -> None:
    """Prepara la foto principal y las adicionales, sin repetir la misma imagen."""
    art.foto = None
    if art.imagen:
        # La foto de origen tiene prioridad si el archivo y su licencia son verificables.
        for archivo in (art.imagen.get("commons_fuente") or [])[:3]:
            if not isinstance(archivo, str) or not archivo.startswith("File:"):
                continue
            art.foto = _preparar_imagen(art, {**art.imagen, "commons": archivo}, salida, cache, avisos)
            if art.foto:
                break
        if art.foto is None:
            art.foto = _preparar_imagen(art, art.imagen, salida, cache, avisos)
    vistas = {str(art.foto["original"])} if art.foto else set()
    art.fotos_extra = []
    for im in art.imagenes:
        f = _preparar_imagen(art, im, salida, cache, avisos)
        if f and str(f["original"]) not in vistas:
            vistas.add(str(f["original"]))
            art.fotos_extra.append(f)


def asegurar_foto(a: Articulo, propia: dict | None, salida: Path, cache: Path, avisos: list) -> None:
    """Recupera solo una ilustración existente si no hay una foto acreditada.

    No genera una viñeta nueva, ni pide dibujos a la IA, ni alimenta la cola.
    """
    if a.foto is None:
        import vinetas
        a.foto = vinetas.generar(a, salida, cache)
        if a.foto is None:
            avisos.append(f"{a.ruta_fuente}: sin foto acreditada ni viñeta previa recuperable; no se genera una nueva")


def _blanco_y_negro(datos: bytes) -> bool:
    """Foto sin color (o casi): se descarta, salvo que la noticia la marque como histórica."""
    from PIL import Image
    im = Image.open(BytesIO(datos)).convert("RGB").resize((64, 64))
    px = list(im.getdata())
    return sum(max(p) - min(p) for p in px) / len(px) < 10


def _es_imagen(datos: bytes) -> bool:
    from PIL import Image
    try:
        Image.open(BytesIO(datos)).verify()
        return True
    except Exception:  # noqa: BLE001
        return False


def _preparar_imagen(art: Articulo, img: dict, salida: Path, cache: Path, avisos: list) -> dict | None:
    """Descarga (una sola vez) y optimiza una imagen. Se sirve siempre desde la web propia."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    if img.get("commons") or img.get("buscar"):
        # Si la foto elegida no sirve (blanco y negro, pequeña, no descarga...), se prueba la
        # siguiente candidata de Commons en vez de quedarse sin foto.
        descartadas: set = set()
        for _ in range(4):
            try:
                resuelta = {**img, **resolver_commons(img, cache, art.edicion, frozenset(descartadas))}
                resuelta["_commons_api"] = bool(resuelta.get("archivo_commons", "").startswith("File:"))
                resuelta["_solicitud"] = img
                resuelta["autor"] = _limpiar_html(resuelta.get("autor"))
            except Exception as e:  # noqa: BLE001
                avisos.append(f"{art.ruta_fuente}: no se encontró la imagen en Commons ({e})")
                return None
            propios: list = []
            foto = _descargar_y_optimizar(art, resuelta, salida, cache, propios)
            if foto or not resuelta.get("archivo_commons") or img.get("commons"):
                avisos.extend(propios)
                return foto
            descartadas.add(resuelta["archivo_commons"])
        avisos.append(f"{art.ruta_fuente}: ninguna candidata de Commons sirvió ({', '.join(sorted(descartadas))})")
        return None
    return _descargar_y_optimizar(art, {k: v for k, v in img.items() if not k.startswith("_")}, salida, cache, avisos)


def imagen_acreditada(img: dict) -> bool:
    """Una etiqueta de licencia no acredita su origen. Exige evidencia de Commons o revisión documentada."""
    return CM.evidencia_licencia(img, commons_api=bool(img.get("_commons_api")))


def _descargar_y_optimizar(art: Articulo, img: dict, salida: Path, cache: Path, avisos: list) -> dict | None:
    from PIL import Image, ImageOps
    origen = str(img.get("url") or img.get("archivo"))
    clave = hashlib.sha1(origen.encode()).hexdigest()[:16]
    cache.mkdir(parents=True, exist_ok=True)
    original = cache / f"{clave}.orig"
    try:
        if clave in reglas_imagenes()["claves"]:
            raise ValueError(f"/img/n/{clave} está vetada en config/imagenes_personas.yaml")
        if not imagen_acreditada(img):
            raise ValueError("imagen sin licencia acreditada (falta evidencia de origen, autor o licencia); se sustituye")
        if img.get("_commons_api"):
            encaja, motivo = CM.correspondencia(art, img.get("_solicitud") or img, img)
            if not encaja:
                raise ValueError(motivo)
            descripcion = CM.descripcion_real(img)
            img = {**img, "alt": descripcion,
                   "pie": ("File image: " if art.edicion == "en" else "Imagen de archivo: ") + descripcion}
        if not original.exists():
            if img.get("url"):
                if img.get("_commons_api") and urlparse(str(img["url"])).hostname != "upload.wikimedia.org":
                    raise ValueError("CDN de Commons no reconocido")
                pet = urllib.request.Request(str(img["url"]), headers=AGENTE_CABECERA)
                with urllib.request.urlopen(pet, timeout=timeout_imagen(20)) as r:
                    if img.get("_commons_api") and urlparse(r.geturl()).hostname != "upload.wikimedia.org":
                        raise ValueError("redirección fuera de Commons")
                    datos = r.read(25 * 1024 * 1024 + 1)
                if not _es_imagen(datos):
                    raise ValueError("la URL acreditada no es una imagen; nunca se descarga la og:image de otra página")
                if len(datos) > 25 * 1024 * 1024:
                    raise ValueError("imagen de más de 25 MB")
            else:
                ruta = (RAIZ / "static" / origen.lstrip("/")).resolve()
                if not ruta.is_relative_to((RAIZ / "static").resolve()):
                    raise ValueError("archivo local fuera de static")
                datos = ruta.read_bytes()
            Image.open(BytesIO(datos)).verify()
            if img.get("minimo") and Image.open(BytesIO(datos)).size[0] < img["minimo"]:
                raise ValueError("imagen demasiado pequeña")
            original.write_bytes(datos)
        if not img.get("historica") and _blanco_y_negro(original.read_bytes()):
            raise ValueError("imagen en blanco y negro")
        destino = salida / "img" / "n"
        destino.mkdir(parents=True, exist_ok=True)
        tamanos = {}
        for ancho in (1200, 640):
            f = destino / f"{clave}-{ancho}.jpg"
            en_cache = cache / f.name
            if not en_cache.exists():
                im = ImageOps.exif_transpose(Image.open(original)).convert("RGB")
                im.thumbnail((ancho, ancho * 2))
                im.save(en_cache, "JPEG", quality=80, optimize=True, progressive=True)
            shutil.copyfile(en_cache, f)
            from PIL import Image as _I
            with _I.open(en_cache) as hecho:
                tamanos[ancho] = hecho.size
        return {
            "src": f"/img/n/{clave}-1200.jpg", "src_peq": f"/img/n/{clave}-640.jpg",
            "ancho": tamanos[1200][0], "alto": tamanos[1200][1],
            "alt": img.get("alt") or img.get("descripcion_commons") or art.titulo, "pie": img.get("pie") or "",
            "autor": img.get("autor") or "", "licencia": (LICENSES_EN if art.edicion == "en" else LICENCIAS).get(img.get("licencia") or "", img.get("licencia") or ""),
            "licencia_url": img.get("licencia_url") or "", "fuente": img.get("fuente") or "",
            "original": original,
            "archivo": str(img.get("archivo_commons") or origen),
            "huella": CM.huella(original), "evidencia_licencia": img.get("evidencia_licencia") or {},
            "descripcion_commons": img.get("descripcion_commons") or "",
        }
    except Exception as e:  # noqa: BLE001 — sin foto se usa la cubierta tipográfica
        avisos.append(f"{art.ruta_fuente}: no se pudo preparar la imagen ({e})")
        return None


def _mezcla(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def generar_imagen_articulo(art: Articulo, salida: Path, cache: Path) -> dict | None:
    """Último recurso cuando no hay ninguna foto (ni de Commons ni de las fuentes): portada de marca
    NewTimes con el color de la sección, el titular y el lugar de la noticia. Nunca un fondo vacío.
    No es una fotografía; por eso se indica como imagen generada por ordenador."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    c = art.seccion["color"].lstrip("#")
    base = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    oscuro, claro = _mezcla(base, (0, 0, 0), 0.45), _mezcla(base, (255, 255, 255), 0.08)
    W, H, PIE = 1200, 800, 110
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H - PIE):
        d.line([(0, y), (W, y)], fill=_mezcla(claro, oscuro, y / (H - PIE)))
    # Trama fina de marca (líneas diagonales muy suaves), igual en todas las portadas de la sección
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    for k in range(-H, W, 46):
        dc.line([(k, H - PIE), (k + H - PIE, 0)], fill=(255, 255, 255, 16), width=2)
    im = Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")
    d = ImageDraw.Draw(im)
    fuente_og = RAIZ / "assets" / "og"
    lora = ImageFont.truetype(str(fuente_og / "Lora.ttf"), 66)
    try:
        lora.set_variation_by_axes([600])
    except Exception:  # noqa: BLE001
        pass
    inter = ImageFont.truetype(str(fuente_og / "Inter-SemiBold.otf"), 30)
    # Etiqueta de sección
    etiqueta = art.seccion["nombre"].upper()
    ancho_et = d.textlength(etiqueta, font=inter)
    d.rectangle([80, 70, 80 + ancho_et + 36, 122], fill=(255, 255, 255))
    d.text((98, 79), etiqueta, font=inter, fill=art.seccion["color"])
    # Titular con ajuste de línea (máx. 5 líneas)
    palabras, lineas, actual = str(art.titulo).split(), [], ""
    for p in palabras:
        prueba = (actual + " " + p).strip()
        if d.textlength(prueba, font=lora) > W - 160 and actual:
            lineas.append(actual)
            actual = p
        else:
            actual = prueba
    lineas.append(actual)
    if len(lineas) > 5:
        lineas = lineas[:5]
        lineas[-1] = lineas[-1].rstrip(".,;:") + "…"
    y = (H - PIE) - 70 - 84 * len(lineas)
    for linea in lineas:
        d.text((80, y), linea, font=lora, fill=(255, 255, 255))
        y += 84
    lugar = str(getattr(art, "lugar", "") or "")
    if lugar:
        d.text((80, (H - PIE) - 58), lugar, font=inter, fill=(235, 240, 246))
    # Banda de marca
    d.rectangle([0, H - PIE, W, H], fill=(255, 255, 255))
    d.rectangle([0, H - PIE, W, H - PIE + 8], fill=art.seccion["color"])
    logo = Image.open(fuente_og / "logo.png").convert("RGBA")
    logo = logo.resize((int(logo.width * 50 / logo.height), 50))
    im.paste(logo, (80, H - PIE + 32), logo)
    clave = hashlib.sha1(f"gen2|{art.titulo}|{art.fecha_iso}|{art.seccion['slug'] if 'slug' in art.seccion else ''}".encode()).hexdigest()[:16]
    cache.mkdir(parents=True, exist_ok=True)
    original = cache / f"{clave}.orig"
    im.save(original, "JPEG", quality=85)
    destino = salida / "img" / "n"
    destino.mkdir(parents=True, exist_ok=True)
    tamanos = {}
    for ancho in (1200, 640):
        f = destino / f"{clave}-{ancho}.jpg"
        en_cache = cache / f.name
        if not en_cache.exists():
            copia = im if ancho == 1200 else im.resize((640, round(640 * H / W)), Image.LANCZOS)
            copia.save(en_cache, "JPEG", quality=82, optimize=True, progressive=True)
        shutil.copyfile(en_cache, f)
        with Image.open(en_cache) as hecho:
            tamanos[ancho] = hecho.size
    return {
        "src": f"/img/n/{clave}-1200.jpg", "src_peq": f"/img/n/{clave}-640.jpg",
        "ancho": tamanos[1200][0], "alto": tamanos[1200][1],
        "alt": (f"NewTimes.news cover for the {art.seccion['nombre']} section: {art.titulo}" if art.edicion == "en"
                else f"Portada de NewTimes.news de la sección {art.seccion['nombre']}: {art.titulo}"), "pie": "",
        "autor": "NewTimes.news", "licencia": "computer-generated image" if art.edicion == "en" else "imagen generada por ordenador",
        "licencia_url": "", "fuente": "",
        "original": original, "archivo": f"generada:{clave}",
    }


# ---------------------------------------------------------------- imágenes para compartir

def generar_og(art: Articulo, salida: Path, cache: Path) -> str:
    """Tarjeta 1200x630 tipográfica (sin fotos de terceros)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return ""
    foto = art.foto["original"] if art.foto else None
    clave = hashlib.sha1(f"v4|{art.titulo}|{art.seccion['slug']}|{art.fecha_iso}|{foto}".encode()).hexdigest()[:16]
    nombre = f"{clave}.png"
    destino = salida / "og" / nombre
    cacheado = cache / nombre
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not cacheado.exists():
        cache.mkdir(parents=True, exist_ok=True)
        W, H = 1200, 630
        color = art.seccion["color"]
        img = Image.new("RGB", (W, H), color)
        if foto:
            from PIL import ImageOps
            fondo = ImageOps.fit(ImageOps.exif_transpose(Image.open(foto)).convert("RGB"), (W, H - 96))
            img.paste(fondo, (0, 0))
            sombra = Image.new("L", (1, H - 96))
            for yy in range(H - 96):
                sombra.putpixel((0, yy), int(215 * max(0, (yy - 120) / (H - 216))))
            negro = Image.new("RGB", (W, H - 96), "#0B1A33")
            img.paste(negro, (0, 0), sombra.resize((W, H - 96)))
        d = ImageDraw.Draw(img)
        lora = ImageFont.truetype(str(RAIZ / "assets/og/Lora.ttf"), 64)
        try:
            lora.set_variation_by_axes([600])
        except Exception:  # noqa: BLE001
            pass
        inter = ImageFont.truetype(str(RAIZ / "assets/og/Inter-SemiBold.otf"), 28)
        marca = ImageFont.truetype(str(RAIZ / "assets/og/Inter-SemiBold.otf"), 34)
        if not foto:
            d.text((80, 70), f"{art.seccion['nombre']}  ·  {art.fecha:%d/%m/%Y %H:%M}", font=inter, fill="#E8ECF2")
        else:
            d.rectangle([80, 60, 80 + d.textlength(art.seccion["nombre"], font=inter) + 32, 108], fill=color)
            d.text((96, 66), art.seccion["nombre"], font=inter, fill="#FFFFFF")
        # titular con ajuste de línea
        palabras, lineas, actual = art.titulo.split(), [], ""
        for p in palabras:
            prueba = (actual + " " + p).strip()
            if d.textlength(prueba, font=lora) > W - 160:
                lineas.append(actual)
                actual = p
            else:
                actual = prueba
        lineas.append(actual)
        if len(lineas) > 5:
            lineas = lineas[:5]
            lineas[-1] = lineas[-1].rstrip(".,;:") + "…"
        y = 150 if not foto else (H - 96 - 50 - 80 * len(lineas))
        for linea in lineas:
            d.text((80, y), linea, font=lora, fill="#FFFFFF")
            y += 80
        d.rectangle([0, H - 96, W, H], fill="#FFFFFF")
        logo = Image.open(RAIZ / "assets/og/logo.png").convert("RGBA")
        logo = logo.resize((int(logo.width * 46 / logo.height), 46))
        img.paste(logo, (80, H - 71), logo)
        img.save(cacheado, "PNG", optimize=True)
    shutil.copyfile(cacheado, destino)
    return f"/og/{nombre}"


# ---------------------------------------------------------------- construcción

# La portada y los flujos de actualidad nunca se rellenan con hemeroteca.
PORTADA_HORAS = 24
PORTADA_MAX = 5
PORTADA_MAX_POR_SECCION = 2
PORTADA_BONUS_DESTACADO_H = 6
PORTADA_APERTURA_H = 12


def vigencia(a, tope: datetime | None = None) -> datetime:
    """Una ampliación editorial no cambia la fecha original de la noticia."""
    return a.fecha


def actualidad_portada(articulos: list, ahora: datetime) -> list:
    """Ventana móvil de 24 horas desde la publicación original, sin excepciones."""
    return [a for a in articulos if ahora - timedelta(hours=PORTADA_HORAS) <= a.fecha <= ahora]


def elegir_portada(articulos: list, ahora: datetime) -> list:
    """Las historias más relevantes de las últimas 24 horas; nunca archivo."""
    tope = ahora
    candidatas = actualidad_portada(articulos, ahora)
    bonus = timedelta(hours=PORTADA_BONUS_DESTACADO_H)
    orden = sorted(candidatas, key=lambda a: vigencia(a, tope) + (bonus if a.destacado else timedelta(0)), reverse=True)
    # Apertura: si hay alguna noticia de menos de 12 h, abre una de ellas (una destacada vieja no abre)
    frescas = [a for a in orden if vigencia(a, tope) >= ahora - timedelta(hours=PORTADA_APERTURA_H)]
    if frescas and orden[0] not in frescas:
        orden.remove(frescas[0])
        orden.insert(0, frescas[0])
    elegidas: list = []
    cuenta: Counter = Counter()
    for a in orden:
        if len(elegidas) >= PORTADA_MAX:
            break
        if cuenta[a.seccion["slug"]] >= PORTADA_MAX_POR_SECCION:
            continue
        elegidas.append(a)
        cuenta[a.seccion["slug"]] += 1
    return elegidas


class Constructor:
    def __init__(self, cfg: dict, salida: Path):
        self.cfg = cfg
        self.salida = salida
        self.tz = ZoneInfo(cfg["zona_horaria"])
        self.ahora = datetime.now(self.tz)
        self.env = Environment(loader=FileSystemLoader(RAIZ / "templates"),
                               autoescape=select_autoescape(["html", "xml"]),
                               trim_blocks=True, lstrip_blocks=True)
        self.env.filters.update(fecha_larga=fecha_larga, fecha_corta=fecha_corta, fecha_dia=fecha_dia,
                                tras_parrafo=tras_parrafo, con_medios=con_medios, slug=slugify,
                                prepend_url=lambda ruta, base: base + ruta)
        self.version = self._version_estaticos()
        self.paginas_sitemap: list[tuple[str, str, str]] = []
        self.temas: dict = {}
        self.avisos: list[str] = []
        self.fotos_vistas: set = set()
        self.huellas_vistas: list[int] = []

    def publicar_short(self, a: Articulo) -> None:
        """Copia el vídeo corto de la noticia a /v/. Si el archivo no está en el servidor, no se muestra."""
        if not CM.short_acreditado(a.short):
            self.avisos.append(f"{a.ruta_fuente}: short sin inventario acreditado de fotogramas; oculto hasta revisión (archivo conservado)")
            a.short = None
            return
        origen = VIDEOS_DIR / a.edicion / a.short["archivo"]
        mp4 = origen.with_suffix(".mp4")
        if not mp4.is_file():
            self.avisos.append(f"{a.ruta_fuente}: el short {mp4} no está en el servidor; no se muestra")
            a.short = None
            return
        if CM.sha256_archivo(mp4) != a.short["sha256_video"]:
            self.avisos.append(f"{a.ruta_fuente}: short no coincide con el archivo inventariado; oculto")
            a.short = None
            return
        destino = self.salida / "v"
        destino.mkdir(parents=True, exist_ok=True)
        for ext in (".mp4", ".jpg", ".vtt", "-vista.mp4"):
            f = origen.parent / (a.short["archivo"] + ext)
            d = destino / (a.short["archivo"] + ext)
            if f.is_file() and (not d.exists() or d.stat().st_size != f.stat().st_size):
                shutil.copyfile(f, d)
        base = f"/v/{a.short['archivo']}"
        a.short.update(src=base + ".mp4", poster=base + ".jpg",
                       vtt=base + ".vtt" if origen.with_suffix(".vtt").is_file() else "",
                       vista=base + "-vista.mp4" if (origen.parent / (a.short["archivo"] + "-vista.mp4")).is_file() else "",
                       iso=f"PT{int(a.short['duracion'])}S")

    def _version_estaticos(self) -> str:
        h = hashlib.sha1()
        for p in sorted((RAIZ / "static").rglob("*")):
            if p.is_file() and p.suffix in {".css", ".js"}:
                h.update(p.read_bytes())
        return h.hexdigest()[:8]

    def escribir(self, ruta: str, contenido: str, sitemap: bool = True, prioridad: str = "0.5", lastmod=None):
        destino = self.salida / ruta.lstrip("/")
        if ruta.endswith("/"):
            destino = destino / "index.html"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")
        if sitemap and destino.name == "index.html":
            self.paginas_sitemap.append((ruta, prioridad, lastmod.isoformat() if lastmod else ""))

    def alternos(self, tipo: str, indice: int | None = None, slug: str | None = None) -> list:
        """Versiones equivalentes de una página en cada edición activa (hreflang).
        Solo para páginas con equivalente real: secciones (mismo orden en ambas ediciones)
        y equipo (mismos agentes). Las noticias no: cada edición escribe las suyas."""
        activas = [(c, e) for c, e in self.cfg["ediciones"].items() if e.get("activa")]
        if len(activas) < 2:
            return []
        salida = []
        for c, e in activas:
            pre = f"/{e['prefijo']}" if e["prefijo"] else ""
            r = e["rutas"]
            if tipo == "seccion":
                secs = e.get("secciones") or []
                if indice is None or indice >= len(secs):
                    return []
                ruta = f"{pre}/{r['seccion']}/{secs[indice]['slug']}/"
            elif tipo == "equipo":
                ruta = f"{pre}/{r['equipo']}/"
            elif tipo == "agente":
                if slug not in {ag.get("slug") for ag in cargar_agentes(c)}:
                    return []
                ruta = f"{pre}/{r['equipo']}/{slug}/"
            else:
                return []
            salida.append((e["idioma"][:2], self.cfg["url"] + ruta))
        salida.append(("x-default", salida[0][1]))
        return salida

    def render(self, plantilla: str, **ctx) -> str:
        cfg = self.cfg
        # Sin anuncios en la edición inglesa mientras no esté aprobada la publicidad (config/site.yaml)
        if plantilla.startswith("en/") and not cfg["publicidad"].get("edicion_en", True):
            cfg = {**cfg, "publicidad": {**cfg["publicidad"], "activa": False}}
        return self.env.get_template(plantilla).render(cfg=cfg, ahora=self.ahora, v=self.version, **ctx)

    def edicion(self, codigo: str, articulos: list[Articulo]):
        ed = self.cfg["ediciones"][codigo]
        # Curiosidades: sección independiente, no es noticia. Solo se ven en su sección, su artículo,
        # el buscador y la página de su agente; no van a portada, «Lo último», temas, hemeroteca, directo ni RSS/sitemap de noticias.
        todos = articulos
        articulos = [a for a in todos if not a.seccion.get("independiente")]
        pre = f"/{ed['prefijo']}" if ed["prefijo"] else ""
        t = codigo  # carpeta de plantillas
        r = ed["rutas"]
        self.env.filters.update(FILTROS_FECHA.get(codigo, FILTROS_FECHA["es"]))
        base_ctx = dict(ed=ed, codigo=codigo, pre=pre, secciones=ed["secciones"], r=r)
        # «Última hora» solo si de verdad lo es: menos de 2 h; si no, la franja no aparece
        base_ctx["ultima_hora"] = articulos[0] if articulos and articulos[0].fecha >= self.ahora - timedelta(hours=2) else None
        # Páginas de servicio (solo edición española): aviso de la Lotería de Navidad en menú y portada
        if codigo == "es":
            import especiales
            base_ctx["loteria"] = especiales.estado_loteria(especiales.cargar_loteria(), self.ahora)
            base_ctx["loterias_cfg"] = especiales.cargar_loterias()
        cache_og = RAIZ / ".cache" / "og"
        hoy_local = self.ahora.date()
        fotos_vistas = set()
        huellas_vistas = []
        for a in todos:
            # En portada y listas, la hora sola solo vale para lo de hoy; lo anterior lleva la fecha
            a.de_hoy = a.fecha.date() == hoy_local
            a.actualizada = bool(a.actualizado and a.actualizado > a.fecha + timedelta(minutes=10))
            preparar_foto(a, self.salida, RAIZ / ".cache" / "img", self.avisos)
            # Una misma foto no se repite: se queda en la noticia más reciente (la lista va de más a menos reciente)
            if a.foto:
                if CM.repetida(a.foto, fotos_vistas, huellas_vistas):
                    self.avisos.append(f"{a.ruta_fuente}: foto repetida en otra noticia más reciente; se busca otra")
                    a.foto = None
                else:
                    CM.registrar(a.foto, fotos_vistas, huellas_vistas)
            if a.video and not CM.video_apto(a, a.video):
                self.avisos.append(f"{a.ruta_fuente}: vídeo sin correspondencia suficiente; oculto hasta revisión")
                a.video = None
            completar_imagenes(a, self.salida, RAIZ / ".cache" / "img", self.avisos, fotos_vistas, huellas_vistas)
            asegurar_foto(a, None, self.salida, RAIZ / ".cache" / "img", self.avisos)
            a.og = generar_og(a, self.salida, cache_og)
            if a.short:
                self.publicar_short(a)

        # Portada, secciones, temas, relacionadas, RSS, directo y páginas de agente muestran solo noticias
        # indexables (más las de hoy, que aún pueden ampliarse). Las demás siguen en su URL, la hemeroteca y
        # el buscador. Auditoría de contenido del 16/12/2026: el revisor de AdSense ve lo que se enlaza.
        completos_todos, completos = todos, articulos
        todos = [a for a in todos if es_indexable(a) or a.de_hoy]
        articulos = [a for a in articulos if es_indexable(a) or a.de_hoy]
        ultimo = articulos[0].fecha if articulos else self.ahora
        por_seccion = {s["slug"]: [a for a in todos if a.seccion["slug"] == s["slug"]] for s in ed["secciones"]}

        # Portada
        actuales = actualidad_portada(articulos, self.ahora)
        destacados = elegir_portada(actuales, self.ahora)
        resto = [a for a in actuales if a not in destacados]
        hoy = self.ahora.date()
        de_hoy = [a for a in actuales if a.fecha.date() == hoy]
        # «Hora a hora»: ventana móvil de 12 h (a las 00:30 «de hoy» quedaba casi vacío)
        ventana = [a for a in actuales if self.ahora - timedelta(hours=12) <= a.fecha]
        horas = {}
        for a in sorted(ventana, key=lambda x: x.fecha):
            horas.setdefault((a.fecha.date(), a.fecha.hour), []).append(a)
        bloques = []
        mapa_banner = BANNER_EN if codigo == "en" else BANNER_ES
        # «Lo último» y las categorías no repiten noticias: lo último va primero y las categorías siguen con lo anterior
        vistas_portada = {id(a) for a in resto[:12]}
        for s in ed["secciones"]:
            if s.get("sin_portada"):
                continue
            lista = [a for a in actuales if a.seccion["slug"] == s["slug"] and a not in destacados and id(a) not in vistas_portada][:PORTADA_POR_SECCION]
            if lista:
                bloques.append((s, lista, mapa_banner.get(s["slug"])))
        ruta_creditos = RAIZ / "static/img/banners/creditos.json"
        creditos_banner = json.loads(ruta_creditos.read_text(encoding="utf-8")) if ruta_creditos.exists() else {}
        agenda_portada = especiales.preparar_agenda(self, ed, articulos)[0][:4] if codigo == "es" else []
        # No se disfraza el archivo de actualidad. Si escasea la actualidad, una
        # sección separada permite navegar por la hemeroteca con fechas reales.
        archivo_portada = [a for a in articulos if a.fecha < self.ahora - timedelta(hours=PORTADA_HORAS)][:6] if len(actuales) < 8 else []
        self.escribir(f"{pre}/", self.render(f"{t}/portada.html", **base_ctx, destacados=destacados, agenda=agenda_portada,
                                               ultima=resto[:12], horas=horas, bloques=bloques, archivo_portada=archivo_portada,
                                               creditos=creditos_banner,
                                               ultimo=ultimo, total_hoy=len(de_hoy)), prioridad="1.0", lastmod=ultimo)

        # Temas (etiquetas): páginas que agrupan la cobertura de un asunto.
        # Son solo una lista de titulares sin texto propio: se enlazan para navegar,
        # pero no se indexan ni van al sitemap (AdSense: contenido de poco valor).
        # Para indexarlas de nuevo hará falta una introducción propia por tema.
        temas: dict = {}
        for a in articulos:
            for e in a.etiquetas:
                clave = slugify(e)
                if clave:
                    temas.setdefault(clave, {"nombre": e, "lista": []})["lista"].append(a)
        self.temas = {k: {"nombre": v["nombre"], "n": len(v["lista"])} for k, v in temas.items()}
        for clave, tema in temas.items():
            self.escribir(f"{pre}/{r['tema']}/{clave}/", self.render(f"{t}/tema.html", **base_ctx, clave=clave,
                                                              tema=tema["nombre"], lista=tema["lista"][:60],
                                                              indexable=False),
                          sitemap=False, prioridad="0.6", lastmod=tema["lista"][0].fecha)

        # Artículos
        mapa = BANNER_EN if codigo == "en" else BANNER_ES
        seccion_nacional = next((s for s in ed["secciones"] if mapa.get(s["slug"]) == "espana"), None)
        veces_etiqueta = Counter(e.lower() for a in articulos for e in set(a.etiquetas))
        veces_todas = Counter(e.lower() for a in todos for e in set(a.etiquetas))
        for a in completos_todos:
            pool = todos if a.seccion.get("independiente") else articulos
            relacionados = relacionados_de(a, pool, por_seccion[a.seccion["slug"]],
                                           veces_todas if a.seccion.get("independiente") else veces_etiqueta)
            suficiente = es_indexable(a)
            nacional, ultimas = columna_lateral(a, actuales, seccion_nacional)
            self.escribir(a.url, self.render(f"{t}/articulo.html", **base_ctx, a=a, relacionados=relacionados,
                                             nacional=nacional, ultimas=ultimas, seccion_nacional=seccion_nacional,
                                             temas=self.temas, extension_suficiente=suficiente),
                          sitemap=suficiente, prioridad="0.8", lastmod=a.actualizado or a.fecha)

        # Secciones con paginación
        n = ed.get("por_pagina", 20)
        for i_sec, s in enumerate(ed["secciones"]):
            lista = por_seccion[s["slug"]]
            total = max(1, math.ceil(len(lista) / n))
            for p in range(1, total + 1):
                ruta = f"{pre}/{r['seccion']}/{s['slug']}/" + (f"{p}/" if p > 1 else "")
                # Páginas de sección: listas de titulares sin texto propio. Fuera del buscador y del sitemap.
                self.escribir(ruta, self.render(f"{t}/seccion.html", **base_ctx, s=s, lista=lista[(p - 1) * n:p * n],
                                                pagina=p, total_paginas=total,
                                                alternos=self.alternos("seccion", i_sec) if p == 1 else []),
                              sitemap=bool(s.get("indexable")) and p == 1,
                              prioridad="0.7" if p == 1 else "0.3",
                              lastmod=lista[(p - 1) * n].fecha if lista else None)
            self.escribir(f"{pre}/{r['seccion']}/{s['slug']}/rss.xml", self.rss(ed, pre, lista[:30], s), sitemap=False)

        # Hemeroteca
        dias: dict = {}
        for a in completos:
            dias.setdefault(a.fecha.date(), []).append(a)
        meses: dict = {}
        for d in sorted(dias, reverse=True):
            meses.setdefault((d.year, d.month), []).append((d, len(dias[d])))
        # La hemeroteca son listas de titulares: fuera del buscador y del sitemap (noindex en la plantilla)
        self.escribir(f"{pre}/{r['hemeroteca']}/", self.render(f"{t}/hemeroteca.html", **base_ctx, meses=meses,
                                                                MESES=MONTHS if codigo == "en" else MESES),
                      sitemap=False)
        for d, lista in dias.items():
            self.escribir(f"{pre}/{r['hemeroteca']}/{d:%Y/%m/%d}/",
                          self.render(f"{t}/dia.html", **base_ctx, dia=d, lista=sorted(lista, key=lambda x: x.fecha)),
                          sitemap=False)

        # Búsqueda (índice de los últimos 3000 artículos)
        indice = [{"t": a.titulo, "e": a.entradilla, "s": a.seccion["nombre"], "u": a.url,
                   "f": a.fecha.strftime("%d/%m/%Y"), "g": a.etiquetas} for a in completos_todos[:3000]]
        (self.salida / pre.lstrip("/") / r["buscar"]).mkdir(parents=True, exist_ok=True)
        (self.salida / pre.lstrip("/") / r["buscar"] / "indice.json").write_text(
            json.dumps(indice, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        self.escribir(f"{pre}/{r['buscar']}/", self.render(f"{t}/buscar.html", **base_ctx), sitemap=False)

        # Directo: vídeo y noticias minuto a minuto (el feed lo refresca el navegador)
        feed = [{"t": a.titulo, "e": a.entradilla, "u": a.url, "s": a.seccion["nombre"], "c": a.seccion["color"],
                 "h": a.fecha_iso, "a": a.autor, "f": a.foto["src_peq"] if a.foto else ""} for a in actuales[:40]]
        (self.salida / pre.lstrip("/") / r["directo"]).mkdir(parents=True, exist_ok=True)
        (self.salida / pre.lstrip("/") / r["directo"] / "feed.json").write_text(
            json.dumps({"generado": self.ahora.isoformat(), "noticias": feed}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8")
        self.escribir(f"{pre}/{r['directo']}/", self.render(f"{t}/directo.html", **base_ctx, lista=actuales[:40],
                                                      seccion_actual="directo"), sitemap=False)  # lleva noindex

        # Equipo: una página general y una por agente
        agentes = cargar_agentes(codigo)
        for ag in agentes:
            ag["seccion_obj"] = next((s for s in ed["secciones"] if s["slug"] == ag["seccion"]), None)
            ag["articulos"] = [a for a in todos if a.agente and a.agente["slug"] == ag["slug"]]
            self.escribir(f"{pre}/{r['equipo']}/{ag['slug']}/", self.render(f"{t}/agente.html", **base_ctx, ag=ag,
                                                                     lista=ag["articulos"][:30],
                                                                     alternos=self.alternos("agente", slug=ag["slug"])),
                          prioridad="0.3", lastmod=ag["articulos"][0].fecha if ag["articulos"] else None)
        self.escribir(f"{pre}/{r['equipo']}/", self.render(f"{t}/equipo.html", **base_ctx, agentes=agentes,
                                                            alternos=self.alternos("equipo")),
                      prioridad="0.3", lastmod=ultimo)

        # Páginas fijas
        for ruta in sorted((RAIZ / "content" / codigo / "paginas").glob("*.md")):
            meta, cuerpo = leer_markdown(ruta)
            cuerpo = self.env.from_string(cuerpo).render(cfg=self.cfg, ed=ed)
            self.escribir(f"{pre}/{ruta.stem}/", self.render(f"{t}/pagina.html", **base_ctx, titulo=meta["titulo"],
                                                              resumen=meta.get("resumen", ""),
                                                              cuerpo=md_a_html(cuerpo), slug=ruta.stem),
                          prioridad="0.2")

        # Ocio: páginas propias, sin alterar portadas, artículos ni el flujo de noticias.
        if codigo == "es":
            from ocio import construir
            construir(self, base_ctx)
            especiales.construir_loteria(self, base_ctx, articulos)
            especiales.construir_loterias(self)
            especiales.construir_agenda(self, base_ctx, ed, articulos)

        # 404, RSS general, sitemap de noticias
        self.escribir(f"{pre}/404.html", self.render(f"{t}/404.html", **base_ctx, ultima=articulos[:5]), sitemap=False)
        self.escribir(f"{pre}/rss.xml", self.rss(ed, pre, articulos[:50]), sitemap=False)
        self.escribir(f"{pre}/sitemap-noticias.xml",
                      self.render("sitemap-noticias.xml", ed=ed,
                                  lista=[a for a in articulos if a.fecha >= self.ahora - timedelta(hours=48)
                                         and es_indexable(a)]),
                      sitemap=False)

    def rss(self, ed: dict, pre: str, lista: list, seccion: dict | None = None) -> str:
        return self.render("rss.xml", ed=ed, pre=pre, lista=lista, seccion=seccion, rfc=format_datetime)

    def finalizar(self):
        self.escribir("/sitemap.xml", self.render("sitemap.xml", paginas=self.paginas_sitemap), sitemap=False)
        noticias = "".join(f"Sitemap: {self.cfg['url']}{'/' + e['prefijo'] if e['prefijo'] else ''}/sitemap-noticias.xml\n"
                           for e in self.cfg["ediciones"].values() if e.get("activa"))
        self.escribir("/robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {self.cfg['url']}/sitemap.xml\n" + noticias,
                      sitemap=False)
        shutil.copytree(RAIZ / "static", self.salida, dirs_exist_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="solo validar artículos")
    ap.add_argument("--out", default=str(RAIZ / "public"))
    args = ap.parse_args()

    cfg = cargar_config()
    tz = ZoneInfo(cfg["zona_horaria"])
    avisos: list[str] = []
    errores: list[str] = []
    ediciones = {c: cargar_articulos(cfg, c, tz, avisos, errores)
                 for c, e in cfg["ediciones"].items() if e.get("activa")}

    for a in avisos:
        print("aviso:", a)
    for e in errores:
        print("ERROR:", e)
    pendientes = [k for k, v in cfg["titular"].items() if "pendiente" in str(v)]
    if pendientes:
        print("aviso: faltan datos del titular en config/site.yaml:", ", ".join(pendientes))
    if args.check:
        # Rigor: la hora de publicación no puede ser posterior al momento real
        futuras = [a for a in avisos if "fecha en el futuro" in a]
        ahora_tz = datetime.now(tz)
        for v in ediciones.values():
            for art in v:
                if art.fecha > ahora_tz + timedelta(minutes=2):
                    futuras.append(f"{art.ruta_fuente}: fecha {art.fecha:%H:%M} posterior a la hora actual {ahora_tz:%H:%M}")
        for f in futuras:
            print("ERROR:", f.replace("aviso: ", ""), "(usa la hora real: TZ=Europe/Madrid date +%Y-%m-%dT%H:%M:00%:z)")
        errores += futuras
        total = sum(len(v) for v in ediciones.values())
        print(f"{total} artículos válidos, {len(errores)} con errores")
        return 1 if errores else 0

    final = Path(args.out).resolve()
    temporal = final.with_name(final.name + ".nuevo")
    shutil.rmtree(temporal, ignore_errors=True)
    temporal.mkdir(parents=True)
    global _LIMITE_RED, _RESTANTES_RED
    _LIMITE_RED = time.monotonic() + 75
    _RESTANTES_RED = 48
    c = Constructor(cfg, temporal)
    for codigo, arts in ediciones.items():
        c.edicion(codigo, arts)
    c.finalizar()
    for a in c.avisos:
        print("aviso:", a)
    # Cambio casi atómico: la web nunca queda a medio construir
    viejo = final.with_name(final.name + ".viejo")
    shutil.rmtree(viejo, ignore_errors=True)
    if final.exists():
        final.rename(viejo)
    temporal.rename(final)
    shutil.rmtree(viejo, ignore_errors=True)
    print(f"web construida en {final}: " + ", ".join(f"{k}={len(v)} artículos" for k, v in ediciones.items())
          + (f" ({len(errores)} omitidos por errores)" if errores else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

