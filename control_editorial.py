"""Controles de evidencia de NewTimes. Deterministas y sin llamadas externas.

No se confunde una puntuación léxica, un dominio o un juicio IA con la veracidad.
Los resultados son conservadores; el motor editorial decide publicar o derivar a revisión.
"""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

AGENCIAS = {"efe.com", "europapress.es", "reuters.com", "afp.com", "apnews.com"}
ORIGEN = {"efe": "efe.com", "europa press": "europapress.es", "reuters": "reuters.com", "afp": "afp.com", "associated press": "apnews.com", "ap": "apnews.com"}
TRACKING = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "source"}
VACIAS = set("para como pero sobre entre tras desde hasta este esta estos estas donde cuando ayer hoy tambien segun noticia noticias fuente fuentes their with from this that about after more said says report reports news story new live liveblog the and una uno las los del por con que sus sin una esta fueron frente durante newtimes".split())
ALTO_RIESGO = re.compile(r"\b(alerta[s]? alimentaria[s]?|seguridad alimentaria|retira(?:da|dos|das)? de lotes|retira lotes|retira.{0,30}lotes|lotes? (?:afectad[oa]s?|contaminad[oa]s?)|intoxicaci[oó]n|alimentos? contaminad[oa]s?|food recall|food safety|contaminated|medicamentos? retirad[oa]s?|drug recall|dosis de|tratamiento m[eé]dico|medical advice|presunta financiaci[oó]n ilegal|detenid[oa]s? por|acusad[oa]s? de|arrested (?:for|over)|charged with|criminal investigation|agresi[oó]n sexual|sexual assault|v[ií]ctima[s]? mortales|fallecid[oa]s? por|fatalities)\b", re.I)
HECHO_OFICIAL = re.compile(r"\b(ine|banco de españa|bank of spain|eurostat|aemet|aesan|boe|ipc|inflaci[oó]n|inflation|bundesrat|rfef|sorteo de copa|cup draw|proyecciones econ[oó]micas|economic projections|information commissioner|ico|uefa|fifa|loter[ií]a|onc[eé]|sel ae|court ruling|sentencia judicial|decreto|reglamento|official results)\b", re.I)


def normal(s):
    t = unicodedata.normalize("NFKD", str(s or "").casefold())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in t if not unicodedata.combining(c))))


def tokens(s):
    return {w for w in normal(s).split() if len(w) >= 4 and not w.isdigit() and w not in VACIAS}


def url_publica(url):
    """Forma estricta HTTP(S) segura para una fuente editorial: únicamente HTTPS sin credenciales."""
    try:
        p = urlsplit(str(url or ""))
        host = p.hostname or ""
        return bool(p.scheme == "https" and p.netloc and p.port in (None, 443)
                    and not p.username and not p.password and "." in host
                    and not re.fullmatch(r"[0-9.]+", host) and ":" not in host
                    and not host.endswith((".local", ".internal", ".localhost"))
                    and not any(ord(c) < 32 or c == "\\" for c in str(url)))
    except (ValueError, TypeError):
        return False


def canonica(url):
    if not url_publica(url):
        return ""
    p = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not k.lower().startswith("utm_") and k.lower() not in TRACKING]
    return urlunsplit(("https", p.hostname.lower().removeprefix("www."), p.path.rstrip("/") or "/", urlencode(sorted(q)), ""))


def grupo(url, admitidos):
    if not url_publica(url):
        return None
    host = urlsplit(url).hostname.lower()
    encontrados = [d for d in admitidos if host == d or host.endswith("." + d)]
    return min(encontrados, key=len) if encontrados else None


def es_primaria(url, fuertes):
    d = grupo(url, fuertes)
    return bool(d and d not in AGENCIAS and d != "agenciasinc.es" and len(urlsplit(url).path.strip("/")) >= 3)


def riesgo(titulo, entradilla=""):
    texto = f"{titulo} {entradilla}"
    return bool(ALTO_RIESGO.search(texto))


def necesita_primaria(titulo, entradilla="", seccion=""):
    return riesgo(titulo, entradilla) or bool(HECHO_OFICIAL.search(f"{titulo} {entradilla}")) or seccion in {"loterias", "lotteries"}


def alerta_titulos(titulo, titulo_fuente):
    """Indicio para revisión, nunca prueba de que una fuente sea incorrecta."""
    a, b = tokens(titulo), tokens(titulo_fuente)
    return len(a) >= 4 and len(b) >= 4 and len(a & b) == 0


def _shingles(texto):
    w = normal(texto).split()
    return {tuple(w[i:i + 5]) for i in range(len(w) - 4)}


def _agencia(f, group):
    if group in AGENCIAS:
        return group
    if f.get("agencia_metadata") in AGENCIAS:
        return f["agencia_metadata"]
    # Solo señales de firma/atribución editorial, no una mención casual en el cuerpo.
    texto = str(f.get("texto", ""))[:700]
    m = re.search(r"(?im)(?:^|\n)\s*(?:(?:por|by|agencia|agencies)\s+)?(EFE|Europa Press|Reuters|AFP|Associated Press|AP)\s*(?:[.·,:—–-]|$)", texto)
    if m:
        return ORIGEN.get(m.group(1).lower())
    medio = normal(f.get("origen_agencia", ""))
    return ORIGEN.get(medio)


