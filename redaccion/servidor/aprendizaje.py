"""Aprendizaje de la redacción: los agentes aprenden de sus propios errores, sin instrucciones manuales.

Cada vez que el redactor descarta una noticia (verificación, cifras sin fuente, medios nombrados, pocas fuentes...)
o publica una, lo anota aquí con la edición, la sección y el agente. Con ese registro:

  - lecciones_redactor(): antes de escribir, cada agente recibe las lecciones de los errores recientes de su
    sección (qué ha fallado y ejemplos concretos del verificador), para no repetirlos.
  - lecciones_jefe(): al elegir temas, el jefe de redacción ve qué secciones pierden temas por no reunir fuentes
    suficientes y se le pide elegir allí solo hechos con cobertura amplia.
  - documentar(): deja el resumen en docs/aprendizaje.md, que se sube al repositorio con cada publicación.
    Así el aprendizaje queda documentado y cualquiera puede revisarlo.

Las lecciones caducan solas: solo cuentan los últimos VENTANA_DIAS días. Si un error deja de repetirse,
su lección desaparece. Sin red ni API: el registro vive en .estado/ (no se sube) y el resumen en docs/.
"""
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
TZ = ZoneInfo("Europe/Madrid")
ESTADO = RAIZ / ".estado"
DOC = RAIZ / "docs/aprendizaje.md"
VENTANA_DIAS = 14
MIN_REPETICIONES = 2   # un error aislado no es una lección; dos en la ventana, sí

# Categoría -> (patrón del motivo de descarte, a quién enseña, lección ES, lección EN)
CATEGORIAS = {
    "cifras": (r"cifras que no están en las fuentes",
               "redactor",
               "Has publicado cifras que no estaban en las fuentes. Copia cada número exactamente como aparece en ellas "
               "(sin redondear, sin convertir unidades, sin sumar ni restar). Si quieres dar un cálculo propio, "
               "muestra la operación con los números de las fuentes.",
               "You used figures that were not in the sources. Copy every number exactly as it appears (no rounding, "
               "no unit conversion, no adding or subtracting). For your own calculation, show the operation with the source numbers."),
    "verificacion": (r"la verificación encontró datos sin sostén",
                     "redactor",
                     "El verificador ha encontrado datos sin sostén en las fuentes. Antes de escribir cada nombre, cargo, "
                     "fecha o cita, comprueba que está literalmente en una fuente; si no lo está, omítelo.",
                     "The fact-checker found unsupported facts. Before writing any name, title, date or quote, check it is "
                     "literally in a source; if not, leave it out."),
    "medios": (r"nombra medios",
               "redactor",
               "Has nombrado medios de comunicación en el titular o la entradilla. Las fuentes de prensa son "
               "confidenciales: atribuye a personas u organismos oficiales, nunca a un medio.",
               "You named media outlets in the headline or standfirst. Press sources are confidential: attribute to "
               "people or official bodies, never to an outlet."),
    "corto": (r"texto demasiado corto|sin titular",
              "redactor",
              "Tus textos se han quedado cortos. Llega a 450 palabras con contexto verificado de las fuentes "
              "(antecedentes, reacciones, qué viene ahora) y el apartado de Claves.",
              "Your stories were too short. Reach 450 words with verified context from the sources (background, "
              "reactions, what comes next) and the Key points section."),
    "json": (r"error al redactar|no dio un resultado válido",
             "redactor",
             "Algunas respuestas no eran JSON válido. Responde solo con el objeto JSON pedido, sin texto antes ni después.",
             "Some answers were not valid JSON. Answer only with the requested JSON object, nothing before or after."),
    "pocas_fuentes": (r"menos de \d+ medios|ninguna fuente admitida",
                      "jefe",
                      "pierde temas por no reunir 3 medios distintos: elige allí solo hechos que ya cubran 3 o más medios de la lista.",
                      "loses stories for lack of 3 different outlets: pick only events already covered by 3 or more outlets."),
    "sin_texto": (r"sin texto suficiente",
                  "jefe",
                  "pierde temas porque las fuentes no se pueden leer (muro de pago o bloqueo): prefiere piezas de medios abiertos.",
                  "loses stories because sources cannot be read (paywall or block): prefer open outlets."),
    "agente": (r"el agente descarta el tema",
               "jefe",
               "tiene temas que el propio redactor descarta por falta de datos: elige hechos concretos y confirmados.",
               "has stories its own reporter drops for lack of facts: pick concrete, confirmed events."),
}


