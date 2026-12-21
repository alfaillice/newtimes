"""Puerta de calidad multimedia; las dudas dejan la noticia sin foto, no otra imagen al azar."""
from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path
from urllib.parse import urlsplit

from control_editorial import normal, tokens, url_publica

GENERICAS = set("archivo file image photograph photo picture imagen foto fotografia ilustracion commons wikimedia building building facade fachadas edificio palace palacio people personas portrait retrato city ciudad skyline general symbol simbolo logo world mundo wikipedia año year jpg jpeg png webp".split())
TIPO = {"edificio": {"edificio", "building", "facade", "fachada", "arquitectura", "architecture", "campus", "palacio", "palace", "sede", "exterior"},
        "retrato": {"retrato", "portrait", "headshot", "busto", "bust", "alcalde", "mayor", "rector", "personas", "people"},
        "mapa": {"mapa", "map", "cartografia", "cartography"}}
LIBRES = {"cc0", "cc-by", "cc-by-sa", "dominio-publico", "pexels", "unsplash", "uso-oficial", "kit-de-prensa", "propia"}
ROTULOS = {"cc0", "cc by", "cc by sa", "dominio publico", "public domain", "licencia pexels", "pexels licence", "licencia unsplash", "unsplash licence", "material de prensa", "press material", "uso libre con atribucion", "free use with attribution", "newtimes news", "ilustracion propia", "ilustracion hecha con ia", "ai assisted illustration", "illustration"}


def palabras(s):
    return tokens(s) - GENERICAS


def limpia(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(s or "")))).strip()


def descripcion_real(img):
    desc = limpia(img.get("descripcion_commons"))
    titulo = re.sub(r"^File:", "", str(img.get("archivo_commons") or ""), flags=re.I)
    titulo = re.sub(r"\.(?:jpg|jpeg|png|webp)$", "", titulo, flags=re.I).replace("_", " ")
    return (desc or titulo)[:240]


def correspondencia(art, solicitud, resuelta):
    """Valida metadatos de origen frente al motivo. No pretende ser reconocimiento visual.

    La descripción procede del archivo real, no del título de la noticia. En conflicto o incertidumbre,
    se rechaza la foto y se busca otra acreditada o se publica sin foto. Una verificación humana/visual
    de alto riesgo sigue siendo necesaria.
    """
    real = f"{resuelta.get('archivo_commons', '')} {descripcion_real(resuelta)}"
    r = palabras(real)
    if not r:
        return False, "metadatos visuales insuficientes"
    anterior = f"{solicitud.get('alt', '')} {solicitud.get('pie', '')}"
    consultas = solicitud.get("buscar") or []
    if isinstance(consultas, str):
        consultas = [consultas]
    intencion = palabras(anterior)
    contexto = palabras(" ".join([str(getattr(art, "titulo", "")), str(getattr(art, "entradilla", "")), " ".join(map(str, getattr(art, "etiquetas", []) or []))]))
    # Una consulta precisa debe corroborarse con el nombre/descripcion de Commons; no se acepta
    # mera coincidencia de «Palace» cuando se había solicitado Westminster.
    q_ok = any(qt and len(qt & r) >= min(2, len(qt)) and len(qt & r) / len(qt) >= .5 for qt in map(palabras, consultas))
    a_ok = bool(intencion and len(intencion & r) >= min(2, len(intencion)))
    t_ok = len(contexto & r) >= min(2, max(1, len(contexto)))
    tipos_pedidos = set(normal(anterior).split())
    tipos_reales = set(normal(real).split())
    if tipos_pedidos & TIPO["edificio"] and not tipos_reales & TIPO["edificio"]:
        return False, "el pie describe un edificio, los metadatos no lo acreditan"
    if tipos_pedidos & TIPO["mapa"] and not tipos_reales & TIPO["mapa"]:
        return False, "el pie describe un mapa no acreditado"
    if consultas and not q_ok:
        return False, "el archivo no coincide con los términos precisos de la búsqueda"
    # Una consulta y su alt pueden repetir entre sí un motivo equivocado.
    # Sin corroboración por el propio artículo no se acepta.
    if not t_ok:
        return False, "la relación del archivo con el hecho no está acreditada"
    if intencion and not a_ok and not t_ok:
        return False, "pie/alt no compatibles con la descripción de origen"
    return True, "metadatos compatibles; no confirma visualmente el acontecimiento"



def recurso_generico(img):
    """Una foto declarada ajena al hecho no puede hacer de fotografía editorial."""
    texto = normal(" ".join(str(img.get(k) or "") for k in ("alt", "pie", "descripcion_commons")))
    return bool(img.get("recurso_provisional") or img.get("recurso_generico") or any(
        frase in texto for frase in (
            "recurso provisional", "provisional thematic", "provisional file photograph",
            "no corresponde al hecho narrado", "does not show the reported event",
            "generic placeholder", "imagen generica", "generic illustration",
        )
    ))


def correspondencia_documentada(art, img):
    """Para fotos directas/locales, derechos y descripción no son la misma comprobación.

    Los campos alt/pie documentados son indicios, no un análisis de los píxeles.
    No se permite rellenarlos automáticamente con el titular como prueba.
    """
    if recurso_generico(img):
        return False
    real = palabras(" ".join(str(img.get(k) or "") for k in ("alt", "pie", "descripcion_commons")))
    contexto = palabras(" ".join(str(getattr(art, k, "") or "") for k in ("titulo", "entradilla", "lugar")))
    return bool(real and contexto and len(real & contexto) >= min(2, len(contexto)))

