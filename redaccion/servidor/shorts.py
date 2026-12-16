#!/usr/bin/env python3
"""Vídeos resumen (16:9) de las noticias más importantes de NewTimes.news, hechos en el propio servidor.

Para cada noticia elegida:
  1. Guion: la API de Anthropic (Haiku) resume la noticia en 6-8 frases, solo con datos del
     texto publicado. Se comprueba que cada cifra del guion está en la noticia; si no, o si la
     API falla, se usa un resumen extractivo (entradilla y primeras frases).
  2. Voz: Piper (local, gratis) con la voz es_ES «davefx», de licencia CC0.
  3. Imagen: solo fotos con licencia acreditada que encajan con el titular (Commons, Pexels, Unsplash,
     material de prensa, propias). Desde la auditoría de licencias del 16/12/2026 (orden de Jose) ya
     no se usan las fotos de los medios fuente (og:image), que eran fotos sin licencia para NewTimes.
     Nunca ilustraciones generadas. Cada foto lleva en pantalla su autor y licencia. Sin fotos no hay vídeo.
  4. Montaje con ffmpeg: horizontal 1920x1080 (16:9), movimiento lento sobre la foto, marca,
     rótulo en el tercio inferior, créditos de cada foto y cierre con las fuentes.
  5. Publicación: el MP4, el póster y los subtítulos (.vtt) van a /srv/newtimes/videos/<ed>/
     (fuera de Git); la noticia recibe un bloque `short:` y build.py los copia a /v/ y muestra
     el reproductor. Commit y push como el redactor (mensajes terminados en [servidor]).

Coste: el guion son ~3.000 tokens de Haiku (menos de 0,01 € por vídeo); voz y montaje, 0 €.

Uso:  python3 redaccion/servidor/shorts.py [--prueba] [--max N] [--horas H] [--ruta content/es/...md]
      --ruta    rehace el vídeo de esa noticia aunque ya tenga uno
      --prueba  hace el vídeo en /tmp y no toca la noticia ni Git
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import wave
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "redaccion" / "servidor"))
import build  # noqa: E402

TZ = ZoneInfo("Europe/Madrid")
VIDEOS = Path(os.environ.get("NEWTIMES_VIDEOS", "/srv/newtimes/videos"))
PIPER = os.environ.get("NEWTIMES_PIPER", "/opt/newtimes/piper/venv/bin/piper")
VOZ = os.environ.get("NEWTIMES_VOZ", "/opt/newtimes/piper/es_ES-davefx-medium.onnx")
W, H, FPS = 1920, 1080, 30
AZUL, ROJO, BLANCO = (20, 40, 75), (210, 31, 43), (255, 255, 255)
# Licencias que se pueden usar en un vídeo (etiquetas tal como las devuelve build._preparar_imagen)
LIBRES = {build.LICENCIAS[k] for k in ("cc0", "cc-by", "cc-by-sa", "dominio-publico", "pexels",
                                       "unsplash", "uso-oficial", "kit-de-prensa", "propia")}
FUENTE_NEGRITA = ["/usr/share/fonts/opentype/inter/Inter-Bold.otf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
FUENTE_NORMAL = ["/usr/share/fonts/opentype/inter/Inter-Medium.otf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
VOZ_CREDITO = "Voz sintética Piper (davefx, CC0)"
FUENTE_LIC = "imagen de la fuente"     # etiqueta de las fotos tomadas de la pieza de cada fuente
POR_FUENTE = 2                        # fotos como máximo de cada fuente
USAR_FOTOS_DE_FUENTES = False         # desactivado por la auditoría de licencias del 16/12/2026
MAX_FOTOS = 8                         # fotos como máximo en un vídeo


def log(*a):
    print(datetime.now(TZ).strftime("%H:%M:%S"), *a, flush=True)


def fuente(lista, tam):
    from PIL import ImageFont
    for f in lista:
        if Path(f).exists():
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


# ------------------------------------------------------------------ guion

def frases_de(texto: str) -> list[str]:
    texto = re.sub(r"\s+", " ", texto).strip()
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«\"])", texto) if f.strip()]


def numeros(texto: str) -> set[str]:
    return {n.replace(".", "").replace(",", "") for n in re.findall(r"\d[\d.,]*", texto)}


def guion_extractivo(a) -> list[str]:
    cuerpo = build.texto_plano(a.cuerpo_html)
    frases, total = [], 0
    for f in frases_de(a.entradilla) + frases_de(cuerpo):
        if len(f.split()) > 32:
            continue
        frases.append(f)
        total += len(f.split())
        if total > 105:
            break
    return frases


def guion_ia(a) -> list[str] | None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import redactor
    cuerpo = build.texto_plano(a.cuerpo_html)
    sistema = ("Eres el editor de vídeo de NewTimes.news. Escribes la locución de un vídeo informativo "
               "de 40 a 50 segundos que resume una noticia ya publicada. Reglas: usa solo hechos que estén "
               "en el texto que te dan, sin añadir datos, opiniones ni adjetivos valorativos; atribuye lo "
               "que el texto atribuye; frases cortas de lectura en voz alta (máximo 18 palabras); escribe "
               "las cifras como en el texto; nada de emojis ni preguntas retóricas. La primera frase cuenta "
               "el hecho principal. Total entre 95 y 120 palabras, en 6 a 8 frases.")
    usuario = (f"Titular: {a.titulo}\nEntradilla: {a.entradilla}\n\nTexto:\n{cuerpo[:6000]}\n\n"
               'Devuelve solo JSON: {"frases": ["...", "..."]}')
    try:
        d = redactor.extraer_json(redactor.claude(sistema, usuario, max_tokens=12000))
        frases = [str(f).strip() for f in d.get("frases", []) if str(f).strip()]
    except Exception as e:  # noqa: BLE001
        log(f"  guion IA no disponible ({e}); se usa el extractivo")
        return None
    fuente_txt = f"{a.titulo} {a.entradilla} {cuerpo}"
    sin_fuente = numeros(" ".join(frases)) - numeros(fuente_txt)
    palabras = sum(len(f.split()) for f in frases)
    if sin_fuente or not 60 <= palabras <= 150 or len(frases) < 4:
        log(f"  guion IA descartado (cifras sin fuente {sorted(sin_fuente)}, {palabras} palabras)")
        return None
    return frases


# ------------------------------------------------------------------ voz

def locutar(frases: list[str], tmp: Path) -> list[tuple[Path, float]]:
    salida = []
    for i, f in enumerate(frases):
        wav = tmp / f"voz{i:02d}.wav"
        texto = f.replace("«", "").replace("»", "").replace("“", "").replace("”", "")
        subprocess.run([PIPER, "-m", VOZ, "-f", str(wav), "--length-scale", "0.95"], input=texto,
                       text=True, check=True, capture_output=True)
        with wave.open(str(wav)) as w:
            salida.append((wav, w.getnframes() / w.getframerate()))
    return salida


# ------------------------------------------------------------------ imagen

def _envolver(draw, texto, fnt, ancho):
    lineas, actual = [], ""
    for p in texto.split():
        prueba = f"{actual} {p}".strip()
        if draw.textlength(prueba, font=fnt) <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return lineas


def fondo_foto(foto: dict, destino: Path, color) -> None:
    """Fondo 16:9. Las fotos apaisadas ocupan toda la pantalla; las verticales o casi cuadradas van
    enteras en el centro sobre la misma foto desenfocada. Se guarda al doble de tamaño para que el
    movimiento lento quede suave."""
    from PIL import Image, ImageFilter, ImageEnhance, ImageOps
    im = ImageOps.exif_transpose(Image.open(foto["original"])).convert("RGB")
    E = 2
    if im.width / im.height >= 1.45:
        ImageOps.fit(im, (W * E, H * E), centering=(0.5, 0.35)).save(destino, "JPEG", quality=90)
        return
    lienzo = ImageOps.fit(im, (W * E, H * E))
    lienzo = ImageEnhance.Brightness(lienzo.filter(ImageFilter.GaussianBlur(50))).enhance(0.4)
    alto = H * E
    ancho = round(im.width * alto / im.height)
    lienzo.paste(im.resize((ancho, alto), Image.LANCZOS), ((W * E - ancho) // 2, 0))
    lienzo.save(destino, "JPEG", quality=90)


def capa(destino: Path, a, texto: str, credito: str, color, tipo: str = "frase") -> None:
    """Capa transparente (16:9): marca arriba a la izquierda, sección arriba a la derecha, rótulo en
    el tercio inferior y crédito de la foto abajo a la derecha."""
    from PIL import Image, ImageDraw
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    logo = RAIZ / "static/img/logo.png"
    if logo.exists():
        lg = Image.open(logo).convert("RGBA")
        lg = lg.resize((330, round(lg.height * 330 / lg.width)))
        d.rounded_rectangle([36, 32, 36 + lg.width + 36, 32 + lg.height + 24], radius=10, fill=BLANCO + (240,))
        c.alpha_composite(lg, (54, 44))
    seccion = str(a.seccion.get("nombre", "")).upper()
    fs = fuente(FUENTE_NEGRITA, 30)
    tw = d.textlength(seccion, font=fs)
    d.rounded_rectangle([W - 48 - tw - 36, 40, W - 48, 92], radius=10, fill=color + (255,))
    d.text((W - 48 - tw - 18, 66), seccion, font=fs, fill=BLANCO, anchor="lm")
    if tipo == "titular":
        fnt = fuente(FUENTE_NEGRITA, 68)
        lineas = _envolver(d, texto, fnt, W - 260)[:3]
        alto = len(lineas) * 84
        y0 = H - 110 - alto
        d.rectangle([0, y0 - 50, W, H - 70], fill=AZUL + (232,))
        d.rectangle([96, y0 - 26, 216, y0 - 18], fill=ROJO)
        for i, l in enumerate(lineas):
            d.text((96, y0 + i * 84), l, font=fnt, fill=BLANCO)
    elif tipo == "cierre":
        fnt = fuente(FUENTE_NEGRITA, 76)
        fpeq = fuente(FUENTE_NORMAL, 34)
        d.rectangle([0, 0, W, H], fill=AZUL + (225,))
        d.text((W // 2, 400), "Toda la información en", font=fpeq, fill=BLANCO, anchor="mm")
        d.text((W // 2, 490), "newtimes.news", font=fnt, fill=BLANCO, anchor="mm")
        d.rectangle([W // 2 - 60, 560, W // 2 + 60, 568], fill=ROJO)
        y = 640
        for l in _envolver(d, texto, fpeq, W - 400)[:4]:
            d.text((W // 2, y), l, font=fpeq, fill=(215, 222, 235), anchor="mm")
            y += 48
        credito = ""
    else:
        fnt = fuente(FUENTE_NEGRITA, 52)
        lineas = _envolver(d, texto, fnt, W - 300)[:3]
        alto = len(lineas) * 66
        y0 = H - 120 - alto
        d.rounded_rectangle([110, y0 - 30, W - 110, y0 + alto + 18], radius=18, fill=(10, 20, 40, 220))
        for i, l in enumerate(lineas):
            d.text((W // 2, y0 + i * 66 + 30), l, font=fnt, fill=BLANCO, anchor="mm")
    if credito:
        fc = fuente(FUENTE_NORMAL, 22)
        tw = d.textlength(credito[:110], font=fc)
        d.rectangle([W - 40 - tw - 16, H - 52, W - 24, H - 18], fill=(0, 0, 0, 140))
        d.text((W - 32, H - 35), credito[:110], font=fc, fill=(235, 235, 235, 255), anchor="rm")
    c.save(destino)


def credito_de(f: dict) -> str:
    autor = re.sub(r"\s+", " ", str(f.get("autor") or "")).strip()
    lic = f.get("licencia") or ""
    if f.get("procedencia") == "fuente":
        return f"Foto: {autor} (imagen de la fuente)"
    return f"Foto: {autor}, {lic}" if autor else (f"Foto: {lic}" if lic else "")


# ------------------------------------------------------------------ montaje

def tramo(fondo: Path, capa_png: Path, dur: float, destino: Path, n: int) -> None:
    frames = max(1, round(dur * FPS))
    acerca = n % 2 == 0
    z = "min(1+0.10*on/{f},1.10)".format(f=frames) if acerca else "max(1.10-0.10*on/{f},1.0)".format(f=frames)
    filtro = (f"[0:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}[f];"
              f"[f][1:v]overlay=0:0,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(fondo), "-i", str(capa_png),
                    "-filter_complex", filtro, "-map", "[v]", "-frames:v", str(frames), "-r", str(FPS),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", str(destino)], check=True)


def hacer_vista(fondos: list[Path], destino: Path, tmp: Path) -> None:
    """Versión para la portada: solo las fotos con movimiento lento, sin rótulos ni sonido (la portada
    ya pone el titular encima), 854x480, 6 s por foto (≈0,3 MB). Se reproduce sola y en bucle."""
    clips = []
    for i, f in enumerate(fondos[:4]):
        frames = 6 * 24
        z = f"min(1+0.08*on/{frames},1.08)" if i % 2 == 0 else f"max(1.08-0.08*on/{frames},1.0)"
        c = tmp / f"vista{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vf",
                        f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=854x480:fps=24,format=yuv420p",
                        "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", str(c)], check=True)
        clips.append(c)
    lista = tmp / "vista.txt"
    lista.write_text("".join(f"file '{c}'\n" for c in clips))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy",
                    "-an", "-movflags", "+faststart", str(destino)], check=True)


def vtt_tiempo(s: float) -> str:
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def hacer_video(a, fotos: list[dict], frases: list[str], destino_dir: Path, nombre: str) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="short-"))
    try:
        color = tuple(int(a.seccion["color"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        medios = ", ".join(dict.fromkeys(str(f.get("medio")) for f in a.fuentes if f.get("medio")))
        fondos = []
        for i, f in enumerate(fotos):
            p = tmp / f"fondo{i}.jpg"
            fondo_foto(f, p, color)
            fondos.append((p, credito_de(f)))
        voces = locutar(frases, tmp)
        pausa = 0.35
        # Tramos: titular (2,8 s, sin voz), una frase por tramo, cierre (3 s)
        tramos = [("titular", a.titulo, 2.8, None)]
        tramos += [("frase", f, d + pausa, w) for f, (w, d) in zip(frases, voces)]
        tramos += [("cierre", f"Fuentes: {medios}. {VOZ_CREDITO}.", 3.2, None)]
        clips, t, cues = [], 0.0, []
        for i, (tipo, texto, dur, _) in enumerate(tramos):
            fondo, cred = fondos[i % len(fondos)] if tipo != "cierre" else fondos[0]
            cp = tmp / f"capa{i:02d}.png"
            capa(cp, a, texto, cred, color, tipo)
            clip = tmp / f"t{i:02d}.mp4"
            tramo(fondo, cp, dur, clip, i)
            clips.append(clip)
            if tipo == "frase":
                cues.append((t, t + dur - pausa, texto))
            t += dur
        lista = tmp / "lista.txt"
        lista.write_text("".join(f"file '{c}'\n" for c in clips))
        # Audio: silencio del titular, frases con su pausa, silencio del cierre
        partes = [f"aevalsrc=0:d={tramos[0][2]}:s=22050"]
        filtro_a, entradas = [], []
        for j, (w, d) in enumerate(voces):
            entradas += ["-i", str(w)]
            filtro_a.append(f"[{j}:a]apad=pad_dur={pausa}[a{j}]")
        n = len(voces)
        filtro = ";".join([f"{partes[0]}[ini]", f"aevalsrc=0:d={tramos[-1][2]}:s=22050[fin]", *filtro_a,
                           "[ini]" + "".join(f"[a{j}]" for j in range(n)) + f"[fin]concat=n={n + 2}:v=0:a=1,"
                           "loudnorm=I=-16:TP=-1.5[a]"])
        audio = tmp / "voz.m4a"
        subprocess.run(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", filtro, "-map", "[a]",
                        "-ar", "44100", "-c:a", "aac", "-b:a", "128k", str(audio)], check=True)
        destino_dir.mkdir(parents=True, exist_ok=True)
        mp4 = destino_dir / f"{nombre}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
                        "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy",
                        "-shortest", "-movflags", "+faststart", str(mp4)], check=True)
        hacer_vista([f for f, _ in fondos], destino_dir / f"{nombre}-vista.mp4", tmp)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "1.5", "-i", str(clips[0]), "-frames:v", "1",
                        "-q:v", "3", str(destino_dir / f"{nombre}.jpg")], check=True)
        (destino_dir / f"{nombre}.vtt").write_text(
            "WEBVTT\n\n" + "".join(f"{vtt_tiempo(i)} --> {vtt_tiempo(f)}\n{x}\n\n" for i, f, x in cues),
            encoding="utf-8")
        return {"duracion": round(t, 1), "tamano": mp4.stat().st_size}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ selección y publicación

def articulos(edicion: str) -> list:
    cfg = build.cargar_config()
    avisos, errores = [], []
    return build.cargar_articulos(cfg, edicion, ZoneInfo(cfg["zona_horaria"]), avisos, errores)


def _norm(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t)


# Fotos del vídeo: se buscan con el TITULAR de la noticia y tienen que encajar con él. Las etiquetas
# sueltas («Europeo 2026», «Montenegro») no sirven de búsqueda: traen fotos de cualquier acto con esas
# palabras en el nombre del archivo (así llegaron fotos de la Presidencia de Ecuador a un partido de balonmano).
PALABRAS_VACIAS = {
    "para", "como", "pero", "tras", "ante", "sobre", "entre", "desde", "hasta", "contra", "esta", "este",
    "estos", "estas", "cuando", "donde", "todo", "toda", "todos", "todas", "otro", "otra", "unos", "unas",
    "puede", "pueden", "tiene", "tienen", "frente", "segun", "mas", "solo", "hoy", "ayer", "muy", "ser",
    "cada", "mismo", "misma", "entre", "sin", "con", "por", "del", "las", "los", "una", "uno", "que", "son",
    "with", "from", "that", "this", "after", "over", "into", "the", "and", "for", "are", "was", "its",
}
# Deporte del titular o de las etiquetas → variantes de búsqueda (español e inglés)
DEPORTES = [
    ["balonmano", "handball"], ["futbol", "football", "soccer"], ["baloncesto", "basketball"],
    ["tenis", "tennis"], ["ciclismo", "cycling"], ["atletismo", "athletics"], ["natacion", "swimming"],
    ["voleibol", "volleyball"], ["rugby"], ["boxeo", "boxing"], ["motociclismo", "motogp"],
    ["formula 1", "formula one"], ["golf"], ["hockey"], ["esgrima", "fencing"], ["waterpolo", "water polo"],
]


def _raiz(p: str) -> str:
    """Raíz aproximada para que «femenina», «femenino» y «femeninas» coincidan."""
    if p.endswith("s") and len(p) > 3:
        p = p[:-1]
    if p[-1:] in ("a", "o", "e") and len(p) > 3:
        p = p[:-1]
    return p


def palabras_titular(titulo: str) -> list[str]:
    """Raíces de las palabras con contenido del titular, sin repetir, en su orden."""
    vistas, salida = set(), []
    for w in _norm(titulo).split():
        if len(w) < 4 or w in PALABRAS_VACIAS or w.isdigit():
            continue
        r = _raiz(w)
        if r not in vistas:
            vistas.add(r)
            salida.append(r)
    return salida


def deporte_de(*textos) -> list[str] | None:
    """Variantes del deporte que nombran el titular, la entradilla o las etiquetas (None si ninguno)."""
    texto = " " + " ".join(_norm(t) for t in textos) + " "
    for variantes in DEPORTES:
        if any(f" {_norm(v)} " in texto for v in variantes):
            return variantes
    return None


def encaja(texto: str, palabras: list[str], deporte: list[str] | None) -> bool:
    """Una foto encaja si su nombre, descripción o categorías nombran al menos dos palabras del titular
    (una, si el titular solo tiene una) y, en deportes, el deporte de la noticia."""
    if not palabras:
        return False
    raices = {_raiz(w) for w in _norm(texto).split()}
    if sum(p in raices for p in palabras) < min(2, len(palabras)):
        return False
    if deporte is None:
        return True
    tx = " " + _norm(texto) + " "
    return any(f" {_norm(v)} " in tx for v in deporte)


def consultas_titular(titulo: str, deporte: list[str] | None) -> list[str]:
    """Búsquedas en Commons a partir del titular: sus primeras palabras y, en deportes, el deporte con ellas."""
    palabras = [w for w in _norm(titulo).split() if len(w) >= 4 and w not in PALABRAS_VACIAS and not w.isdigit()]
    consultas = []
    if palabras:
        consultas.append(" ".join(palabras[:4]))
    if deporte and palabras:
        consultas.append(f"{deporte[0]} {' '.join(palabras[:2])}")
    return list(dict.fromkeys(consultas))


def buscar_commons(consulta: str, n: int = 12) -> list[dict]:
    """Fotos de Commons con licencia libre que coinciden con la consulta (texto del nombre, descripción y
    categorías). Quien decide si encajan con la noticia es fotos_libres, con encaja()."""
    import urllib.request
    from urllib.parse import urlencode
    if not consulta.strip():
        return []
    params = {"action": "query", "format": "json", "prop": "imageinfo|categories", "cllimit": "max",
              "iiprop": "url|size|extmetadata|mime", "iiurlwidth": "1600", "generator": "search",
              "gsrnamespace": "6", "gsrlimit": "30", "gsrsearch": f"{consulta} filetype:bitmap"}
    try:
        pet = urllib.request.Request(build.COMMONS_API + "?" + urlencode(params), headers=build.AGENTE_CABECERA)
        with urllib.request.urlopen(pet, timeout=20) as r:
            paginas = (json.load(r).get("query") or {}).get("pages", {}).values()
    except Exception as e:  # noqa: BLE001
        log(f"  Commons no responde para «{consulta}» ({e})")
        return []
    vetadas = build.reglas_imagenes()["vetadas"]
    salida = []

    # Las más recientes primero (el año suele ir en el nombre): mejor una foto actual que una de hace 20 años
    def anyo(p):
        m = re.findall(r"(19[5-9]\d|20[0-4]\d)", p.get("title", ""))
        return int(m[-1]) if m else 0
    for pag in sorted(paginas, key=lambda p: (anyo(p), -p.get("index", 0)), reverse=True):
        info = (pag.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        lic = build._licencia_commons(meta)
        if (not lic or pag.get("title") in vetadas or info.get("mime") not in {"image/jpeg", "image/png"}
                or info.get("width", 0) < 800 or info.get("height", 0) < 600):
            continue
        autor = build._limpiar_html((meta.get("Artist") or {}).get("value", "")) or "Autor desconocido"
        texto = " ".join([
            pag.get("title", ""),
            build._limpiar_html((meta.get("ObjectName") or {}).get("value", "")),
            build._limpiar_html((meta.get("ImageDescription") or {}).get("value", "")),
            " ".join(c.get("title", "") for c in pag.get("categories") or []),
        ])
        salida.append({"url": info.get("thumburl") or info.get("url"), "autor": autor[:100] + " / Wikimedia Commons",
                       "licencia": lic, "archivo_commons": pag.get("title", ""), "minimo": 800, "texto": texto})
        if len(salida) >= n:
            break
    return salida


_RE_LOGO = re.compile(r"(?:^|[/_.-])(logo|placeholder|sprite|avatar|icon|favicon|opengraph|generic|"
                      r"default-?(?:og|share|image)|blank|pixel)(?:[/_.-]|$)", re.I)


def _clave_url(u: str) -> str:
    """La misma foto en otro tamaño cuenta como la misma: sin parámetros ni sufijos de tamaño."""
    from urllib.parse import urlparse
    ruta = urlparse(u).path.lower()
    ruta = re.sub(r"[-_](\d{2,4}x\d{2,4}|w\d{2,4}|\d{3,4}w)(?=\.\w+$)", "", ruta)
    return re.sub(r"\.(jpe?g|png|webp)$", "", ruta)


def imagenes_de_pagina(html_txt: str, base: str, n: int = POR_FUENTE) -> list[str]:
    """Hasta n fotos distintas que la propia página de la fuente declara como suyas para la pieza:
    og:image, twitter:image, link image_src y el campo image del JSON-LD. Sin logos ni iconos."""
    import html as _html
    from urllib.parse import urljoin, urlparse
    cands = []
    for m in re.finditer(r"<meta\b[^>]*>", html_txt, re.I):
        etiqueta = m.group(0)
        prop = re.search(r'(?:property|name)\s*=\s*["\']([^"\']+)["\']', etiqueta, re.I)
        cont = re.search(r'content\s*=\s*["\']([^"\']+)["\']', etiqueta, re.I)
        if prop and cont and prop.group(1).lower() in {"og:image", "og:image:url", "og:image:secure_url",
                                                         "twitter:image", "twitter:image:src"}:
            cands.append(cont.group(1))
    for m in re.finditer(r'<link\b[^>]*rel\s*=\s*["\']image_src["\'][^>]*>', html_txt, re.I):
        h = re.search(r'href\s*=\s*["\']([^"\']+)["\']', m.group(0), re.I)
        if h:
            cands.append(h.group(1))

    def de_ld(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, list):
            for x in v:
                yield from de_ld(x)
        elif isinstance(v, dict):
            if v.get("url") or v.get("contentUrl"):
                yield v.get("url") or v.get("contentUrl")
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html_txt, re.I | re.S):
        try:
            datos = json.loads(m.group(1).strip())
        except Exception:  # noqa: BLE001
            continue
        objetos = datos if isinstance(datos, list) else [datos]
        objetos = objetos + [g for o in objetos if isinstance(o, dict) for g in (o.get("@graph") or [])]
        for obj in objetos:
            if isinstance(obj, dict) and "image" in obj:
                cands.extend(de_ld(obj["image"]))
    salida, claves = [], set()
    for c in cands:
        u = urljoin(base, _html.unescape(str(c)).strip())
        if urlparse(u).scheme != "https" or _RE_LOGO.search(urlparse(u).path):
            continue
        k = _clave_url(u)
        if k in claves:
            continue
        claves.add(k)
        salida.append(u)
        if len(salida) >= n:
            break
    return salida


def _pagina(url: str) -> str:
    import urllib.request
    try:
        pet = urllib.request.Request(url, headers=build.AGENTE_CABECERA)
        with urllib.request.urlopen(pet, timeout=12) as r:
            return r.read(800 * 1024).decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        log(f"  fuente sin respuesta: {url} ({e})")
        return ""


def _huella(ruta) -> int:
    """Huella visual (dHash 8x8): la misma foto de agencia en dos medios da casi la misma huella."""
    from PIL import Image
    im = Image.open(ruta).convert("L").resize((9, 8))
    px = list(im.getdata())
    return sum(1 << i for i in range(64) if px[(i // 8) * 9 + i % 8] > px[(i // 8) * 9 + i % 8 + 1])


def _repetida(h: int, huellas: list[int]) -> bool:
    return any(bin(h ^ x).count("1") <= 6 for x in huellas)


def fotos_de_fuentes(a, salida: Path, cache: Path, avisos: list, huellas: list[int]) -> list[list[dict]]:
    """1 o 2 fotos de cada fuente de la noticia, en el orden de las fuentes. Son las que cada medio
    publica con su pieza: muestran el hecho real. Se descartan las que no son fotos válidas (pequeñas,
    en blanco y negro, que no descargan) y las repetidas entre fuentes (misma foto de agencia)."""
    por_fuente = []
    for f in a.fuentes:
        url = str(f.get("url", ""))
        if not url.startswith("https://"):
            continue
        medio = str(f.get("medio") or "Fuente")
        puestas, fotos = 0, []
        for img_url in imagenes_de_pagina(_pagina(url), url, n=POR_FUENTE + 2):
            if puestas >= POR_FUENTE:
                break
            foto = build._preparar_imagen(a, {"url": img_url, "autor": medio, "licencia": FUENTE_LIC,
                                              "alt": a.titulo, "minimo": 600}, salida, cache, avisos)
            if not foto:
                continue
            h = _huella(foto["original"])
            if _repetida(h, huellas):
                continue
            huellas.append(h)
            foto["archivo"] = img_url
            foto["procedencia"] = "fuente"
            fotos.append(foto)
            puestas += 1
        log(f"  {medio}: {puestas} foto(s)")
        if fotos:
            por_fuente.append(fotos)
    return por_fuente


def fotos_libres(a) -> list[dict]:
    """Fotos del vídeo (hasta MAX_FOTOS): primero 1 o 2 de cada fuente de la noticia; después las
    libres de la propia noticia y las que Commons devuelve para el titular, si encajan con él (y con el
    deporte, en deportes). Las fotos de fuentes y las libres se alternan para que cada tramo cambie."""
    salida = Path(tempfile.mkdtemp(prefix="short-img-"))
    cache = RAIZ / ".cache" / "img"
    avisos: list = []
    huellas: list[int] = []
    # Auditoría de licencias (16/12/2026): las fotos de las fuentes no tienen licencia para NewTimes.
    de_fuentes = fotos_de_fuentes(a, salida, cache, avisos, huellas) if USAR_FOTOS_DE_FUENTES else []
    deporte = deporte_de(a.titulo, a.entradilla, *[str(e) for e in a.etiquetas]) \
        if a.seccion.get("slug") == "deportes" else None
    palabras = palabras_titular(a.titulo)
    build.preparar_foto(a, salida, cache, avisos)
    libres, vistos = [], set()

    def anadir(f) -> None:
        h = _huella(f["original"])
        if not _repetida(h, huellas):
            huellas.append(h)
            libres.append(f)
    for f in ([a.foto] if a.foto else []) + list(a.fotos_extra):
        if not f or f.get("licencia") not in LIBRES:
            continue
        nombre = str(f.get("archivo_commons") or f.get("archivo") or "")
        if str(f.get("archivo")) in vistos or not encaja(nombre, palabras, deporte):
            continue
        vistos.add(str(f.get("archivo")))
        anadir(f)
    hueco = max(MAX_FOTOS - sum(len(g) for g in de_fuentes), 0)
    for consulta in consultas_titular(a.titulo, deporte) if hueco else []:
        for cand in buscar_commons(consulta):
            if len(libres) >= hueco:
                break
            texto = cand.pop("texto", "")
            if cand["archivo_commons"] in vistos or not encaja(texto, palabras, deporte):
                continue
            f = build._preparar_imagen(a, cand, salida, cache, avisos)
            if f and f.get("licencia") in LIBRES:
                f["archivo"] = cand["archivo_commons"]
                vistos.add(cand["archivo_commons"])
                anadir(f)
    shutil.rmtree(salida, ignore_errors=True)
    # Primero la 1.ª foto de cada fuente, después la 2.ª: si no caben todas, ninguna fuente se queda
    # fuera. Las libres van intercaladas (una cada dos de fuentes) y rellenan hasta MAX_FOTOS.
    ronda = [g[k] for k in range(POR_FUENTE) for g in de_fuentes if k < len(g)][:MAX_FOTOS]
    quedan = MAX_FOTOS - len(ronda)
    libres = libres[:max(quedan, 0)]
    fotos = []
    for k, f in enumerate(ronda):
        fotos.append(f)
        if k % 2 == 1 and libres:
            fotos.append(libres.pop(0))
    fotos += libres
    for f in fotos:
        log(f"  foto: {f.get('archivo')} ({f.get('licencia')})")
    return fotos


def marcar(ruta: Path, short: dict) -> None:
    texto = ruta.read_text(encoding="utf-8")
    cab, resto = texto.split("\n---", 1)
    # Si ya tenía vídeo (se rehace), se sustituye el bloque anterior
    cab = re.sub(r"\nshort:\n(?:[ -].*\n?)*", "\n", cab + "\n").rstrip("\n")
    bloque = yaml.safe_dump({"short": short}, allow_unicode=True, sort_keys=False, width=1000).rstrip()
    ruta.write_text(f"{cab.rstrip()}\n{bloque}\n---{resto}", encoding="utf-8")


def elegir(todos: list, horas: int, maximo: int) -> list:
    ahora = datetime.now(TZ)
    cand = [a for a in todos if not a.seccion.get("independiente") and not getattr(a, "short", None)
            and a.fecha >= ahora - timedelta(hours=horas) and build.es_indexable(a)]
    # Las más importantes primero: destacadas, después las más contrastadas (más medios distintos)
    cand.sort(key=lambda a: (a.destacado, min(build.fuentes_distintas(a.fuentes), 4), a.fecha), reverse=True)
    return cand[: maximo * 3]   # de sobra, por si alguna no tiene fotos libres


def con_fotos_de_fuente(a) -> bool:
    return any(FUENTE_LIC in str(c) or "source image" in str(c) for c in (a.short or {}).get("creditos") or [])


def quitar_short(ruta: Path) -> None:
    texto = ruta.read_text(encoding="utf-8")
    cab, resto = texto.split("\n---", 1)
    cab = re.sub(r"\nshort:\n(?:[ -].*\n?)*", "\n", cab + "\n").rstrip("\n")
    ruta.write_text(f"{cab}\n---{resto}", encoding="utf-8")


def auditar(args) -> int:
    """Auditoría de licencias: cada vídeo con fotos de las fuentes se rehace solo con fotos libres
    (mismo nombre de archivo) o, si no hay ninguna, se retira de la noticia y se borran sus archivos."""
    import redactor
    if not args.prueba:
        redactor.git("pull", "-q", "--rebase", "origin", "main")
    tocadas, rehechos, quitados = [], 0, 0
    for edicion in ("es", "en"):
        for a in articulos(edicion):
            if not a.short or not con_fotos_de_fuente(a):
                continue
            nombre = a.short["archivo"]
            fotos = fotos_libres(a)
            if args.prueba:
                log(f"{'rehacer' if fotos else 'quitar'}: {a.ruta_fuente} ({len(fotos)} fotos libres)")
                continue
            if not fotos:
                quitar_short(RAIZ / a.ruta_fuente)
                for f in (VIDEOS / edicion).glob(f"{nombre}*"):
                    f.unlink()
                log(f"quitado (sin fotos libres): {a.ruta_fuente}")
                quitados += 1
            else:
                frases = [s for s in re.split(r"(?<=[.!?])\s+", str(a.short.get("guion") or "")) if s] \
                    or guion_ia(a) or guion_extractivo(a)
                datos = hacer_video(a, fotos, frases, VIDEOS / edicion, nombre)
                marcar(RAIZ / a.ruta_fuente, {"archivo": nombre, "duracion": datos["duracion"],
                                             "guion": " ".join(frases),
                                             "creditos": [credito_de(f) for f in fotos] + [VOZ_CREDITO],
                                             "generado": datetime.now(TZ).isoformat(timespec="minutes")})
                log(f"rehecho con {len(fotos)} fotos libres: {a.ruta_fuente}")
                rehechos += 1
            tocadas.append(a.ruta_fuente)
    log(f"Auditoría de vídeos: {rehechos} rehechos, {quitados} retirados")
    if tocadas and not args.prueba:
        ok, salida = redactor.check()
        if not ok:
            log("build.py --check falla; no se publica:\n" + salida)
            redactor.git("checkout", "--", *tocadas)
            return 1
        redactor.git("add", *tocadas)
        redactor.git("commit", "-q", "-m", f"Auditoría de licencias: {rehechos} vídeo(s) rehechos con fotos libres, {quitados} retirados [servidor]")
        if redactor.git("push", "-q", "origin", "HEAD:main", ok=True).returncode:
            redactor.git("pull", "-q", "--rebase", "origin", "main")
            redactor.git("push", "-q", "origin", "HEAD:main")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--prueba", action="store_true")
    p.add_argument("--max", type=int, default=1)
    p.add_argument("--horas", type=int, default=4)
    p.add_argument("--edicion", default="es")
    p.add_argument("--ruta", help="una noticia concreta (content/es/AAAA/MM/DD/slug.md)")
    p.add_argument("--auditar", action="store_true",
                   help="rehace los vídeos que llevan fotos de las fuentes (sin licencia); si no hay fotos libres, quita el vídeo")
    args = p.parse_args()
    if args.auditar:
        return auditar(args)
    if not args.prueba:
        import redactor
        redactor.git("pull", "-q", "--rebase", "origin", "main")
    todos = articulos(args.edicion)
    if args.ruta:
        cand = [a for a in todos if a.ruta_fuente == args.ruta]
    else:
        cand = elegir(todos, args.horas, args.max)
    hechos = []
    for a in cand:
        if len(hechos) >= args.max:
            break
        fotos = fotos_libres(a)
        if not fotos:
            log(f"  sin fotos (ni de las fuentes ni libres), no hay vídeo: {a.ruta_fuente}")
            continue
        log(f"Short: {a.titulo} ({len(fotos)} fotos)")
        frases = guion_ia(a) or guion_extractivo(a)
        origen = "ia" if frases and os.environ.get("ANTHROPIC_API_KEY") else "extractivo"
        nombre = f"{a.fecha:%Y%m%d}-{a.slug}"[:90]
        destino = Path(tempfile.gettempdir()) / "shorts-prueba" if args.prueba else VIDEOS / args.edicion
        datos = hacer_video(a, fotos, frases, destino, nombre)
        log(f"  hecho: {destino / nombre}.mp4 ({datos['duracion']} s, {datos['tamano'] // 1024} KB)")
        if not args.prueba:
            marcar(RAIZ / a.ruta_fuente, {"archivo": nombre, "duracion": datos["duracion"],
                                         "guion": " ".join(frases),
                                         "creditos": [credito_de(f) for f in fotos] + [VOZ_CREDITO],
                                         "generado": datetime.now(TZ).isoformat(timespec="minutes")})
            hechos.append(a.ruta_fuente)
    if hechos and not args.prueba:
        import redactor
        ok, salida = redactor.check()
        if not ok:
            log("build.py --check falla; no se publica:\n" + salida)
            redactor.git("checkout", "--", *hechos)
            return 1
        redactor.git("add", *hechos)
        redactor.git("commit", "-q", "-m", f"Vídeos: {len(hechos)} short(s) [servidor]")
        if redactor.git("push", "-q", "origin", "HEAD:main", ok=True).returncode:
            redactor.git("pull", "-q", "--rebase", "origin", "main")
            redactor.git("push", "-q", "origin", "HEAD:main")
    return 0


if __name__ == "__main__":
    sys.exit(main())