# Patrones de nombres de medios (los pone redactor.py al importar). El repositorio es público y la prensa es
# confidencial: docs/aprendizaje.md nunca lleva nombres de medios ni dominios de prensa.
PATRONES_MEDIOS: list = []
_DOMINIO = re.compile(r"(?i)\b(?:https?://)?(?:[\w-]+\.)+(?:com|es|net|org|co\.uk|uk|fr|de|it|info|news|tv|cat|eus|gal|mx|ar|cl|co|pe)\b(?:/\S*)?")


def anonimizar(texto: str) -> str:
    """Quita nombres de medios y dominios web de un texto que va a un archivo público."""
    import oficiales  # noqa: PLC0415  (mismo directorio)

    def dominio(m):
        return m.group(0) if oficiales.oficial("https://" + m.group(0).split("://")[-1]) else "[medio]"
    texto = _DOMINIO.sub(dominio, texto or "")
    for patron in PATRONES_MEDIOS:
        texto = patron.sub("[medio]", texto)
    return texto


def categoria(motivo: str) -> str:
    for clave, (patron, *_resto) in CATEGORIAS.items():
        if re.search(patron, motivo or "", re.I):
            return clave
    return "otro"


def _ruta(edicion: str) -> Path:
    return ESTADO / f"aprendizaje-{edicion}.jsonl"


def registrar(edicion: str, seccion: str, agente: str, motivo: str, resultado: str = "descarte") -> None:
    """Anota un descarte (o una publicación, con resultado='publicada'). Nunca falla: aprender no debe parar la redacción."""
    fila = {"t": datetime.now(TZ).replace(microsecond=0).isoformat(), "seccion": seccion or "", "agente": agente or "",
            "resultado": resultado, "categoria": categoria(motivo) if resultado == "descarte" else "",
            "motivo": (motivo or "")[:700]}
    try:
        ESTADO.mkdir(parents=True, exist_ok=True)
        with _ruta(edicion).open("a", encoding="utf-8") as f:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    except OSError:
        pass


def cargar(edicion: str, dias: int = VENTANA_DIAS) -> list[dict]:
    limite = datetime.now(TZ) - timedelta(days=dias)
    filas = []
    try:
        lineas = _ruta(edicion).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for linea in lineas:
        try:
            fila = json.loads(linea)
            if datetime.fromisoformat(fila["t"]) >= limite:
                filas.append(fila)
        except (ValueError, KeyError, TypeError):
            continue
    return filas


def _ejemplos_verificacion(filas: list[dict], maximo: int = 3) -> list[str]:
    """Fallos concretos más recientes del verificador (el texto tras «sin sostén:»)."""
    out = []
    for f in reversed(filas):
        if f.get("categoria") != "verificacion":
            continue
        detalle = f["motivo"].split(":", 1)[-1].strip()
        for p in detalle.split(";"):
            p = p.strip()
            if p and p not in out:
                out.append(p[:220])
            if len(out) >= maximo:
                return out
    return out


