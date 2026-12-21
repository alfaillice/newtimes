#!/usr/bin/env python3
"""Control de fotografías efectivamente publicadas. Solo lectura, sin IA."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import re
import sys
import urllib.request
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import control_medios as CM


class Fotos(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.figura = None
        self.en_pie = False
        self.fotos = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "figure" and "articulo__foto" in d.get("class", "").split():
            self.figura = {"src": "", "alt": "", "pie": ""}
        elif self.figura is not None:
            if tag == "img" and not self.figura["src"]:
                self.figura.update(src=d.get("src", ""), alt=d.get("alt", ""))
            elif tag == "figcaption":
                self.en_pie = True

    def handle_data(self, data):
        if self.en_pie and self.figura is not None:
            self.figura["pie"] += " " + data

    def handle_endtag(self, tag):
        if tag == "figcaption":
            self.en_pie = False
        elif tag == "figure" and self.figura is not None:
            if self.figura["src"]:
                self.fotos.append(self.figura)
            self.figura = None
            self.en_pie = False


def clave_foto(url, pagina):
    p = urlsplit(urljoin(pagina, url))
    # La misma foto optimizada por el constructor a 640 y 1200 px.
    ruta = re.sub(r"-(?:640|1200)(?=\.[a-zA-Z0-9]+$)", "", p.path)
    return p.netloc.lower() + ruta


def revisar(paginas):
    """Recibe URL y HTML de cada noticia; no confunde el lateral con su foto."""
    usadas = defaultdict(set)
    genericas = []
    sin_foto = []
    for url, html in paginas:
        parser = Fotos()
        parser.feed(html)
        if not parser.fotos:
            sin_foto.append(url)
        for f in parser.fotos:
            usadas[clave_foto(f["src"], url)].add(url)
            if CM.recurso_generico(f):
                genericas.append(url)
    return {
        "repetidas": {k: sorted(v) for k, v in usadas.items() if len(v) > 1},
        "genericas": sorted(set(genericas)),
        "sin_foto": sin_foto,
    }


def pedir(url):
    pet = urllib.request.Request(url, headers={"User-Agent": "NewTimes-auditoria-fotos/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(pet, timeout=12) as r:
        return r.read().decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://newtimes.news")
    ap.add_argument("--por-edicion", type=int, default=15)
    a = ap.parse_args()
    base = a.base.rstrip("/")
    urls = []
    errores = []
    for pref in ("", "/en"):
        try:
            xml = ElementTree.fromstring(pedir(base + pref + "/rss.xml"))
            noticias = [x.findtext("link") for x in xml.findall(".//item")[:max(1, min(a.por_edicion, 50))]]
            noticias = [x for x in noticias if x and urlsplit(x).netloc == urlsplit(base).netloc]
            if not noticias:
                errores.append(pref or "/")
            urls.extend(noticias)
        except (OSError, ValueError, ElementTree.ParseError):
            errores.append(pref or "/")
    def carga(url):
        try:
            return url, pedir(url)
        except OSError:
            return url, None
    with ThreadPoolExecutor(max_workers=5) as pool:
        paginas = list(pool.map(carga, dict.fromkeys(urls)))
    errores.extend(u for u, h in paginas if h is None)
    resultado = revisar((u, h) for u, h in paginas if h is not None)
    print(f"Noticias leídas: {len(paginas)-sum(h is None for _, h in paginas)}/{len(paginas)}")
    for k, noticias in resultado["repetidas"].items():
        print(f"FOTO REPETIDA: {k}: {len(noticias)} noticias")
        for u in noticias:
            print("  ", u)
    for u in resultado["genericas"]:
        print("FOTO GENÉRICA:", u)
    for u in resultado["sin_foto"]:
        print("SIN FOTO EDITORIAL:", u)
    for u in errores:
        print("ERROR DE LECTURA:", u)
    return int(bool(resultado["repetidas"] or resultado["genericas"] or resultado["sin_foto"] or errores))


if __name__ == "__main__":
    sys.exit(main())
