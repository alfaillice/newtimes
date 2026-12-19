"""Portadas visibles: evidencia de prominencia, nunca prueba de veracidad."""
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

PORTADAS = {
    "okdiario.com": ("OKDiario", "https://okdiario.com/", 1),
    "larazon.es": ("La Razón", "https://www.larazon.es/", 2),
    "elmundo.es": ("El Mundo", "https://www.elmundo.es/", 2),
}
MAX_POSICION = 24
EXCLUIR = re.compile(r"/(?:opinion|editorial|blogs?|juegos|pasatiempos|uestudio|publicidad|horoscopo|directo|compras|ofertas|motor-de-busqueda)/|(?:-directo|/directo)\.html", re.I)


def dominio(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def articulo(url, medio):
    if dominio(url) != medio or urlsplit(url).scheme != "https" or EXCLUIR.search(urlsplit(url).path):
        return False
    ruta = urlsplit(url).path
    if medio == "okdiario.com":
        return bool(re.search(r"-\d{5,}/?$", ruta))
    if medio == "larazon.es":
        return bool(re.search(r"_\d{8}[a-f0-9]+\.html$", ruta))
    if medio == "elmundo.es":
        return bool(re.search(r"/\d{4}/\d{2}/\d{2}/[a-f0-9]+\.html$", ruta))
    return False


class Titulares(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ancla = ""
        self.heading = None
        self.href = ""
        self.partes = []
        self.encontrados = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.ancla = dict(attrs).get("href", "")
            if self.heading and not self.href:
                self.href = self.ancla
        elif tag in ("h2", "h3"):
            self.heading = tag
            self.href = self.ancla
            self.partes = []

    def handle_data(self, datos):
        if self.heading:
            self.partes.append(datos)

    def handle_endtag(self, tag):
        if tag == self.heading:
            titulo = " ".join(" ".join(self.partes).split())
            if self.href and len(titulo) >= 25:
                self.encontrados.append((titulo, self.href))
            self.heading = None
        elif tag == "a":
            self.ancla = ""


def extraer(pagina, dominio_medio, observada):
    medio, base, prioridad = PORTADAS[dominio_medio]
    if isinstance(pagina, bytes):
        m = re.search(rb"charset\s*=\s*[\"']?([\w-]+)", pagina[:12000], re.I)
        charset = m.group(1).decode("ascii") if m else "utf-8"
        try:
            pagina = pagina.decode(charset, "replace")
        except LookupError:
            pagina = pagina.decode("utf-8", "replace")
    p = Titulares()
    p.feed(pagina)
    salida, vistos = [], set()
    for titulo, href in p.encontrados:
        url = urljoin(base, href).split("#", 1)[0].split("?", 1)[0]
        if url in vistos or not articulo(url, dominio_medio):
            continue
        vistos.add(url)
        salida.append({"titulo": titulo, "url": url, "medio": medio, "seccion": "general",
            "resumen": "", "portada": {"url": base, "posicion": len(salida)+1,
            "observada": observada, "prioridad": prioridad}})
        if len(salida) >= MAX_POSICION:
            break
    return salida
