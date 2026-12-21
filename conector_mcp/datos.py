"""Lectura de la información pública de NewTimes.news para el conector MCP.

Solo usa la biblioteca estándar y solo lee lo que la web ya publica:
  - <edición>/buscar/indice.json   (es)  ·  /en/search/indice.json  (en)
  - <edición>/directo/feed.json    (es)  ·  /en/live/feed.json      (en)
  - la página HTML de cada noticia (cuerpo, fuentes y metadatos)

La «fuente» puede ser la carpeta de la web construida (/srv/newtimes/public en el
VPS, sin pasar por la red) o la URL pública (https://newtimes.news).
"""
from __future__ import annotations

import json
import re
import time
import unicodedata
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

SITIO = "https://newtimes.news"

EDICIONES = {
    "es": {"prefijo": "", "buscar": "buscar", "directo": "directo", "nombre": "Edición en español"},
    "en": {"prefijo": "/en", "buscar": "search", "directo": "live", "nombre": "English edition"},
}

AGENTE = "NewTimesMCP/1.0 (+https://newtimes.news)"
CACHE_SEGUNDOS = 120  # la web se reconstruye cada pocos minutos


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", texto.lower()).strip()


PALABRAS_VACIAS = set("""a al ante con de del el en la las lo los para por que se sin sobre su sus un una uno unos y o
the of and to in on for with at by from an is are was""".split())


class Fuente:
    """Lee archivos de la web construida, desde disco o por HTTPS."""

    def __init__(self, origen: str | None = None, sitio: str = SITIO):
        self.origen = origen or sitio
        self.sitio = sitio.rstrip("/")
        self.es_local = not self.origen.startswith(("http://", "https://"))
        self._cache: dict[str, tuple[float, object]] = {}

    def leer(self, ruta: str) -> str:
        """ruta: camino web, p. ej. «/buscar/indice.json» o «/2026/12/20/slug/»."""
        if not ruta.startswith("/") or ".." in ruta.split("/"):
            raise ValueError(f"ruta no válida: {ruta}")
        if ruta.endswith("/"):
            ruta += "index.html"
        if self.es_local:
            return (Path(self.origen) / ruta.lstrip("/")).read_text(encoding="utf-8")
        peticion = urllib.request.Request(self.origen.rstrip("/") + ruta, headers={"User-Agent": AGENTE})
        with urllib.request.urlopen(peticion, timeout=15) as r:
            return r.read().decode("utf-8")

    def json(self, ruta: str):
        ahora = time.monotonic()
        guardado = self._cache.get(ruta)
        if guardado and ahora - guardado[0] < CACHE_SEGUNDOS:
            return guardado[1]
        datos = json.loads(self.leer(ruta))
        self._cache[ruta] = (ahora, datos)
        return datos

    def url(self, ruta: str) -> str:
        return self.sitio + ruta


def _edicion(edicion: str) -> dict:
    if edicion not in EDICIONES:
        raise ValueError("edición desconocida: usa «es» o «en»")
    return EDICIONES[edicion]


def _ficha(fuente: Fuente, d: dict, edicion: str) -> dict:
    return {"id": d["u"], "titulo": d.get("t", ""), "entradilla": d.get("e", ""), "seccion": d.get("s", ""),
            "fecha": d.get("h") or d.get("f", ""), "autor": d.get("a", ""), "etiquetas": d.get("g", []),
            "edicion": edicion, "url": fuente.url(d["u"])}


def indice(fuente: Fuente, edicion: str) -> list[dict]:
    ed = _edicion(edicion)
    return fuente.json(f"{ed['prefijo']}/{ed['buscar']}/indice.json")


