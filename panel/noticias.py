"""Operaciones del panel sobre el repositorio: noticias, medios y fichas de los agentes.
Cada cambio se valida con build.py --check y se publica con commit y push a main."""
import fcntl
import hashlib
import io
import json
import os
import re
import subprocess
import threading
import unicodedata
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import markdown
import yaml

import usuarios

# El panel y el render utilizan la misma puerta de calidad.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control_medios import evidencia_licencia
from control_editorial import url_publica

CLON = Path(os.environ.get("NEWTIMES_PANEL_CLON", str(usuarios.DATOS / "clon")))
MARCA_LOCAL = Path("/srv/newtimes/.editorial-local")
REMOTO = os.environ.get("NEWTIMES_PANEL_REMOTO", "git@github.com:alfaillice/newtimes.git")
MARCA_PUBLICACION = Path(os.environ.get("NEWTIMES_PUBLICACION_MARCA", "/srv/newtimes/.publicacion-pendiente"))


def remoto():
    # Una migración activa nunca cae silenciosamente al remoto externo.
    if MARCA_LOCAL.exists():
        local = MARCA_LOCAL.read_text(encoding="utf-8").strip()
        if local != "/srv/newtimes/editorial.git" or not Path(local).is_dir():
            raise Error("repositorio editorial local no disponible")
        return local
    return REMOTO
LOCK = usuarios.DATOS / ".lock"
WEB = "https://newtimes.news"
TZ = ZoneInfo("Europe/Madrid")
ID_RE = re.compile(r"^(es|en|fr)/\d{4}/\d{2}/\d{2}/[a-z0-9-]+\.md$")
MEDIO_RE = re.compile(r"^subidas/\d{4}/\d{2}/[a-z0-9-]+\.(jpg|png)$")
LICENCIAS = {"propia": "Foto propia", "kit-de-prensa": "Kit de prensa", "cc0": "CC0", "cc-by": "CC BY",
             "cc-by-sa": "CC BY-SA", "dominio-publico": "Dominio público", "pexels": "Pexels",
             "unsplash": "Unsplash", "uso-oficial": "Uso oficial"}
MAX_SUBIDA = 12 * 1024 * 1024
ENV = {**os.environ,
       "GIT_SSH_COMMAND": "ssh -i /opt/newtimes/.ssh/id_redactor -o IdentitiesOnly=yes",
       "GIT_AUTHOR_NAME": "Panel de supervisión", "GIT_AUTHOR_EMAIL": "supervision@newtimes.news",
       "GIT_COMMITTER_NAME": "Panel de supervisión", "GIT_COMMITTER_EMAIL": "supervision@newtimes.news"}
BASE = {"es": WEB, "en": WEB + "/en", "fr": WEB + "/fr"}
MINIMO_PALABRAS = 300
MEDIOS = re.compile(
    r"(?<![\w-])(BBC|Guardian|The Guardian|Al Jazeera|AFP|Reuters|Europa Press|EFE|El País|El Mundo|ABC|"
    r"OKDiario|20minutos|Xataka|HardZone|TechCrunch|The Verge|Tom's Hardware|Bloomberg|CNN|Euronews)(?![\w])")
_cerrojo = threading.RLock()


class Error(Exception):
    pass


