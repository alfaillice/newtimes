"""Viñetas de NewTimes.news: recuperación de ilustraciones propias ya existentes.

Desde el 19/12/2026 se desactiva la creación automática. Cuando no hay fotografía
con licencia, el constructor puede mostrar el dibujo de IA ya guardado localmente
o el pictograma de sección que ya exista en la caché de esa noticia. No genera
dibujos nuevos, no solicita servicios externos ni añade entradas a la cola.
Recuperar tamaños de un dibujo o JPEG existente es una operación local.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
VINETAS_DIR = Path(os.environ.get("NEWTIMES_VINETAS", "/srv/newtimes/vinetas"))
if not VINETAS_DIR.parent.exists():
    VINETAS_DIR = RAIZ / ".cache" / "vinetas"
VERSION = "v2"  # cambiarla obliga a redibujar todas las viñetas
W, H = 1200, 800
TINTA = (17, 17, 17)
AMARILLO = (255, 222, 89)
# Lienzo del dibujo: 400x300 unidades, que se pintan en la caja central de la viñeta
LIENZO_W, LIENZO_H = 400, 300
CAJA = (260, 120, 940, 630)  # x1, y1, x2, y2 en píxeles
TIPOS = {"rect", "elipse", "poligono", "linea", "texto"}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

# Secciones de la edición inglesa con el mismo dibujo que la española
SECCION_EQUIVALENTE = {"spain": "espana", "world": "internacional", "business": "economia", "society": "sociedad",
                       "science-health": "ciencia-salud", "technology": "tecnologia", "culture": "cultura",
                       "sport": "deportes", "sports": "deportes", "curiosities": "curiosidades", "lotteries": "loterias"}


def _r(x1, y1, x2, y2, c, **k):
    return {"t": "rect", "p": [x1, y1, x2, y2], "c": c, **k}


def _e(x1, y1, x2, y2, c, **k):
    return {"t": "elipse", "p": [x1, y1, x2, y2], "c": c, **k}


def _pol(pts, c, **k):
    return {"t": "poligono", "p": pts, "c": c, **k}


def _l(pts, g=6, c="#111111"):
    return {"t": "linea", "p": pts, "g": g, "c": c}


# Pictogramas fijos por sección (lienzo 400x300). Formas genéricas: edificios, objetos y siluetas, nunca caras.
DIBUJOS = {
    "espana": [  # fachada con columnas y bandera
        _pol([[60, 120], [200, 40], [340, 120]], "#f4efe6"), _r(70, 120, 330, 140, "#e8e0d2"),
        *[_r(90 + i * 60, 140, 110 + i * 60, 250, "#f4efe6") for i in range(4)],
        _r(50, 250, 350, 275, "#d9cfbd"), _l([[200, 40], [200, 5]], 5),
        _r(200, 5, 250, 17, "#c60b1e"), _r(200, 17, 250, 29, "#ffc400"), _r(200, 29, 250, 41, "#c60b1e")],
    "internacional": [  # globo terráqueo
        _e(95, 20, 305, 230, "#4aa3df"), _pol([[150, 60], [200, 50], [215, 90], [180, 120], [140, 100]], "#6cc24a"),
        _pol([[220, 130], [270, 120], [285, 170], [240, 200], [215, 170]], "#6cc24a"),
        _pol([[120, 150], [160, 140], [170, 180], [135, 195]], "#6cc24a"),
        _l([[95, 125], [305, 125]], 4), _l([[200, 20], [200, 230]], 4), _r(185, 230, 215, 260, "#8a8a8a"),
        _r(140, 260, 260, 280, "#5b5b5b")],
    "economia": [  # gráfico de barras que sube y monedas
        _r(60, 200, 110, 270, "#f2c14e"), _r(130, 160, 180, 270, "#f2c14e"), _r(200, 110, 250, 270, "#f2c14e"),
        _r(270, 60, 320, 270, "#f2c14e"), _l([[50, 270], [350, 270]], 7),
        _l([[60, 180], [150, 130], [220, 90], [330, 30]], 8, "#d7263d"), _pol([[315, 20], [345, 25], [330, 50]], "#d7263d"),
        _e(330, 200, 380, 250, "#ffd23f"), _e(345, 180, 395, 230, "#ffd23f")],
    "sociedad": [  # siluetas de personas
        *[s for i, (x, c) in enumerate(((90, "#ef8354"), (200, "#4f5d75"), (310, "#2d9cdb")))
          for s in (_e(x - 30, 60 + (i % 2) * 20, x + 30, 120 + (i % 2) * 20, c),
                    _pol([[x - 50, 270], [x - 40, 150 + (i % 2) * 20], [x + 40, 150 + (i % 2) * 20], [x + 50, 270]], c))]],
    "ciencia-salud": [  # matraz con burbujas y átomo
        _pol([[170, 40], [230, 40], [230, 120], [300, 260], [100, 260], [170, 120]], "#e9f5f2"),
        _pol([[140, 180], [260, 180], [300, 260], [100, 260]], "#2ec4b6"), _r(160, 25, 240, 45, "#cfd8dc"),
        _e(180, 200, 200, 220, "#ffffff"), _e(220, 215, 235, 230, "#ffffff"), _e(200, 160, 212, 172, "#ffffff"),
        _e(290, 40, 390, 80, None, g=4), _e(320, 10, 360, 110, None, g=4), _e(332, 52, 348, 68, "#d7263d")],
    "tecnologia": [  # portátil y móvil
        _r(70, 60, 300, 210, "#2b2d42"), _r(85, 75, 285, 195, "#5bc0eb"), _pol([[40, 210], [330, 210], [350, 245], [20, 245]], "#c0c4cc"),
        _r(300, 120, 370, 260, "#2b2d42"), _r(308, 132, 362, 240, "#9bc53d"), _e(328, 244, 342, 256, "#c0c4cc"),
        _l([[110, 110], [180, 110]], 5, "#ffffff"), _l([[110, 140], [240, 140]], 5, "#ffffff")],
    "cultura": [  # claqueta y libro
        _r(60, 110, 240, 260, "#2b2d42"), _pol([[60, 70], [240, 40], [246, 80], [64, 110]], "#f4f4f4"),
        *[_pol([[80 + i * 40, 67], [100 + i * 40, 64], [92 + i * 40, 104], [72 + i * 40, 107]], "#2b2d42") for i in range(4)],
        _pol([[250, 150], [320, 130], [390, 150], [390, 260], [320, 240], [250, 260]], "#f7b267"),
        _l([[320, 130], [320, 240]], 5)],
    "deportes": [  # balón con líneas de velocidad
        _e(150, 60, 330, 240, "#ffffff"), _pol([[240, 110], [270, 130], [260, 165], [220, 165], [210, 130]], "#111111"),
        _l([[240, 110], [240, 70]], 4), _l([[270, 130], [315, 115]], 4), _l([[260, 165], [290, 205]], 4),
        _l([[220, 165], [190, 205]], 4), _l([[210, 130], [165, 115]], 4),
        _l([[30, 110], [120, 110]], 6), _l([[50, 150], [130, 150]], 6), _l([[30, 190], [120, 190]], 6)],
    "curiosidades": [  # lupa e interrogación
        _e(90, 40, 250, 200, "#bde0fe", g=10), _l([[230, 180], [330, 280]], 22, "#8d5524"),
        {"t": "texto", "p": [170, 120], "texto": "?", "tam": 110, "c": "#111111"}],
    "loterias": [  # bolas de lotería
        _e(80, 80, 200, 200, "#ffd23f"), _e(200, 120, 320, 240, "#ef476f"), _e(160, 20, 260, 120, "#06d6a0"),
        {"t": "texto", "p": [140, 140], "texto": "7", "tam": 60, "c": "#111111"},
        {"t": "texto", "p": [260, 180], "texto": "22", "tam": 50, "c": "#111111"}],
}
DIBUJOS["_"] = [  # periódico (cualquier otra sección)
    _r(80, 40, 320, 270, "#ffffff"), _r(100, 60, 300, 95, "#2b2d42"), _r(100, 110, 190, 190, "#bde0fe"),
    *[_l([[205, 115 + i * 22], [300, 115 + i * 22]], 5) for i in range(4)],
    *[_l([[100, 210 + i * 20], [300, 210 + i * 20]], 5) for i in range(3)]]


def clave_de(ruta_fuente: str) -> str:
    return hashlib.sha1(str(ruta_fuente).encode()).hexdigest()[:16]


def dibujo_ia(ruta_fuente: str) -> dict | None:
    """El dibujo hecho con IA para esa noticia, si ya existe y es válido."""
    f = VINETAS_DIR / f"{clave_de(ruta_fuente)}.json"
    try:
        datos = json.loads(f.read_text(encoding="utf-8"))
        return datos if validar(datos.get("formas")) else None
    except Exception:  # noqa: BLE001
        return None


def _json_atomico(path: Path, datos):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        f.write(json.dumps(datos, ensure_ascii=False))
        temporal = Path(f.name)
    temporal.replace(path)


@contextmanager
def bloqueo_cola():
    VINETAS_DIR.mkdir(parents=True, exist_ok=True)
    with (VINETAS_DIR / "pendientes.lock").open("a+b") as f:
        try:
            import fcntl
        except ImportError:  # pruebas locales en Windows; el VPS es Linux
            yield
            return
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def leer_cola():
    f = VINETAS_DIR / "pendientes.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def limpiar_cola():
    # No conservar la copia inicial de pendientes: mezclar con las entradas añadidas por build.
    with bloqueo_cola():
        datos = leer_cola()
        for clave in list(datos):
            if (VINETAS_DIR / f"{clave}.json").exists():
                datos.pop(clave)
        _json_atomico(VINETAS_DIR / "pendientes.json", datos)
        return len(datos)


def pendiente(art) -> None:
    """Apunta la noticia y conserva las entradas de la otra copia del repositorio."""
    try:
        with bloqueo_cola():
            datos = leer_cola()
            clave = clave_de(art.ruta_fuente)
            if clave not in datos and not (VINETAS_DIR / f"{clave}.json").exists():
                datos[clave] = {"ruta": str(art.ruta_fuente), "titulo": art.titulo, "entradilla": art.entradilla,
                                "seccion": art.seccion.get("nombre", ""), "edicion": art.edicion,
                                "fecha": art.fecha_iso}
                _json_atomico(VINETAS_DIR / "pendientes.json", datos)
    except Exception:  # noqa: BLE001 — sin cola, se queda la ilustración local
        pass


def validar(formas) -> bool:
    if not isinstance(formas, list) or not 3 <= len(formas) <= 60:
        return False
    for f in formas:
        if not isinstance(f, dict) or f.get("t") not in TIPOS:
            return False
        c = f.get("c")
        if c is not None and not (isinstance(c, str) and HEX.match(c)):
            return False
        p = f.get("p")
        if f["t"] in ("rect", "elipse"):
            if not (isinstance(p, list) and len(p) == 4 and all(isinstance(v, (int, float)) for v in p)):
                return False
        elif f["t"] == "texto":
            if not (isinstance(p, list) and len(p) == 2) or len(str(f.get("texto", ""))) > 4:
                return False
        elif not (isinstance(p, list) and len(p) >= 2 and all(isinstance(q, list) and len(q) == 2 for q in p)):
            return False
        puntos = p if f["t"] in ("rect", "elipse", "texto") else [v for q in p for v in q]
        if len(puntos) > 400 or any(type(v) not in (int, float) or not math.isfinite(v) or not -20 <= v <= 420 for v in puntos):
            return False
        for campo, limite in (("g", 40), ("tam", 140)):
            if campo in f and (type(f[campo]) not in (int, float) or not math.isfinite(f[campo]) or not 1 <= f[campo] <= limite):
                return False
    return True


def _rgb(c: str | None, defecto=None):
    if not c:
        return defecto
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _mezcla(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _fuente(tam: int):
    from PIL import ImageFont
    for ruta in (RAIZ / "assets/og/Inter-SemiBold.otf", Path("/usr/share/fonts/opentype/inter/Inter-Bold.otf"),
                 Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if ruta.exists():
            return ImageFont.truetype(str(ruta), tam)
    return ImageFont.load_default()


def _pintar(d, formas: list, desplaza=(0, 0), sombra=False) -> None:
    x0, y0, x1, y1 = CAJA
    e = min((x1 - x0) / LIENZO_W, (y1 - y0) / LIENZO_H)
    ox = x0 + ((x1 - x0) - LIENZO_W * e) / 2 + desplaza[0]
    oy = y0 + ((y1 - y0) - LIENZO_H * e) / 2 + desplaza[1]

    def P(x, y):
        return (ox + max(-40, min(LIENZO_W + 40, x)) * e, oy + max(-40, min(LIENZO_H + 40, y)) * e)
    for f in formas:
        t, p = f["t"], f["p"]
        relleno = TINTA if sombra else _rgb(f.get("c"))
        borde = max(3, int(f.get("g", 6) * e * 0.9)) if f.get("g") else max(4, int(5 * e))
        if t == "rect":
            (a, b), (c, dd) = P(p[0], p[1]), P(p[2], p[3])
            d.rectangle([min(a, c), min(b, dd), max(a, c), max(b, dd)], fill=relleno, outline=TINTA, width=borde)
        elif t == "elipse":
            (a, b), (c, dd) = P(p[0], p[1]), P(p[2], p[3])
            d.ellipse([min(a, c), min(b, dd), max(a, c), max(b, dd)], fill=relleno, outline=TINTA, width=borde)
        elif t == "poligono" and len(p) >= 3:
            d.polygon([P(*q) for q in p], fill=relleno, outline=TINTA, width=borde)
        elif t == "linea":
            if not sombra:
                d.line([P(*q) for q in p], fill=_rgb(f.get("c"), TINTA), width=max(3, int(f.get("g", 6) * e)), joint="curve")
        elif t == "texto" and not sombra:
            tam = int(max(20, min(160, f.get("tam", 60))) * e)
            fnt = _fuente(tam)
            d.text(P(*p), str(f.get("texto", ""))[:4], font=fnt, fill=_rgb(f.get("c"), TINTA), anchor="mm",
                   stroke_width=max(2, tam // 18), stroke_fill=(255, 255, 255))


def _envolver(d, texto: str, fnt, ancho: int, maximo: int) -> list[str]:
    lineas, actual = [], ""
    for p in texto.split():
        prueba = (actual + " " + p).strip()
        if d.textlength(prueba, font=fnt) > ancho and actual:
            lineas.append(actual)
            actual = p
        else:
            actual = prueba
    lineas.append(actual)
    if len(lineas) > maximo:
        lineas = lineas[:maximo]
        lineas[-1] = lineas[-1].rstrip(".,;:") + "…"
    return lineas


def dibujar(titulo: str, seccion_nombre: str, seccion_slug: str, color: str, lugar: str = "",
            formas: list | None = None):
    """Devuelve la viñeta (imagen PIL 1200x800)."""
    from PIL import Image, ImageDraw
    base = _rgb(color, (30, 60, 110))
    claro, oscuro = _mezcla(base, (255, 255, 255), 0.55), _mezcla(base, (0, 0, 0), 0.25)
    im = Image.new("RGB", (W, H), (250, 248, 242))
    d = ImageDraw.Draw(im)
    M, BAJO = 22, 600  # margen de página y comienzo de la cartela del titular
    # Fondo del panel: líneas cinéticas desde el centro del dibujo
    cx, cy = (CAJA[0] + CAJA[2]) / 2, (CAJA[1] + CAJA[3]) / 2
    d.rectangle([M, M, W - M, BAJO], fill=claro)
    n = 36
    for i in range(n):
        if i % 2:
            continue
        a1, a2 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        r = 1500
        d.polygon([(cx, cy), (cx + r * math.cos(a1), cy + r * math.sin(a1)), (cx + r * math.cos(a2), cy + r * math.sin(a2))],
                  fill=_mezcla(claro, base, 0.35))
    papel = (250, 248, 242)  # los rayos no salen del panel
    for caja in ([0, 0, W, M - 1], [0, 0, M - 1, H], [W - M + 1, 0, W, H], [0, BAJO, W, H]):
        d.rectangle(caja, fill=papel)
    # Trama de puntos (Ben-Day), más densa hacia abajo
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    paso = 16
    for y in range(M, BAJO, paso):
        rad = 1.2 + 4.2 * (y - M) / (BAJO - M)
        for x in range(M + (paso // 2 if (y // paso) % 2 else 0), W - M, paso):
            dc.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(*oscuro, 70))
    im = Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")
    d = ImageDraw.Draw(im)
    # Dibujo: sombra dura y después el dibujo con tinta
    formas = formas or DIBUJOS.get(SECCION_EQUIVALENTE.get(seccion_slug, seccion_slug)) or DIBUJOS["_"]
    _pintar(d, formas, (12, 12), sombra=True)
    _pintar(d, formas)
    # Cartela superior: sección y lugar
    fnt_c = _fuente(30)
    cartela = seccion_nombre.upper() + (f" · {lugar.upper()}" if lugar else "")
    ancho = d.textlength(cartela, font=fnt_c)
    d.rectangle([M + 26, M + 24, M + 26 + ancho + 40, M + 82], fill=AMARILLO, outline=TINTA, width=5)
    d.text((M + 46, M + 36), cartela, font=fnt_c, fill=TINTA)
    # Cartela del titular, rotulado en mayúsculas como un cómic
    d.rectangle([M, BAJO, W - M, H - M], fill=(255, 255, 255))
    fnt_t = _fuente(38)
    lineas = _envolver(d, titulo.upper(), fnt_t, W - 2 * M - 330, 3)
    y = BAJO + (H - M - BAJO - 48 * len(lineas)) / 2
    for linea in lineas:
        d.text((M + 30, y), linea, font=fnt_t, fill=TINTA)
        y += 48
    logo = RAIZ / "assets" / "og" / "logo.png"
    if logo.exists():
        lg = Image.open(logo).convert("RGBA")
        lg = lg.resize((int(lg.width * 46 / lg.height), 46))
        if lg.width > 260:
            lg = lg.resize((260, int(lg.height * 260 / lg.width)))
        im.paste(lg, (W - M - 30 - lg.width, H - M - 30 - lg.height), lg)
    d.text((W - M - 30, BAJO + 26), "VIÑETA", font=_fuente(22), fill=_rgb(color, TINTA), anchor="ra")
    # Marco de tinta del panel y separación de la cartela
    d.rectangle([M, M, W - M, H - M], outline=TINTA, width=10)
    d.line([(M, BAJO), (W - M, BAJO)], fill=TINTA, width=8)
    return im


def generar(art, salida: Path, cache: Path) -> dict | None:
    """Restaura una viñeta previa, sin crear otra ni alimentar la cola automática.

    Un dibujo JSON validado puede volver a renderizarse si faltan tamaños. Los
    pictogramas solo se recuperan cuando ya existe un JPEG de esta misma noticia.
    """
    try:
        from PIL import Image
    except ImportError:
        return None
    ia = dibujo_ia(art.ruta_fuente)
    slug = art.seccion.get("slug", "")
    huella = json.dumps(ia["formas"], sort_keys=True) if ia else "pictograma"
    clave = hashlib.sha1(f"vineta|{VERSION}|{art.ruta_fuente}|{art.titulo}|{slug}|{huella}".encode()).hexdigest()[:16]
    original = cache / f"{clave}.orig"
    rutas = {ancho: cache / f"{clave}-{ancho}.jpg" for ancho in (1200, 640)}
    dimensiones = {ancho: (ancho, round(ancho * H / W)) for ancho in rutas}

    def jpeg_valido(ruta, tam):
        try:
            with Image.open(ruta) as im:
                if im.format != "JPEG" or im.size != tam:
                    return False
                im.load()  # también descarta JPEG truncado más allá de la cabecera
            return True
        except (OSError, ValueError, Image.DecompressionBombError):
            return False

    original_valido = jpeg_valido(original, (W, H))
    buenos = {ancho for ancho, ruta in rutas.items() if jpeg_valido(ruta, dimensiones[ancho])}
    # La ausencia de imágenes previas NO autoriza dibujar un pictograma nuevo.
    if ia is None and not original_valido and not buenos:
        return None
    try:
        cache.mkdir(parents=True, exist_ok=True)
        destino = salida / "img" / "n"
        destino.mkdir(parents=True, exist_ok=True)
        if 1200 not in buenos and (original_valido or ia is not None):
            if original_valido:
                with Image.open(original) as guardado:
                    im = guardado.convert("RGB")
            else:
                # Reconstruye únicamente las formas válidas que ya estaban guardadas.
                im = dibujar(art.titulo, art.seccion.get("nombre", ""), slug, art.seccion.get("color", "#1e3c6e"),
                             str(getattr(art, "lugar", "") or ""), ia["formas"])
                im.save(original, "JPEG", quality=88)
                original_valido = True
            im.save(rutas[1200], "JPEG", quality=84, optimize=True, progressive=True)
            buenos.add(1200)
        if 640 not in buenos and 1200 in buenos:
            with Image.open(rutas[1200]) as guardado:
                copia = guardado.convert("RGB").resize(dimensiones[640], Image.LANCZOS)
                copia.save(rutas[640], "JPEG", quality=84, optimize=True, progressive=True)
            buenos.add(640)
        # Si solo sobrevive la versión pequeña, es preferible mostrarla a
        # inventar una ilustración nueva o agrandarla artificialmente.
        principal = 1200 if 1200 in buenos else 640
        pequena = 640 if 640 in buenos else principal
        for ancho in buenos:
            ruta = rutas[ancho]
            (destino / ruta.name).write_bytes(ruta.read_bytes())
        if not original_valido:
            original = rutas[principal]
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    en = art.edicion == "en"
    que = (ia or {}).get("descripcion") or ""
    if en:
        alt = f"NewTimes.news cartoon for the {art.seccion.get('nombre', '')} section" + (f": {que}" if que else f": {art.titulo}")
        licencia = "AI-assisted illustration" if ia else "illustration"
    else:
        alt = f"Viñeta de NewTimes.news de la sección {art.seccion.get('nombre', '')}" + (f": {que}" if que else f": {art.titulo}")
        licencia = "ilustración hecha con IA" if ia else "ilustración propia"
    return {
        "src": f"/img/n/{clave}-{principal}.jpg", "src_peq": f"/img/n/{clave}-{pequena}.jpg",
        "ancho": dimensiones[principal][0], "alto": dimensiones[principal][1], "alt": alt,
        "pie": (("AI-assisted editorial illustration; not a photograph of the event." if ia else "Editorial illustration; not a photograph of the event.") if en else ("Ilustración editorial generada con IA; no es una fotografía del acontecimiento." if ia else "Ilustración editorial propia; no es una fotografía del acontecimiento.")),
        "autor": "Viñeta de NewTimes.news" if not en else "NewTimes.news cartoon", "licencia": licencia,
        "licencia_url": "", "fuente": "", "ilustracion": True,
        "original": original, "archivo": f"vineta:{clave}",
    }