def ultimas(fuente: Fuente, edicion: str = "es", seccion: str | None = None, limite: int = 10) -> list[dict]:
    """Últimas noticias de una edición, opcionalmente de una sección (por nombre, sin importar tildes)."""
    limite = max(1, min(int(limite), 50))
    ed = _edicion(edicion)
    if not seccion:
        # el feed del directo trae hora y autor; si falta, se usa el índice
        try:
            feed = fuente.json(f"{ed['prefijo']}/{ed['directo']}/feed.json")["noticias"]
            return [_ficha(fuente, d, edicion) for d in feed[:limite]]
        except (OSError, KeyError, ValueError):
            pass
    buscada = normalizar(seccion or "").replace(" ", "")
    lista = [d for d in indice(fuente, edicion)
             if not buscada or buscada in normalizar(d.get("s", "")).replace(" ", "")]
    return [_ficha(fuente, d, edicion) for d in lista[:limite]]


def secciones(fuente: Fuente, edicion: str = "es") -> list[dict]:
    cuenta: dict[str, int] = {}
    for d in indice(fuente, edicion):
        cuenta[d.get("s", "")] = cuenta.get(d.get("s", ""), 0) + 1
    return [{"seccion": s, "noticias_en_indice": n} for s, n in sorted(cuenta.items(), key=lambda x: -x[1]) if s]


def buscar(fuente: Fuente, consulta: str, edicion: str | None = None, limite: int = 10) -> list[dict]:
    """Busca en titulares, etiquetas y entradillas. Sin edición, busca en las dos."""
    limite = max(1, min(int(limite), 50))
    terminos = [t for t in normalizar(consulta).split() if t not in PALABRAS_VACIAS] or normalizar(consulta).split()
    if not terminos:
        return []
    frase = " ".join(terminos)
    resultados = []
    for ed in ([edicion] if edicion else list(EDICIONES)):
        for pos, d in enumerate(indice(fuente, ed)):
            titulo, etiquetas = normalizar(d.get("t", "")), normalizar(" ".join(d.get("g", [])))
            texto = normalizar(d.get("e", "")) + " " + normalizar(d.get("s", ""))
            puntos = 0.0
            for t in terminos:
                if re.search(rf"\b{re.escape(t)}", titulo):
                    puntos += 3
                elif re.search(rf"\b{re.escape(t)}", etiquetas):
                    puntos += 2
                elif re.search(rf"\b{re.escape(t)}", texto):
                    puntos += 1
                else:
                    puntos -= 1.5  # cada término ausente penaliza
            if puntos <= 0:
                continue
            if len(terminos) > 1 and frase in titulo + " " + etiquetas:
                puntos += 3
            puntos -= pos * 0.002  # a igualdad, lo más reciente primero
            resultados.append((puntos, _ficha(fuente, d, ed)))
    resultados.sort(key=lambda x: -x[0])
    return [r for _, r in resultados[:limite]]