def git(*args, timeout=180):
    r = subprocess.run(["git", "-C", str(CLON), *args], env=ENV, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise Error("git " + args[0] + ": " + (r.stderr or r.stdout).strip()[-400:])
    return r.stdout


def preparar():
    if not (CLON / ".git").exists():
        CLON.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["git", "clone", "-q", remoto(), str(CLON)], env=ENV, capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise Error("no se pudo clonar el repositorio: " + r.stderr[-300:])
    if MARCA_LOCAL.exists() and (git("remote", "get-url", "origin").strip() != remoto() or
                                git("remote", "get-url", "--push", "origin").strip() != remoto()):
        raise Error("el clon de supervisión aún no apunta al repositorio editorial local")
    if git("status", "--porcelain").strip():
        raise Error("hay cambios locales pendientes; no se descartan ni se sobrescriben")
    git("fetch", "-q", "origin", "main")
    # Una publicación local no enviada debe resolverse, nunca eliminarse.
    if git("rev-list", "origin/main..HEAD").strip():
        raise Error("hay una revisión local pendiente de publicación; requiere revisión")
    git("merge", "-q", "--ff-only", "origin/main")


def con_cerrojo(fn):
    def envoltura(*a, **k):
        with _cerrojo:
            LOCK.parent.mkdir(parents=True, exist_ok=True)
            with open(LOCK, "w") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                try:
                    return fn(*a, **k)
                finally:
                    fcntl.flock(f, fcntl.LOCK_UN)
    return envoltura


def validar():
    r = subprocess.run(["python3", "build.py", "--check"], cwd=str(CLON), env=ENV,
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise Error("la validación del sitio no pasa: " + (r.stdout + r.stderr).strip()[-600:])


def solicitar_publicacion():
    try:
        MARCA_PUBLICACION.touch()
        return "Guardado. Reconstrucción solicitada; todavía no confirmada en la web."
    except OSError:
        return "Guardado. No se pudo avisar al actualizador; publicación pendiente de su ciclo periódico."


def publicar(mensaje, rutas, comprobar_imagen=None):
    """Valida y registra la revisión; jamás borra un commit pendiente ni promete un render."""
    antes = git("rev-parse", "HEAD").strip()
    relativas = [str(r.relative_to(CLON)) for r in rutas]
    try:
        git("add", "-A", "--", *relativas)
        if not git("status", "--porcelain", "--untracked-files=no").strip():
            raise Error("no hay ningún cambio que guardar")
        validar()
        if comprobar_imagen:
            r = subprocess.run(["python3", "build.py", "--check-media", comprobar_imagen],
                               cwd=str(CLON), env=ENV, capture_output=True, text=True, timeout=120)
            if r.returncode:
                raise Error("la imagen no se puede publicar: " + (r.stdout + r.stderr).strip()[-600:])
        git("commit", "-q", "-m", mensaje)
    except Exception:
        # Antes de crear el commit, deshacer solamente las rutas de la operación.
        if git("rev-parse", "HEAD").strip() == antes:
            for rel in relativas:
                if git("ls-tree", antes, "--", rel).strip():
                    git("restore", "--source", antes, "--staged", "--worktree", "--", rel)
                else:
                    git("rm", "-q", "--cached", "--ignore-unmatch", "--", rel)
                    (CLON / rel).unlink(missing_ok=True)
        raise
    try:
        git("push", "-q", "origin", "HEAD:main")
    except Error:
        # Reintento únicamente si los cambios remotos no tocan nuestras rutas.
        # Si coinciden, se conserva íntegro el commit para revisión humana.
        try:
            git("fetch", "-q", "origin", "main")
            if not git("rev-list", "origin/main..HEAD").strip():
                return solicitar_publicacion()  # el primer push sí llegó
            base = git("merge-base", "HEAD", "origin/main").strip()
            remoto_cambios = set(git("diff", "--name-only", base, "origin/main").splitlines())
            propios = set(git("diff", "--name-only", base, "HEAD").splitlines())
            if remoto_cambios & propios:
                raise Error("edición concurrente del mismo archivo")
            git("rebase", "origin/main")
            validar()
            git("push", "-q", "origin", "HEAD:main")
        except Exception as exc:
            subprocess.run(["git", "-C", str(CLON), "rebase", "--abort"], env=ENV, capture_output=True)
            raise Error("revisión guardada localmente, pero no publicada: sincronización pendiente; "
                        "no se han descartado los cambios") from exc
    return solicitar_publicacion()


# ---------------------------------------------------------------- lectura

def front_matter(texto):
    partes = texto.split("---", 2)
    if len(partes) < 3:
        return {}, ""
    return yaml.safe_load(partes[1]) or {}, partes[2]


def cargar_noindex():
    try:
        datos = yaml.safe_load((CLON / "config/noindex_temporal.yaml").read_text(encoding="utf-8")) or {}
        return set(datos.get("noindex_temporal") or [])
    except OSError:
        return set()


def avisos(meta, cuerpo, palabras, medios_distintos, imagenes, en_noindex):
    """Avisos de calidad de una noticia. A los artículos propios no se les exigen fuentes."""
    propio = meta.get("propio") is True
    lista = []
    if palabras < MINIMO_PALABRAS:
        lista.append(f"menos de {MINIMO_PALABRAS} palabras")
    if medios_distintos < 2 and not propio:
        lista.append("un solo medio")
    if not meta.get("imagen"):
        lista.append("sin imagen")
    elif imagenes < 2:
        lista.append("una sola imagen")
    im = meta.get("imagen") or {}
    if isinstance(im, dict) and (im.get("url") or im.get("archivo")) and not (im.get("commons") or im.get("buscar")) and not evidencia_licencia(im):
        lista.append("imagen sin derechos acreditados; no basta con guardar la URL")
    nombrados = sorted({m.group(1) for m in MEDIOS.finditer(cuerpo)})
    if nombrados and not propio:
        lista.append("nombra medios: " + ", ".join(nombrados))
    if en_noindex:
        lista.append("noindex temporal")
    return lista

def ruta_de(id_):
    if not ID_RE.match(id_ or ""):
        raise Error("identificador de noticia no válido")
    p = CLON / "content" / id_
    if not p.is_file():
        raise Error("la noticia ya no existe en el repositorio")
    return p


def leer(id_):
    partes = ruta_de(id_).read_text(encoding="utf-8").split("---", 2)
    return (yaml.safe_load(partes[1]) or {}), partes[2].strip()


def escribir(ruta, meta, cuerpo):
    cabecera = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=10000)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("---\n" + cabecera + "---\n\n" + cuerpo + "\n", encoding="utf-8")


def configuracion():
    if not (CLON / "config/site.yaml").exists():  # primera petición tras instalar: aún no hay clon
        con_cerrojo(preparar)()
    return yaml.safe_load((CLON / "config/site.yaml").read_text(encoding="utf-8"))


def secciones():
    """{edición activa: [(slug, nombre)]}"""
    return {c: [(s["slug"], s["nombre"]) for s in e["secciones"]]
            for c, e in configuracion()["ediciones"].items() if e.get("activa") and c in ("es", "en")}


def seccion_equivalente(slug_es, edicion):
    todas = secciones()
    base = [s for s, _ in todas["es"]]
    if edicion == "es" or slug_es not in base:
        return slug_es
    destino = todas.get(edicion, [])
    i = base.index(slug_es)
    return destino[i][0] if i < len(destino) else ""


@con_cerrojo
def listar():
    preparar()
    noindex = cargar_noindex()
    filas = []
    for ruta in (CLON / "content").glob("*/*/*/*/*.md"):
        rel = ruta.relative_to(CLON / "content")
        ed = rel.parts[0]
        try:
            meta, cuerpo = front_matter(ruta.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        palabras = len(re.findall(r"\w+", cuerpo))
        medios = {str(x.get("medio", "")).strip().lower() for x in (meta.get("fuentes") or []) if isinstance(x, dict)}
        medios.discard("")
        propio = meta.get("propio") is True
        imagenes = (1 if meta.get("imagen") else 0) + len(meta.get("imagenes") or [])
        en_noindex = f"{ed}/{ruta.stem}" in noindex
        indexable = palabras >= MINIMO_PALABRAS and (propio or len(medios) >= 2) and not en_noindex
        filas.append({
            "id": "/".join(rel.parts), "fecha": str(meta.get("fecha", ""))[:16].replace("T", " "),
            "ed": ed, "seccion": meta.get("seccion", ""),
            "firma": meta.get("autor") if propio else meta.get("agente", ""), "propio": propio,
            "titulo": str(meta.get("titulo", ruta.stem)),
            "url": BASE.get(ed, WEB) + "/" + "/".join(rel.parts[1:-1]) + "/" + ruta.stem + "/",
            "palabras": palabras, "medios": len(medios), "imagenes": imagenes, "indexable": indexable,
            "avisos": avisos(meta, cuerpo, palabras, len(medios), imagenes, en_noindex),
        })
    filas.sort(key=lambda f: f["fecha"], reverse=True)
    return filas


@con_cerrojo
def abrir(id_):
    preparar()
    meta, cuerpo = leer(id_)
    revision = hashlib.sha256(ruta_de(id_).read_bytes()).hexdigest()
    return meta, cuerpo, revision


class _RevisionPublica(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            a = dict(attrs)
            if a.get("name", "").startswith("newtimes-"):
                self.meta[a["name"]] = a.get("content", "")


def estado_publicacion(id_, meta, revision):
    ed, *resto = id_.split("/")
    url = BASE[ed] + "/" + "/".join(resto)[:-3] + "/"
    try:
        pet = urllib.request.Request(url + "?revision=" + revision,
                                     headers={"Cache-Control": "no-cache", "User-Agent": "NewTimes-Supervision"})
        with urllib.request.urlopen(pet, timeout=5) as r:
            if urlparse(r.geturl()).hostname != "newtimes.news" or r.status != 200:
                return "No se pudo confirmar la publicación."
            parser = _RevisionPublica()
            parser.feed(r.read(2 * 1024 * 1024).decode("utf-8", "replace"))
        if parser.meta.get("newtimes-revision") != revision:
            return "Pendiente: la página pública no muestra esta revisión."
        imagen = meta.get("imagen") or {}
        origen = imagen.get("url") or imagen.get("archivo") or imagen.get("commons")
        src = parser.meta.get("newtimes-image", "")
        if origen and parser.meta.get("newtimes-image-origin") != hashlib.sha256(str(origen).encode()).hexdigest():
            return "Texto publicado, pero la imagen seleccionada no está visible (revisa acreditación, duplicados y render)."
        if imagen and not src:
            return "Texto publicado, pero no se ha renderizado la imagen solicitada."
        if src:
            if not re.fullmatch(r"/img/n/[a-f0-9]{16}-1200\.jpg", src):
                return "Revisión visible; la imagen requiere comprobación."
            with urllib.request.urlopen(WEB + src + "?revision=" + revision, timeout=5) as r:
                if urlparse(r.geturl()).hostname != "newtimes.news" or r.status != 200 or not r.headers.get("Content-Type", "").startswith("image/"):
                    return "Texto publicado, pero el recurso de imagen no responde correctamente."
        extras = len(meta.get("imagenes") or [])
        if extras and parser.meta.get("newtimes-extra-images") != str(extras):
            return "Revisión visible, pero faltan imágenes adicionales."
        if meta.get("video") and parser.meta.get("newtimes-video") != str((meta["video"].get("id") if isinstance(meta["video"], dict) else meta["video"])):
            return "Revisión visible, pero el vídeo solicitado no está visible."
        return "Revisión publicada y comprobada en la web." if src else "Revisión publicada; sin imagen principal."
    except (OSError, ValueError):
        return "Publicación sin confirmar: no se pudo comprobar la página pública."


# ---------------------------------------------------------------- texto

class _Revisor(HTMLParser):
    PERMITIDAS = {"p", "br", "hr", "em", "strong", "a", "ul", "ol", "li", "h2", "h3", "h4", "blockquote", "code",
                  "pre", "table", "thead", "tbody", "tr", "th", "td", "sup", "sub", "div", "dl", "dt", "dd", "abbr"}

    def __init__(self):
        super().__init__()
        self.problema = ""

    def handle_starttag(self, tag, attrs):
        if tag not in self.PERMITIDAS:
            self.problema = f"el texto genera una etiqueta no permitida ({tag}); las fotos se añaden en los campos de imagen"
        for nombre, valor in attrs:
            if nombre == "href":
                limpio = re.sub(r"[\x00-\x20]", "", valor or "")
                esquema = urlparse(limpio).scheme.lower()
                if esquema not in ("", "http", "https", "mailto"):
                    self.problema = "hay un enlace con una dirección no permitida"
            elif nombre not in ("title", "class", "id", "style", "rel"):
                self.problema = f"atributo no permitido en el texto ({nombre})"


def revisar_cuerpo(cuerpo):
    cuerpo = re.sub(r"\n{3,}", "\n\n", cuerpo.replace("\r", "")).strip()
    if not cuerpo:
        raise Error("el cuerpo no puede estar vacío")
    if "{" in cuerpo or "}" in cuerpo:
        raise Error("el cuerpo no puede contener llaves { }")
    r = _Revisor()
    r.feed(markdown.markdown(cuerpo.replace("<", "&lt;"), extensions=["extra", "sane_lists"], output_format="html"))
    if r.problema:
        raise Error(r.problema)
    return cuerpo


def slug_de(titulo):
    t = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode().lower()
    palabras = re.findall(r"[a-z0-9]+", t)
    cortas = {"el", "la", "los", "las", "un", "una", "de", "del", "al", "a", "en", "y", "the", "of", "to", "an"}
    utiles = [p for p in palabras if p not in cortas] or palabras
    return "-".join(utiles[:8])[:90].strip("-") or "articulo"


def fuentes_desde(texto):
    res = []
    for linea in texto.replace("\r", "").split("\n"):
        if not linea.strip():
            continue
        p = [x.strip() for x in linea.split("|")]
        if len(p) < 2 or not p[0] or not p[-1].startswith("https://"):
            raise Error("cada fuente se escribe como: Medio | Título | https://dirección")
        f = {"medio": p[0], "url": p[-1]}
        if len(p) > 2:
            f["titulo"] = " | ".join(p[1:-1])
        res.append(f)
    return res


# ---------------------------------------------------------------- medios

def lista_medios():
    res = []
    for ficha in (CLON / "static/subidas").glob("*/*/*.json"):
        try:
            d = json.loads(ficha.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        res.append(d)
    return sorted(res, key=lambda d: d.get("subido", ""), reverse=True)


def ficha_de(archivo):
    if not MEDIO_RE.match(archivo or ""):
        raise Error("medio no válido")
    p = CLON / "static" / archivo
    if not p.is_file():
        raise Error("el archivo ya no existe")
    return p, p.with_suffix(".json")


def _datos_medio(f, quien):
    lic = f.get("licencia", "").strip()
    autor, fuente = f.get("autor", "").strip(), f.get("fuente", "").strip()
    if lic not in LICENCIAS:
        raise Error("elige una licencia")
    if not autor:
        raise Error("indica el autor de la imagen")
    if not f.get("derechos") or not f.get("prueba", "").strip():
        raise Error("confirma los derechos e indica la prueba de licencia o de autoría")
    datos = {"autor": autor, "licencia": lic, "fuente": fuente,
             "licencia_url": f.get("licencia_url", "").strip(),
             "alt": f.get("alt", "").strip(), "pie": f.get("pie", "").strip(),
             "evidencia_licencia": {"revisado_por": quien, "fecha": datetime.now(TZ).isoformat(timespec="seconds"),
                                    "prueba": f["prueba"].strip()}}
    if not evidencia_licencia(datos):
        raise Error("la acreditación no es válida: revisa autor, página de origen HTTPS y URL de licencia CC si corresponde")
    return datos


def _preparar_subida(datos, nombre, f, quien):
    """Reescala y vuelve a codificar la imagen (sin metadatos EXIF) y escribe su ficha."""
    from PIL import Image, ImageOps
    if len(datos) > MAX_SUBIDA:
        raise Error("la imagen pasa de 12 MB")
    if not f.get("derechos"):
        raise Error("confirma que tienes derecho a publicar la imagen")
    info = _datos_medio(f, quien)
    try:
        im = Image.open(io.BytesIO(datos))
        if im.format not in ("JPEG", "PNG", "WEBP"):
            raise Error("solo se admiten imágenes JPG, PNG o WebP")
        im = ImageOps.exif_transpose(im)
        im.thumbnail((1600, 1600))
    except Error:
        raise
    except Exception:  # noqa: BLE001
        raise Error("el archivo no es una imagen válida")
    ahora = datetime.now(TZ)
    carpeta = CLON / "static/subidas" / f"{ahora:%Y}" / f"{ahora:%m}"
    carpeta.mkdir(parents=True, exist_ok=True)
    base = slug_de(Path(nombre or "imagen").stem)
    stem, n = f"{ahora:%d%H%M}-{base}"[:80], 1
    while list(carpeta.glob(stem + ".*")):
        n += 1
        stem = f"{ahora:%d%H%M}-{base}"[:76] + f"-{n}"
    transparente = im.mode in ("RGBA", "LA", "P")
    destino = carpeta / (stem + (".png" if transparente else ".jpg"))
    if transparente:
        im.convert("RGBA").save(destino, "PNG", optimize=True)
    else:
        im.convert("RGB").save(destino, "JPEG", quality=85, optimize=True)
    archivo = destino.relative_to(CLON / "static").as_posix()
    ficha = destino.with_suffix(".json")
    ficha.write_text(json.dumps({"archivo": archivo, **info, "subido": ahora.isoformat(timespec="seconds")},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    return archivo, [destino, ficha]


@con_cerrojo
def subir(datos, nombre, f, quien):
    preparar()
    archivo, rutas = _preparar_subida(datos, nombre, f, quien)
    publicar(f"Supervisión: subir imagen {archivo} ({quien})", rutas)
    return "Imagen subida. Ya se puede elegir en los artículos."


@con_cerrojo
def editar_medio(archivo, f, quien):
    preparar()
    _, ficha = ficha_de(archivo)
    d = json.loads(ficha.read_text(encoding="utf-8"))
    d.update(_datos_medio(f, quien))
    ficha.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    publicar(f"Supervisión: editar ficha de {archivo} ({quien})", [ficha])
    return "Ficha guardada. Los artículos que ya usan la imagen conservan el crédito con el que se guardaron."


@con_cerrojo
def borrar_medio(archivo, quien):
    preparar()
    p, ficha = ficha_de(archivo)
    for md in (CLON / "content").glob("*/*/*/*/*.md"):
        if archivo in md.read_text(encoding="utf-8"):
            raise Error("la imagen está en uso en " + md.stem)
    p.unlink()
    ficha.unlink(missing_ok=True)
    publicar(f"Supervisión: borrar imagen {archivo} ({quien})", [p, ficha])
    return "Imagen borrada."


# ---------------------------------------------------------------- imagen y vídeo de un artículo

def clave_extra(im):
    return im.get("archivo") or im.get("commons") or im.get("url") or "|".join(str(x) for x in (im.get("buscar") or []))


def lineas_extras(imagenes):
    out = []
    for im in imagenes or []:
        if not isinstance(im, dict):
            continue
        if im.get("archivo"):
            out.append(str(im["archivo"]))
        elif im.get("commons"):
            out.append(str(im["commons"]))
        elif im.get("url"):
            out.append(str(im["url"]))
        elif isinstance(im.get("buscar"), list):
            out.append("buscar: " + " | ".join(str(x) for x in im["buscar"]))
    return "\n".join(out)


def _desde_biblioteca(archivo):
    _, ficha = ficha_de(archivo)
    d = json.loads(ficha.read_text(encoding="utf-8"))
    im = {"archivo": archivo, "autor": d["autor"], "licencia": d["licencia"], "historica": True}
    for k in ("fuente", "licencia_url", "evidencia_licencia", "alt", "pie"):
        if d.get(k):
            im[k] = d[k]
    if not evidencia_licencia(im):
        raise Error("la ficha de biblioteca no tiene derechos acreditados; revisa primero su ficha en Medios")
    return im


def extras_desde(texto, anteriores):
    previos = {clave_extra(im): im for im in (anteriores or []) if isinstance(im, dict)}
    res = []
    for linea in texto.replace("\r", "").split("\n"):
        s = linea.strip()
        if not s:
            continue
        if s in previos:
            res.append(previos[s])
            continue
        if s.startswith("subidas/"):
            im = _desde_biblioteca(s)
        elif s.startswith("File:"):
            im = {"commons": s}
        elif s.startswith("https://"):
            raise Error("las imágenes adicionales por URL no llevan licencia: súbelas con su autor y licencia, "
                        "o usa Commons (File:…) o una búsqueda")
        elif s.lower().startswith("buscar:"):
            im = {"buscar": [t.strip() for t in s[7:].split("|") if t.strip()]}
        else:
            im = {"buscar": [s]}
        anterior = previos.get(clave_extra(im))
        res.append(anterior or im)
    if len(res) > 4:
        raise Error("como máximo 4 imágenes adicionales")
    return res


def aplicar_medios(meta, f, archivos, quien):
    """Aplica a meta los campos de imagen y vídeo del formulario. Devuelve los archivos nuevos subidos."""
    nuevas = []
    imagen = dict(meta.get("imagen") or {})
    url, commons = f.get("url", "").strip(), f.get("commons", "").strip()
    buscar = [x.strip() for x in f.get("buscar", "").splitlines() if x.strip()]
    biblioteca = f.get("biblioteca", "").strip()
    viejo_buscar = [str(x) for x in imagen["buscar"]] if isinstance(imagen.get("buscar"), list) else []
    subida = archivos.get("subida")
    # Los campos llegan rellenos con lo guardado antes: manda solo el que se ha cambiado
    activos = []
    if subida:
        activos.append("subida")
    if biblioteca and biblioteca != str(imagen.get("archivo") or ""):
        activos.append("biblioteca")
    if url and url != str(imagen.get("url") or ""):
        activos.append("url")
    if commons and commons != str(imagen.get("commons") or ""):
        activos.append("commons")
    if buscar and buscar != viejo_buscar:
        activos.append("buscar")
    if len(activos) > 1:
        raise Error("usa un solo origen para la imagen principal (archivo, biblioteca, URL, Commons o búsqueda)")
    origen = activos[0] if activos else ""
    if not origen and url and f.get("derechos"):
        origen = "url"  # permite subsanar la acreditación de una URL ya guardada
    if origen:
        for k in ("url", "commons", "buscar", "archivo", "autor", "licencia", "licencia_url", "fuente", "historica", "commons_fuente", "evidencia_licencia", "archivo_commons", "descripcion_commons", "minimo"):
            imagen.pop(k, None)
    if origen == "subida":
        _datos_medio(f, quien)  # comprueba los datos sin escribir archivos todavía
    elif origen == "biblioteca":
        imagen.update({k: v for k, v in _desde_biblioteca(biblioteca).items() if k not in ("alt", "pie")})
    elif origen == "url":
        if not url_publica(url):
            raise Error("la URL de la imagen debe ser una dirección HTTPS pública")
        datos = _datos_medio(f, quien)
        imagen.update({"url": url, **datos})
    elif origen == "commons":
        imagen["commons"] = commons
    elif origen == "buscar":
        imagen["buscar"] = buscar
    if any(imagen.get(k) for k in ("url", "commons", "buscar", "archivo")):
        for k in ("alt", "pie"):
            v = f.get(k, "").strip()
            if v:
                imagen[k] = v
            else:
                imagen.pop(k, None)
        meta["imagen"] = imagen
    extras = extras_desde(f.get("extras", ""), meta.get("imagenes"))
    if extras:
        meta["imagenes"] = extras
    else:
        meta.pop("imagenes", None)
    video = f.get("video", "").strip()
    actual = meta.get("video")
    id_actual = str(actual.get("id") if isinstance(actual, dict) else actual or "")
    if not video:
        meta.pop("video", None)
    else:
        m = re.search(r"(?:youtu\.be/|[?&]v=|/embed/|/shorts/|^)([A-Za-z0-9_-]{11})(?:[?&#/]|$)", video)
        if not m:
            raise Error("pega la dirección del vídeo de YouTube o su identificador de 11 caracteres")
        autor = f.get("video_autor", "").strip()
        titulo = f.get("video_titulo", "").strip()
        previo = dict(actual) if isinstance(actual, dict) and m.group(1) == id_actual else {}
        previo.update({"id": m.group(1), "autor": autor, "titulo": titulo})
        meta["video"] = {k: v for k, v in previo.items() if v}
    if origen == "subida":
        archivo, nuevas = _preparar_subida(subida[1], subida[0], f, quien)
        meta["imagen"] = _desde_biblioteca(archivo)
    return nuevas


# ---------------------------------------------------------------- noticias

def _texto_basico(f):
    titulo = " ".join(f.get("titulo", "").split())
    entradilla = " ".join(f.get("entradilla", "").split())
    if not titulo:
        raise Error("el titular no puede estar vacío")
    if not entradilla:
        raise Error("la entradilla no puede estar vacía")
    return titulo, entradilla


@con_cerrojo
def crear(u, f, archivos):
    preparar()
    titulo, entradilla = _texto_basico(f)
    edicion, _, seccion = f.get("destino", "").partition(":")
    if seccion not in [s for s, _ in secciones().get(edicion, [])]:
        raise Error("elige la sección")
    cuerpo = revisar_cuerpo(f.get("cuerpo", ""))
    ahora = datetime.now(TZ).replace(microsecond=0)
    meta = {"titulo": titulo, "entradilla": entradilla, "seccion": seccion, "propio": True,
            "autor": u.get("nombre") or u["usuario"]}
    if u.get("bio"):
        meta["autor_bio"] = " ".join(u["bio"].split())
    meta["fecha"] = ahora.isoformat()
    if f.get("lugar", "").strip():
        meta["lugar"] = f["lugar"].strip()
    meta["destacado"] = bool(f.get("destacado")) and usuarios.puede(u, "editar")
    etiquetas = [e.strip() for e in f.get("etiquetas", "").split(",") if e.strip()]
    if etiquetas:
        meta["etiquetas"] = etiquetas[:8]
    meta["fuentes"] = fuentes_desde(f.get("fuentes", ""))
    nuevas = aplicar_medios(meta, f, archivos, u["usuario"])
    carpeta = CLON / "content" / edicion / f"{ahora:%Y/%m/%d}"
    base, n = slug_de(titulo), 1
    slug = base
    while (carpeta / f"{slug}.md").exists():
        n += 1
        slug = f"{base}-{n}"
    ruta = carpeta / f"{slug}.md"
    escribir(ruta, meta, cuerpo)
    return publicar(f"Supervisión: publicar «{titulo}» ({u['usuario']})", [ruta, *nuevas],
                    ruta.relative_to(CLON).as_posix() if meta.get("imagen") else None)


@con_cerrojo
def editar(id_, u, f, archivos):
    preparar()
    ruta = ruta_de(id_)
    if f.get("revision") != hashlib.sha256(ruta.read_bytes()).hexdigest():
        raise Error("la noticia ha cambiado desde que la abriste; recarga antes de guardar")
    meta, cuerpo_previo = leer(id_)
    imagen_previa = dict(meta.get("imagen") or {})
    titulo, entradilla = _texto_basico(f)
    meta["titulo"], meta["entradilla"] = titulo, entradilla
    cuerpo = f.get("cuerpo", "").replace("\r", "").strip()
    if cuerpo != cuerpo_previo.replace("\r", "").strip():
        cuerpo = revisar_cuerpo(cuerpo)
    if "fuentes" in f:
        fuentes = fuentes_desde(f["fuentes"])
        if fuentes != [{k: x[k] for k in ("medio", "url", "titulo") if x.get(k)} for x in meta.get("fuentes") or []]:
            meta["fuentes"] = fuentes
    if meta.get("propio"):
        edicion = id_.split("/")[0]
        destino_ed, _, seccion = f.get("destino", "").partition(":")
        if destino_ed == edicion and seccion in [s for s, _ in secciones().get(edicion, [])]:
            meta["seccion"] = seccion
    nuevas = aplicar_medios(meta, f, archivos, u["usuario"])
    meta["actualizado"] = datetime.now(TZ).replace(microsecond=0).isoformat()
    meta["supervision"] = {**(meta.get("supervision") or {}), "texto": meta["actualizado"], "por": u["usuario"]}
    if meta.get("imagen") != imagen_previa:
        meta["supervision"]["medios"] = meta["actualizado"]
    escribir(ruta, meta, cuerpo)
    return publicar(f"Supervisión: editar «{titulo}» ({u['usuario']})", [ruta, *nuevas],
                    ruta.relative_to(CLON).as_posix() if meta.get("imagen") and meta["imagen"] != imagen_previa else None)


@con_cerrojo
def editar_solo_medios(id_, u, f, archivos):
    preparar()
    ruta = ruta_de(id_)
    if f.get("revision") != hashlib.sha256(ruta.read_bytes()).hexdigest():
        raise Error("la noticia ha cambiado desde que la abriste; recarga antes de guardar")
    meta, cuerpo = leer(id_)
    antes = json.dumps(meta, sort_keys=True, default=str)
    imagen_previa = dict(meta.get("imagen") or {})
    nuevas = aplicar_medios(meta, f, archivos, u["usuario"])
    if json.dumps(meta, sort_keys=True, default=str) == antes:
        raise Error("no hay ningún cambio que guardar")
    meta["actualizado"] = datetime.now(TZ).replace(microsecond=0).isoformat()
    meta["supervision"] = {**(meta.get("supervision") or {}), "medios": meta["actualizado"], "por": u["usuario"]}
    escribir(ruta, meta, cuerpo)
    return publicar(f"Supervisión: medios de «{meta.get('titulo')}» ({u['usuario']})", [ruta, *nuevas],
                    ruta.relative_to(CLON).as_posix() if meta.get("imagen") and meta["imagen"] != imagen_previa else None)


@con_cerrojo
def retirar(id_, u):
    preparar()
    ruta = ruta_de(id_)
    meta, _ = leer(id_)
    ruta.unlink()
    publicar(f"Supervisión: retirar «{meta.get('titulo', id_)}» ({u['usuario']})", [ruta])
    return "Noticia retirada. Desaparecerá de la web en unos 5 minutos."


# ---------------------------------------------------------------- agentes de IA (usuarios con rol redactor)

@con_cerrojo
def agentes():
    preparar()
    datos = yaml.safe_load((CLON / "config/agentes.yaml").read_text(encoding="utf-8")) or {}
    res = {}
    for ed in ("es", "en"):
        for a in datos.get(ed, []):
            r = res.setdefault(a["slug"], {"slug": a["slug"], "nombre": a["nombre"]})
            r[ed] = {"seccion": a["seccion"], "bio": a.get("bio", "")}
    return res


@con_cerrojo
def editar_agente(slug, f, u):
    preparar()
    ruta = CLON / "config/agentes.yaml"
    nombre = " ".join(f.get("nombre", "").split())
    if not nombre:
        raise Error("el nombre es obligatorio")
    lineas = ruta.read_text(encoding="utf-8").split("\n")
    edicion = actual = None
    hechos = 0
    for i, linea in enumerate(lineas):
        if re.match(r"^(es|en|fr):\s*$", linea):
            edicion, actual = linea.split(":")[0], None
        m = re.match(r"^\s*- slug:\s*(\S+)", linea)
        if m:
            actual = m.group(1)
        if actual != slug or edicion not in ("es", "en"):
            continue
        sangria = linea[:len(linea) - len(linea.lstrip())]
        if linea.lstrip().startswith("nombre:"):
            lineas[i] = f"{sangria}nombre: {json.dumps(nombre, ensure_ascii=False)}"
            hechos += 1
        bio = " ".join(f.get("bio_" + edicion, "").split())
        if linea.lstrip().startswith("bio:") and bio:
            lineas[i] = f"{sangria}bio: {json.dumps(bio, ensure_ascii=False)}"
            hechos += 1
    if not hechos:
        raise Error("no se encontró la ficha del agente")
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    publicar(f"Supervisión: ficha del agente {slug} ({u['usuario']})", [ruta])
    return "Ficha del agente guardada. La web se actualizará en unos 5 minutos."
