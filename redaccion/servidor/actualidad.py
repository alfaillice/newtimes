"""Filtro temporal de actualidad. Nunca usa fechaModified/updated ni la fecha de consulta."""
import email.utils
import json
import re
from datetime import datetime, timedelta
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Madrid")
MAX_HORAS = 24


def fecha_publicacion(valor):
    if not isinstance(valor, str) or not re.search(r"\d{2}:\d{2}", valor):
        return None
    try:
        d = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
    except ValueError:
        try:
            d = email.utils.parsedate_to_datetime(valor)
        except (ValueError, TypeError, OverflowError):
            return None
    return d.astimezone(TZ) if d and d.tzinfo is not None else None


def reciente(valor, ahora=None, horas=MAX_HORAS):
    ahora = (ahora or datetime.now(TZ)).astimezone(TZ)
    d = fecha_publicacion(valor)
    return bool(d and timedelta(0) <= ahora - d <= timedelta(hours=min(horas, MAX_HORAS)))



def fecha_minima_novedad(valor):
    """Si solo conocemos el día, usamos su comienzo, nunca una hora inventada."""
    if isinstance(valor, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        try:
            return datetime.fromisoformat(valor).replace(tzinfo=TZ)
        except ValueError:
            return None
    return fecha_publicacion(valor)


class Metadatos(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.fechas = []
        self.autores = []
        self.imagenes = []
        self.ld = False
        self.fragmentos = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            k = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if k in {"article:published_time", "datepublished", "pubdate", "publish-date", "parsely-pub-date", "date_published"}:
                self.fechas.append(a.get("content"))
            if k in {"author", "article:author", "parsely-author", "byline", "dc.creator"}:
                self.autores.append(a.get("content") or "")
            if k in {"og:image", "og:image:url", "og:image:secure_url", "twitter:image"}:
                self.imagenes.append(a.get("content") or "")
        elif tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.ld, self.fragmentos = True, []

    def handle_data(self, datos):
        if self.ld:
            self.fragmentos.append(datos)

    def handle_endtag(self, tag):
        if tag != "script" or not self.ld:
            return
        self.ld = False
        try:
            datos = json.loads("".join(self.fragmentos))
        except (ValueError, TypeError):
            return
        def recorrer(n):
            if isinstance(n, list):
                for x in n:
                    recorrer(x)
            elif isinstance(n, dict):
                tipos = n.get("@type", [])
                if isinstance(tipos, str):
                    tipos = [tipos]
                if any(t in {"NewsArticle", "Article", "ReportageNewsArticle", "AnalysisNewsArticle", "BlogPosting", "LiveBlogPosting"} for t in tipos):
                    self.fechas.append(n.get("datePublished"))
                    autores = n.get("author") or []
                    for autor in autores if isinstance(autores, list) else [autores]:
                        if isinstance(autor, dict):
                            self.autores.append(autor.get("name", ""))
                        elif isinstance(autor, str):
                            self.autores.append(autor)
                recorrer(n.get("@graph"))
        recorrer(datos)


def metadatos(pagina):
    p = Metadatos()
    p.feed(pagina)
    return p


def fecha_comprobada(rss, pagina):
    """Si RSS y página discrepan, manda la publicación original más antigua."""
    originales = metadatos(pagina).fechas
    fechas = [fecha_publicacion(x) for x in [rss, *originales]]
    fechas = [x for x in fechas if x is not None]
    if not fechas:
        return ""
    # Una fecha original explícita sin hora no sirve para probar actualidad,
    # pero sí impide que un RSS más reciente rejuvenezca una noticia anterior.
    antigua = min(fechas)
    for valor in originales:
        if isinstance(valor, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor.strip()):
            dia = fecha_minima_novedad(valor.strip())
            if dia and dia.date() < antigua.date():
                antigua = dia
    return antigua.isoformat()


def commons_de_fuente(pagina):
    """Solo una imagen de portada cuyo archivo original puede verificarse en Commons.
    La licencia y relevancia se comprueban después contra la API de Commons.
    """
    for url in metadatos(pagina).imagenes:
        p = urlsplit(url)
        if p.scheme != "https" or p.hostname != "upload.wikimedia.org":
            continue
        partes = p.path.strip("/").split("/")
        if partes[:2] != ["wikipedia", "commons"]:
            continue
        if len(partes) >= 7 and partes[2] == "thumb":
            nombre = partes[5]
        elif len(partes) == 5:
            nombre = partes[4]
        else:
            continue
        nombre = unquote(nombre)
        if re.search(r"\.(?:jpg|jpeg|png|webp)$", nombre, re.I) and not any(x in nombre for x in ("/", "\\", "\n")):
            return "File:" + nombre.replace("_", " ")
    return None

def agencia_autor(pagina):
    """Solo acepta nombres inequívocos de agencias en metadatos de autor del artículo."""
    alias = {"efe":"efe.com", "agencia efe":"efe.com", "europa press":"europapress.es",
             "agencia europa press":"europapress.es", "reuters":"reuters.com",
             "afp":"afp.com", "agence france presse":"afp.com", "associated press":"apnews.com",
             "the associated press":"apnews.com", "ap":"apnews.com"}
    firmas = {alias.get(re.sub(r"[^a-z ]", " ", str(a).lower()).strip()) for a in metadatos(pagina).autores}
    firmas.discard(None)
    return next(iter(firmas)) if len(firmas) == 1 else ""