def clusters(fuentes, grupo_de):
    """Agrupa por dominio, URL normalizada, firma de agencia y texto casi copiado.

    Es una cota operativa; no prueba que dos fuentes restantes sean independientes en sentido periodístico.
    """
    padres = list(range(len(fuentes)))
    ds = [grupo_de(f.get("url", "")) for f in fuentes]
    urls = [canonica(f.get("url", "")) for f in fuentes]
    wire = [_agencia(f, d) for f, d in zip(fuentes, ds)]
    sh = [_shingles(f.get("texto", "")) for f in fuentes]

    def find(i):
        while padres[i] != i:
            i = padres[i]
        return i

    for i in range(len(fuentes)):
        for j in range(i):
            same = (bool(ds[i]) and ds[i] == ds[j]) or (bool(urls[i]) and urls[i] == urls[j]) or (bool(wire[i]) and wire[i] == wire[j])
            if not same and min(len(sh[i]), len(sh[j])) >= 30:
                same = len(sh[i] & sh[j]) / min(len(sh[i]), len(sh[j])) >= .65
            if same:
                padres[find(i)] = find(j)
    return [[i for i in range(len(fuentes)) if find(i) == j] for j in sorted({find(i) for i in range(len(fuentes))})]


def _evidencia_literal(frase, texto):
    w = normal(frase)
    return 4 <= len(w.split()) <= 25 and w in normal(texto)


def agencia_verificada(f, grupo):
    """Una atribución del modelo sola no acredita una agencia."""
    if grupo in AGENCIAS:
        return grupo
    if f.get("agencia_metadata") in AGENCIAS:
        return f["agencia_metadata"]
    agencia = _agencia(f, grupo)
    if not agencia:
        return None
    texto = normal(str(f.get("texto", "")))
    return agencia if any(re.search(r"\b" + re.escape(alias) + r"\b", texto) for alias, dom in ORIGEN.items() if dom == agencia) else None


# Política de fuentes (Jose, 16/12/2026, confirmada el 21/12): la prensa es confidencial. Las agencias y
# los medios no se nombran en el cuerpo, así que la cobertura de agencia o de portada se acepta sin exigir
# su nombre en el texto. Sigue sin contar como independencia. Con False vuelve la atribución expresa de la V2.
PRENSA_CONFIDENCIAL = True


def corroboracion(fuentes, grupo_de, minimo=2, permite_agencia=False, cuerpo=""):
    """Distingue orígenes independientes de la cobertura (verificada) de una misma agencia."""
    grupos = clusters(fuentes, grupo_de)
    if len(grupos) >= minimo:
        return "independiente", "", []
    if not permite_agencia:
        return "", "", []
    for cluster in grupos:
        fs = [fuentes[i] for i in cluster]
        dominios = {grupo_de(f["url"]) for f in fs} - {None}
        if len(dominios) < minimo:
            continue
        agencias = {agencia_verificada(f, grupo_de(f["url"])) for f in fs} - {None}
        if len(agencias) != 1:
            continue
        agencia = next(iter(agencias))
        if not PRENSA_CONFIDENCIAL and not any(re.search(r"\b" + re.escape(alias) + r"\b", normal(cuerpo)) for alias, dom in ORIGEN.items() if dom == agencia):
            continue
        return "agencia_atribuida", agencia, [canonica(f["url"]) for f in fs]
    return "", "", []


# Una portada válida indica relevancia, no fiabilidad ni independencia.
PORTADAS_ADMITIDAS = {"okdiario.com": "https://okdiario.com/", "larazon.es": "https://www.larazon.es/", "elmundo.es": "https://www.elmundo.es/"}
SENSIBLE_UNICA = re.compile(r"\b(presunt[oa]s?|denunci[ae]\w*|acus\w*|imput\w*|fiscal[ií]a|juez|juzgado|tribunal|investigaci[oó]n judicial|corrupci[oó]n|fraude|delito[s]?|terroris\w*|eta|proetarr\w*|agresi\w*|violaci[oó]n|asesin\w*|homicidi\w*|muert[oa]s?|herid[oa]s?|detenid\w*|polic[ií]a|acusation|alleg\w*|prosecut\w*|court|murder|terroris\w*|death[s]?|injur\w*|attack[s]?|medical|health advice|war crimes|diagn[oó]stic\w*|tratamient\w*|enfermedad\w*|trastorn\w*|pacient\w*|hospital\w*|cl[ií]nic\w*|medicamento\w*|inmunodeficienci\w*|f[aá]rmac\w*|cirug[ií]a|estudio m[eé]dico|se estar[ií]a|fuentes an[oó]nimas|intervenci[oó]n militar)\b", re.I)