def evidencia_licencia(img, *, commons_api=False):
    lic = str(img.get("licencia") or "").lower()
    autor = str(img.get("autor") or "").strip()
    if lic not in LIBRES or not autor or any(x in normal(autor) for x in ("autor desconocido", "unknown author", "author unknown")):
        return False
    # Wikimedia must supply file page and (for attribution/share-alike) licence URI.
    fuente = str(img.get("fuente") or "")
    licencia_url = str(img.get("licencia_url") or "")
    if commons_api:
        return bool(url_publica(fuente) and urlsplit(fuente).hostname == "commons.wikimedia.org"
                    and (lic not in {"cc-by", "cc-by-sa"} or (url_publica(licencia_url) and urlsplit(licencia_url).hostname == "creativecommons.org")))
    # A direct URL or local upload is not a licence: require recorded human approval and evidence.
    evidencia = img.get("evidencia_licencia")
    if not isinstance(evidencia, dict) or not evidencia.get("revisado_por") or not evidencia.get("fecha") or not evidencia.get("prueba"):
        return False
    if img.get("url") and not url_publica(str(img["url"])):
        return False
    if lic != "propia" and not url_publica(fuente):
        return False
    if lic in {"cc-by", "cc-by-sa"} and not url_publica(licencia_url):
        return False
    return True


def huella(path):
    """DHash de 64 bits; variantes/cambios de tamaño también pueden ser coincidencias."""
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("L").resize((9, 8))
        pix = list(im.getdata())
    return sum((pix[y * 9 + x] > pix[y * 9 + x + 1]) << (y * 8 + x) for y in range(8) for x in range(8))


def repetida(foto, archivos, huellas):
    if str(foto.get("archivo")) in archivos:
        return True
    h = foto.get("huella")
    return type(h) is int and any((h ^ prev).bit_count() <= 4 for prev in huellas)


def registrar(foto, archivos, huellas):
    archivos.add(str(foto.get("archivo")))
    h = foto.get("huella")
    if type(h) is int:
        huellas.append(h)



class RegistroFotos:
    """Inventario de una construcción completa, no de una sección o idioma.

    Bloquea el mismo archivo, contenido idéntico y variantes perceptuales.
    El original validado es imprescindible; no se registra una URL hipotética.
    """
    def __init__(self):
        self.archivos = set()
        self.sha256 = set()
        self.huellas = []

    def admitir(self, foto):
        if not foto or recurso_generico(foto):
            return False
        archivo = str(foto.get("archivo") or "")
        if archivo and archivo in self.archivos:
            return False
        try:
            original = Path(foto["original"])
            digest = sha256_archivo(original)
            h = huella(original)
        except (KeyError, OSError, ValueError, TypeError):
            return False
        if digest in self.sha256 or any((h ^ prev).bit_count() <= 4 for prev in self.huellas):
            return False
        if archivo:
            self.archivos.add(archivo)
        self.sha256.add(digest)
        self.huellas.append(h)
        return True

def video_apto(art, video):
    if not isinstance(video, dict) or not video.get("autor") or not video.get("titulo"):
        return False
    a = palabras(str(getattr(art, "titulo", "")) + " " + str(getattr(art, "entradilla", "")))
    v = palabras(video.get("titulo"))
    # Embedding is not a licence to download or rehost its thumbnail/frames.
    return bool(a and v and len(a & v) >= min(2, len(v)) and len(a & v) / len(v) >= .33)


def manifiesto(fotos):
    salida = []
    for f in fotos:
        origen = Path(f["original"])
        salida.append({"archivo": f.get("archivo"), "autor": f.get("autor"), "licencia": f.get("licencia"),
                       "fuente": f.get("fuente") or "", "licencia_url": f.get("licencia_url") or "",
                       "evidencia_licencia": f.get("evidencia_licencia") or {}, "sha256": hashlib.sha256(origen.read_bytes()).hexdigest(),
                       "ilustracion": bool(f.get("ilustracion"))})
    return salida


def sha256_archivo(ruta):
    h = hashlib.sha256()
    with Path(ruta).open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def short_acreditado(short):
    if not isinstance(short, dict):
        return False
    audio = short.get("audio")
    if not re.fullmatch(r"[a-f0-9]{64}", str(short.get("sha256_video", ""))):
        return False
    if (not isinstance(audio, dict) or not audio.get("modelo") or not audio.get("licencia")
            or not url_publica(audio.get("fuente")) or not re.fullmatch(r"[a-f0-9]{64}", str(audio.get("sha256_modelo", "")))):
        return False
    fotos = short.get("medios")
    if not isinstance(fotos, list) or not fotos:
        return False
    for f in fotos:
        if not isinstance(f, dict) or not f.get("archivo") or not f.get("autor") or not re.fullmatch(r"[a-f0-9]{64}", str(f.get("sha256", ""))):
            return False
        lice = normal(f.get("licencia"))
        if lice not in ROTULOS:
            return False
        if f.get("ilustracion") and str(f.get("archivo", "")).startswith("vineta:"):
            continue
        if not (url_publica(f.get("fuente")) or (isinstance(f.get("evidencia_licencia"), dict) and f["evidencia_licencia"].get("prueba") and f["evidencia_licencia"].get("revisado_por"))):
            return False
        if lice in {"cc by", "cc by sa"} and not url_publica(f.get("licencia_url")):
            return False
    return True