class _LectorArticulo(HTMLParser):
    """Saca el texto del cuerpo, las fuentes y los metadatos de la página de una noticia."""

    IGNORAR = {"script", "style", "figure", "aside", "ins", "noscript", "iframe", "svg"}
    BLOQUES = {"p", "h2", "h3", "h4", "li", "blockquote", "tr", "table", "ul", "ol"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, list[str]] = {}
        self.titulo = ""
        self.entradilla = ""
        self.autor = ""
        self.partes: list[str] = []
        self.fuentes: list[dict] = []
        self._pila: list[str] = []      # marcas de contexto por etiqueta abierta
        self._ignorar = 0
        self._captura: str | None = None
        self._texto: list[str] = []
        self._fuente: dict | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        clase = a.get("class") or ""
        if tag == "meta" and a.get("content") is not None:
            clave = a.get("property") or a.get("name")
            if clave:
                self.meta.setdefault(clave, []).append(a["content"])
            return
        if tag in ("br", "img", "hr", "input", "link", "source"):
            return
        marca = ""
        if "articulo__cuerpo" in clase:
            marca = "cuerpo"
        elif clase.split() and clase.split()[0] == "fuentes" and tag == "aside":
            marca = "fuentes"
        elif "articulo__titulo" in clase:
            self._captura, self._texto = "titulo", []
        elif "articulo__autor" in clase and tag == "a" and not self.autor:
            self._captura, self._texto = "autor", []
        elif "articulo__entradilla" in clase:
            self._captura, self._texto = "entradilla", []
        en_zona = "cuerpo" in self._pila or "fuentes" in self._pila
        if en_zona and (tag in self.IGNORAR or "anuncio" in clase):
            marca = "ignorar"
            self._ignorar += 1
        self._pila.append(marca)
        if "cuerpo" in self._pila and not self._ignorar:
            if tag in self.BLOQUES:
                self.partes.append("\n\n" if tag not in ("li", "tr") else "\n- ")
            if tag in ("h2", "h3", "h4"):
                self.partes.append("## ")
        if "fuentes" in self._pila and not self._ignorar:
            if tag == "li":
                self._fuente = {"medio": "", "titulo": "", "url": ""}
            elif tag == "span" and "fuentes__medio" in clase and self._fuente is not None:
                self._captura, self._texto = "medio", []
            elif tag == "a" and self._fuente is not None:
                self._fuente["url"] = a.get("href", "")
                self._captura, self._texto = "enlace", []

    def handle_endtag(self, tag):
        if tag in ("br", "img", "hr", "input", "link", "source", "meta"):
            return
        if self._captura:
            texto = " ".join("".join(self._texto).split())
            if self._captura == "titulo" and tag == "h1":
                self.titulo, self._captura = texto, None
            elif self._captura == "autor" and tag == "a":
                self.autor, self._captura = texto, None
            elif self._captura == "entradilla" and tag == "p":
                self.entradilla, self._captura = texto, None
            elif self._captura == "medio" and tag == "span":
                self._fuente["medio"], self._captura = texto, None
            elif self._captura == "enlace" and tag == "a":
                self._fuente["titulo"], self._captura = texto, None
        if "fuentes" in self._pila and tag == "li" and self._fuente is not None:
            if self._fuente.get("url"):
                self.fuentes.append(self._fuente)
            self._fuente = None
        if self._pila:
            marca = self._pila.pop()
            if marca == "ignorar":
                self._ignorar -= 1

    def handle_data(self, data):
        if self._captura:
            self._texto.append(data)
        if "cuerpo" in self._pila and not self._ignorar:
            self.partes.append(data)

    def texto(self) -> str:
        t = "".join(self.partes)
        t = re.sub(r"[ \t\r\f\v]+", " ", t)
        t = re.sub(r" *\n *", "\n", t)
        return re.sub(r"\n{3,}", "\n\n", t).strip()


def ruta_de(identificador: str) -> str:
    """Acepta el id que devuelve «buscar» (la ruta) o la URL completa de la noticia."""
    identificador = (identificador or "").strip()
    if identificador.startswith(("http://", "https://")):
        u = urlparse(identificador)
        if u.netloc.removeprefix("www.") != urlparse(SITIO).netloc:
            raise ValueError("solo se pueden leer noticias de newtimes.news")
        identificador = u.path
    if not re.fullmatch(r"(/en)?/\d{4}/\d{2}/\d{2}/[a-z0-9-]+/?", identificador):
        raise ValueError("id no válido: usa el id que devuelve «search» (p. ej. /2026/12/20/titular/)")
    return identificador if identificador.endswith("/") else identificador + "/"


def leer_noticia(fuente: Fuente, identificador: str) -> dict:
    ruta = ruta_de(identificador)
    lector = _LectorArticulo()
    lector.feed(fuente.leer(ruta))
    m = lector.meta
    return {
        "id": ruta,
        "titulo": lector.titulo or (m.get("og:title") or [""])[0],
        "entradilla": lector.entradilla,
        "texto": lector.texto(),
        "url": fuente.url(ruta),
        "edicion": "en" if ruta.startswith("/en/") else "es",
        "seccion": (m.get("article:section") or [""])[0],
        "autor": lector.autor,
        "publicada": (m.get("article:published_time") or [""])[0],
        "actualizada": (m.get("article:modified_time") or [""])[0],
        "etiquetas": m.get("article:tag", []),
        "fuentes": lector.fuentes,
    }