def portada_valida(f, grupo_de):
    p = f.get("portada")
    dom = grupo_de(f.get("url", ""))
    return bool(isinstance(p, dict) and dom in PORTADAS_ADMITIDAS and p.get("url") == PORTADAS_ADMITIDAS[dom]
                and type(p.get("posicion")) is int and 1 <= p["posicion"] <= 24
                and f.get("publicada_verificada") is True)

def portada_ordinaria(titulo, texto="", seccion=""):
    return not (necesita_primaria(titulo, texto, seccion) or SENSIBLE_UNICA.search(f"{titulo} {texto}"))

def evaluar_verificacion(d, fuentes, respuesta, grupo_de, fuertes, minimo=2):
    """Segundo lector: verifica estructura, extractos literales y grupos. No autoriza revisión humana."""
    if not isinstance(respuesta, dict) or not isinstance(respuesta.get("problemas"), list) or not isinstance(respuesta.get("fuentes"), list):
        raise ValueError("verificación incompleta")
    registros = respuesta["fuentes"]
    if len(registros) != len(fuentes) or any(not isinstance(r, dict) or type(r.get("id")) is not int for r in registros):
        raise ValueError("la verificación no declara cada fuente")
    if {r["id"] for r in registros} != set(range(1, len(fuentes) + 1)):
        raise ValueError("identificadores de fuente incompletos/duplicados")
    problemas = [str(x) for x in respuesta["problemas"] if str(x).strip()]
    usadas, hechos, pruebas = [], [], []
    for r in sorted(registros, key=lambda x: x["id"]):
        f = fuentes[r["id"] - 1]
        rol = r.get("rol")
        if rol not in {"hecho", "contexto", "irrelevante", "medio-propio"}:
            raise ValueError("rol de fuente inválido")
        if rol in {"irrelevante", "medio-propio"} or f.get("medio_propio"):
            continue
        if not _evidencia_literal(r.get("evidencia", ""), f.get("texto", "")):
            problemas.append(f"fuente {r['id']}: extracto probatorio no localizado")
            continue
        if not grupo_de(f.get("url", "")):
            problemas.append(f"fuente {r['id']}: dominio no admitido")
            continue
        usada = {**f, "rol_editorial": rol}
        if r.get("agencia") in ORIGEN:
            usada["origen_agencia"] = r["agencia"]
        usadas.append(usada)
        pruebas.append({"url": f["url"], "rol": rol, "evidencia": str(r["evidencia"])[:180]})
        if rol == "hecho":
            hechos.append(usada)
    grupos = clusters(hechos, grupo_de)
    texto = str(d.get("cuerpo", ""))
    # El bloque Claves no puede ser la única supuesta aportación propia.
    desarrollo = re.split(r"(?im)^##\s*(?:claves|key points)\s*$", texto)[0]
    aporte = respuesta.get("aporte") or {}
    cita = normal(aporte.get("fragmento", "")) if isinstance(aporte, dict) else ""
    if not isinstance(aporte, dict) or aporte.get("tipo") not in {"comparacion", "cronologia", "contexto", "consecuencias", "datos", "explicacion"} or len(cita.split()) < 6 or cita not in normal(desarrollo):
        problemas.append("no hay aporte editorial concreto localizado fuera del resumen Claves")
    sensible = riesgo(d.get("titulo", ""), str(d.get("entradilla", "")) + " " + texto)
    modo, agencia, agencia_urls = corroboracion(hechos, grupo_de, minimo, bool(d.get("actualidad_estricta")) and not sensible, texto)
    portada = None
    if not modo and d.get("actualidad_estricta") and portada_ordinaria(d.get("titulo",""), str(d.get("entradilla",""))+" "+texto, d.get("seccion","")):
        for f in hechos:
            nombre = normal(f.get("medio", ""))
            if portada_valida(f, grupo_de) and portada_ordinaria(f.get("titulo",""), "", d.get("seccion","")) and nombre and (PRENSA_CONFIDENCIAL or nombre in normal(texto)):
                # Si hay otras fuentes de hecho, deben estar igualmente verificadas; nunca
                # confundir las dos versiones no independientes con independencia.
                portada = f
                modo = "portada_atribuida"
                break
    if not modo:
        problemas.append(f"faltan dos medios independientes o dos versiones concordantes de agencia identificada y atribuida; grupos: {len(grupos)}")
    primarias = [f["url"] for f in hechos if es_primaria(f["url"], fuertes)]
    if (sensible or necesita_primaria(d.get("titulo", ""), d.get("entradilla", ""), d.get("seccion", ""))) and not primarias:
        problemas.append("falta documento primario para el hecho oficial o sensible")
    return {"problemas": problemas, "usadas": usadas, "grupos": len(grupos), "primarias": primarias,
            "aporte": aporte, "pruebas": pruebas, "revision_humana": sensible, "modo_corroboracion": modo, "agencia": agencia, "agencia_urls": agencia_urls, "portada_url": canonica(portada["url"]) if portada else None}