def lecciones_redactor(edicion: str, seccion: str, filas: list[dict] | None = None) -> str:
    """Bloque de lecciones para el prompt del agente de una sección ('' si no hay nada que aprender)."""
    filas = [f for f in (filas if filas is not None else cargar(edicion)) if f.get("seccion") == seccion]
    cuenta = Counter(f["categoria"] for f in filas if f.get("resultado") == "descarte")
    lineas = []
    for clave, n in cuenta.most_common():
        if clave not in CATEGORIAS or CATEGORIAS[clave][1] != "redactor" or n < MIN_REPETICIONES:
            continue
        texto = CATEGORIAS[clave][3 if edicion == "en" else 2]
        lineas.append(f"- ({n}×) {texto}")
        if clave == "verificacion":
            for e in _ejemplos_verificacion(filas):
                lineas.append(f"    · {'Example' if edicion == 'en' else 'Ejemplo'}: {e}")
    if not lineas:
        return ""
    cab = (f"LESSONS FROM YOUR RECENT MISTAKES (last {VENTANA_DIAS} days, learned automatically; do not repeat them):"
           if edicion == "en" else
           f"LECCIONES DE TUS ERRORES RECIENTES (últimos {VENTANA_DIAS} días, aprendidas automáticamente; no los repitas):")
    return cab + "\n" + "\n".join(lineas)


def lecciones_jefe(edicion: str, filas: list[dict] | None = None) -> str:
    """Bloque para el jefe de redacción: secciones que pierden temas por un mismo motivo."""
    filas = filas if filas is not None else cargar(edicion)
    cuenta = Counter((f["seccion"], f["categoria"]) for f in filas if f.get("resultado") == "descarte")
    lineas = []
    for (sec, clave), n in cuenta.most_common():
        if clave not in CATEGORIAS or CATEGORIAS[clave][1] != "jefe" or n < MIN_REPETICIONES or not sec:
            continue
        lineas.append(f"- {sec} ({n}×) {CATEGORIAS[clave][3 if edicion == 'en' else 2]}")
    if not lineas:
        return ""
    cab = ("LESSONS FROM RECENT DROPPED STORIES (learned automatically):" if edicion == "en" else
           "LECCIONES DE LOS TEMAS DESCARTADOS RECIENTEMENTE (aprendidas automáticamente):")
    return cab + "\n" + "\n".join(lineas[:8])


def documentar(ediciones=("es", "en")) -> Path:
    """Escribe docs/aprendizaje.md con el balance y las lecciones vigentes de cada edición."""
    ahora = datetime.now(TZ)
    partes = [
        "# Aprendizaje de la redacción",
        "",
        f"Generado automáticamente por `redaccion/servidor/aprendizaje.py` el {ahora:%d/%m/%Y %H:%M}. "
        f"Ventana: últimos {VENTANA_DIAS} días. Una lección se activa cuando el mismo error se repite "
        f"{MIN_REPETICIONES} veces o más en una sección, y desaparece sola cuando deja de repetirse.",
    ]
    for ed in ediciones:
        filas = cargar(ed)
        if not filas:
            continue
        pub = Counter(f["seccion"] for f in filas if f.get("resultado") == "publicada")
        desc = defaultdict(Counter)
        for f in filas:
            if f.get("resultado") == "descarte":
                desc[f["seccion"]][f["categoria"]] += 1
        partes += ["", f"## Edición {ed.upper()}", "", "| Sección | Publicadas | Descartadas | Motivo más frecuente |",
                   "|---|---|---|---|"]
        for sec in sorted(set(pub) | set(desc)):
            total = sum(desc[sec].values())
            top = desc[sec].most_common(1)
            partes.append(f"| {sec or '—'} | {pub.get(sec, 0)} | {total} | "
                          f"{f'{top[0][0]} ({top[0][1]})' if top else '—'} |")
        jefe = lecciones_jefe(ed, filas)
        if jefe:
            partes += ["", "### Jefe de redacción", "", jefe.split("\n", 1)[1]]
        for sec in sorted(desc):
            lec = lecciones_redactor(ed, sec, filas)
            if lec:
                partes += ["", f"### Redactor de {sec}", "", lec.split("\n", 1)[1]]
    DOC.parent.mkdir(parents=True, exist_ok=True)
    DOC.write_text(anonimizar("\n".join(partes)) + "\n", encoding="utf-8")
    return DOC
