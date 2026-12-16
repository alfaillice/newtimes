#!/usr/bin/env python3
"""Auditoría de licencias de las imágenes y vídeos publicados (16/12/2026).

Lee cada página de noticia construida (ES y EN) y clasifica cada foto y cada vídeo corto por su crédito:
acreditada (Commons libre, propia, material de prensa, uso oficial, fotograma del vídeo insertado,
viñeta de NewTimes) o no acreditada (foto del medio fuente, URL sin autor ni licencia).

Uso:  python3 redaccion/servidor/auditar_imagenes.py /srv/newtimes/public [--csv salida.csv]
"""
import argparse
import csv
import html
import re
import sys
from collections import Counter
from pathlib import Path

FIGURA = re.compile(r"<figure[^>]*>(.*?)</figure>", re.S)
IMG = re.compile(r'<img[^>]+src="([^"]+)"')
CREDITO = re.compile(r'<span class="credito">(.*?)</span>', re.S)
SHORT = re.compile(r'<p class="short__creditos">(.*?)</p>', re.S)
VIDEO = re.compile(r'<source[^>]+src="(/v/[^"]+)"|<video[^>]+src="([^"]+)"')
LIBRES = ("CC0", "CC BY", "CC BY-SA", "Dominio público", "Public domain", "Licencia Pexels", "Pexels licence",
          "Licencia Unsplash", "Unsplash licence")
NO_ACREDITADAS = {"imagen-de-fuente", "sin-credito", "sin-licencia", "video-con-fotos-de-fuente"}


def texto(fragmento: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragmento))).strip()


def clase(c: str) -> str:
    if not c:
        return "sin-credito"
    if "imagen de la fuente" in c or "source image" in c:
        return "imagen-de-fuente"
    if "Viñeta de NewTimes" in c or "NewTimes.news cartoon" in c:
        return "vineta-newtimes"
    if "generada por ordenador" in c or "computer-generated" in c:
        return "generada-propia"
    if "vídeo oficial" in c or "official video" in c:
        return "fotograma-youtube"
    if "Material de prensa" in c or "Press material" in c:
        return "kit-de-prensa"
    if "Uso libre con atribución" in c or "Free use with attribution" in c:
        return "uso-oficial"
    if c.rstrip().endswith("NewTimes.news"):
        return "propia"
    if any(x in c for x in LIBRES):
        return "libre"
    return "sin-licencia"


def piezas(publico: Path):
    for f in sorted(publico.rglob("index.html")):
        rel = str(f.parent.relative_to(publico))
        if not re.match(r"^(en/)?\d{4}/\d{2}/\d{2}/", rel):
            continue
        t = f.read_text(encoding="utf-8", errors="ignore")
        art = t.split("<article", 1)[-1].split("</article>", 1)[0]
        for n, fig in enumerate(FIGURA.findall(art)):
            m = IMG.search(fig)
            if not m:
                continue
            cr = CREDITO.search(fig)
            c = texto(cr.group(1)) if cr else ""
            yield {"pagina": f"/{rel}/", "tipo": "foto principal" if n == 0 else "foto", "src": m.group(1),
                   "credito": c, "clase": clase(c)}
        s = SHORT.search(art)
        if s:
            c = texto(s.group(1))
            v = [a or b for a, b in VIDEO.findall(art)]
            yield {"pagina": f"/{rel}/", "tipo": "video", "src": v[0] if v else "", "credito": c,
                   "clase": "video-con-fotos-de-fuente" if ("imagen de la fuente" in c or "source image" in c) else "video-libre"}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("publico", type=Path)
    p.add_argument("--csv", type=Path, help="escribe aquí las piezas no acreditadas")
    a = p.parse_args()
    filas = list(piezas(a.publico))
    print(f"{len({r['pagina'] for r in filas})} noticias, {len(filas)} piezas")
    for (tipo, c), n in sorted(Counter((r["tipo"], r["clase"]) for r in filas).items()):
        print(f"  {tipo:15} {c:28} {n}")
    malas = [r for r in filas if r["clase"] in NO_ACREDITADAS]
    print(f"No acreditadas: {len(malas)} en {len({r['pagina'] for r in malas})} noticias")
    if a.csv:
        with a.csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["pagina", "tipo", "src", "credito", "clase"])
            w.writeheader()
            w.writerows(malas)
    return 0


if __name__ == "__main__":
    sys.exit(main())
