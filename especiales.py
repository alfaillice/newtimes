"""Páginas de servicio de NewTimes.news (edición española): Lotería de Navidad y «Qué será noticia».

Son páginas con texto propio y datos útiles, no listas de titulares, así que se indexan y van al sitemap.
- /loteria-de-navidad/: comprobador de décimos con la tabla oficial de premios (config/loteria_navidad.yaml).
  El navegador lee /loteria-de-navidad/resultados.json; el día del sorteo el servidor lo actualiza
  cada 5 minutos con redaccion/servidor/loteria.py (ver deploy/actualizar.sh).
- /que-sera-noticia/: agenda de citas convocadas (content/es/agenda.yaml), que mantiene
  redaccion/servidor/agenda.py una vez al día.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent
LOTERIA = RAIZ / "config" / "loteria_navidad.yaml"
AGENDA = RAIZ / "content" / "es" / "agenda.yaml"

TABLA_LOTERIA = [
    ("Primer premio (el Gordo)", "1", "primero"),
    ("Segundo premio", "1", "segundo"),
    ("Tercer premio", "1", "tercero"),
    ("Cuartos premios", "2", "cuarto"),
    ("Quintos premios", "8", "quinto"),
    ("Pedrea", "1.794", "pedrea"),
    ("Aproximaciones del primero (anterior y posterior)", "2", "aprox_primero"),
    ("Aproximaciones del segundo", "2", "aprox_segundo"),
    ("Aproximaciones del tercero", "2", "aprox_tercero"),
    ("Centenas del primero, segundo, tercero y cuartos", "495", "centena"),
    ("Dos últimas cifras del primero, segundo y tercero", "2.997", "dos_cifras"),
    ("Reintegro (última cifra del Gordo)", "9.999", "reintegro"),
]


def euros(v) -> str:
    v = float(v or 0)
    entero = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return (entero[:-3] if entero.endswith(",00") else entero) + " €"


def _cinco(n) -> str:
    s = re.sub(r"\D", "", str(n or ""))
    return s.zfill(5) if 0 < len(s) <= 5 else ""


def cargar_loteria() -> dict | None:
    if not LOTERIA.exists():
        return None
    datos = yaml.safe_load(LOTERIA.read_text(encoding="utf-8")) or {}
    r = datos.get("resultados") or {}
    datos["resultados"] = {
        "actualizado": r.get("actualizado") or "",
        "completo": bool(r.get("completo")),
        "primero": _cinco(r.get("primero")), "segundo": _cinco(r.get("segundo")), "tercero": _cinco(r.get("tercero")),
        "cuartos": [x for x in map(_cinco, r.get("cuartos") or []) if x],
        "quintos": [x for x in map(_cinco, r.get("quintos") or []) if x],
        "pedrea": sorted({x for x in map(_cinco, r.get("pedrea") or []) if x}),
    }
    return datos


def json_loteria(datos: dict) -> str:
    claves = ("anio", "fecha", "hora_inicio", "precio_decimo", "exento_por_decimo", "gravamen", "premios_decimo", "resultados")
    return json.dumps({k: datos[k] for k in claves if k in datos}, ensure_ascii=False, separators=(",", ":"))


def _sin_tildes(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def noticias_loteria(articulos: list, n: int = 8) -> list:
    return [a for a in articulos if "loteria de navidad" in _sin_tildes(a.titulo + " " + " ".join(a.etiquetas))][:n]


def estado_loteria(datos: dict | None, ahora: datetime) -> dict | None:
    """Aviso para la portada y el menú: del 1 de diciembre al 31, con el día del sorteo destacado."""
    if not datos:
        return None
    sorteo = date.fromisoformat(str(datos["fecha"]))
    hoy = ahora.date()
    if not (sorteo - timedelta(days=21) <= hoy <= sorteo + timedelta(days=9)):
        return None
    r = datos["resultados"]
    if r["primero"]:
        texto = f"El Gordo de {datos['anio']} es el {r['primero']}. Comprueba tu décimo"
    elif hoy == sorteo:
        texto = "Sorteo de hoy: comprueba tu décimo en directo"
    else:
        faltan = (sorteo - hoy).days
        texto = f"Faltan {faltan} {'día' if faltan == 1 else 'días'} para el sorteo. Guarda tus números y te avisamos del premio"
    return {"texto": texto, "url": "/loteria-de-navidad/", "dia_sorteo": hoy == sorteo}


def construir_loteria(c, base_ctx: dict, articulos: list) -> None:
    datos = cargar_loteria()
    if not datos:
        return
    (c.salida / "loteria-de-navidad").mkdir(parents=True, exist_ok=True)
    (c.salida / "loteria-de-navidad" / "resultados.json").write_text(json_loteria(datos), encoding="utf-8")
    fecha_sorteo = date.fromisoformat(str(datos["fecha"]))
    actualizado = date.fromtimestamp(LOTERIA.stat().st_mtime)
    if datos["resultados"]["actualizado"]:
        actualizado = datetime.fromisoformat(datos["resultados"]["actualizado"]).date()
    ld = {
        "@context": "https://schema.org", "@type": "WebPage",
        "name": f"Comprobar la Lotería de Navidad {datos['anio']}",
        "url": c.cfg["url"] + "/loteria-de-navidad/", "inLanguage": "es-ES",
        "about": {"@type": "Event", "name": f"Sorteo Extraordinario de Navidad {datos['anio']}",
                  "startDate": f"{datos['fecha']}T{datos.get('hora_inicio', '09:00')}:00+01:00",
                  "eventAttendanceMode": "https://schema.org/MixedEventAttendanceMode",
                  "location": {"@type": "Place", "name": "Teatro Real", "address": "Madrid, España"},
                  "organizer": {"@type": "Organization", "name": "Loterías y Apuestas del Estado",
                                "url": "https://www.loteriasyapuestas.es/"}},
        "publisher": {"@type": "NewsMediaOrganization", "name": "NewTimes.news", "url": c.cfg["url"]},
    }
    c.escribir("/loteria-de-navidad/", c.render("es/loteria.html", **base_ctx, L=datos, P=datos["premios_decimo"],
                                                R=datos["resultados"], hay_resultados=bool(datos["resultados"]["primero"]),
                                                tabla=TABLA_LOTERIA, euros=euros, fecha_sorteo=fecha_sorteo,
                                                fecha_caducidad=date.fromisoformat(str(datos["caducidad"])),
                                                relacionadas=noticias_loteria(articulos), actualizado=actualizado, ld=ld),
               prioridad="0.9", lastmod=datetime.combine(actualizado, datetime.min.time()))


# ------------------------------------------------------------------ Sección Loterías

def cargar_loterias() -> dict:
    ruta = RAIZ / "config" / "loterias.yaml"
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    for j in datos.get("selae") or []:
        j["dias"] = {str(k): v for k, v in (j.get("dias") or {}).items()}
    return datos


def construir_loterias(c) -> None:
    """Deja los huecos de /loterias/once.json y selae.json: los rellenan once.py y selae.py (redaccion/servidor) tras cada construcción."""
    (c.salida / "loterias").mkdir(parents=True, exist_ok=True)
    (c.salida / "loterias" / "once.json").write_text('{"juegos":[]}', encoding="utf-8")
    (c.salida / "loterias" / "selae.json").write_text('{"juegos":[]}', encoding="utf-8")


# ------------------------------------------------------------------ Qué será noticia

def cargar_agenda(hoy: date, dias: int = 14) -> tuple[list, str]:
    """Eventos de hoy en adelante (hasta `dias`), ordenados por fecha y hora."""
    if not AGENDA.exists():
        return [], ""
    datos = yaml.safe_load(AGENDA.read_text(encoding="utf-8")) or {}
    eventos = []
    for e in datos.get("eventos") or []:
        try:
            f = date.fromisoformat(str(e["fecha"]))
        except (KeyError, ValueError):
            continue
        if not (hoy <= f <= hoy + timedelta(days=dias)) or not e.get("titulo") or not e.get("contexto"):
            continue
        eventos.append({**e, "fecha": f, "hora": str(e.get("hora") or "").strip()})
    eventos.sort(key=lambda e: (e["fecha"], e["hora"] or "99:99"))
    return eventos, str(datos.get("actualizado") or "")


def _palabras(t: str) -> set:
    return {w for w in re.findall(r"[a-z0-9ñ]{5,}", _sin_tildes(t))}


def _relacionadas(e: dict, articulos: list, n: int = 2) -> list:
    etiquetas = {_sin_tildes(x) for x in e.get("etiquetas") or []}
    clave = _palabras(e["titulo"])
    puntuadas = []
    for a in articulos[:600]:
        p = 3 * len(etiquetas & {_sin_tildes(x) for x in a.etiquetas}) + len(clave & _palabras(a.titulo))
        if p >= 3:
            puntuadas.append((p, a))
    puntuadas.sort(key=lambda x: (-x[0], -x[1].fecha.timestamp()))
    return [a for _, a in puntuadas[:n]]


def preparar_agenda(c, ed: dict, articulos: list) -> tuple[list, str]:
    hoy = c.ahora.date()
    eventos, actualizado = cargar_agenda(hoy)
    secciones = {s["slug"]: s for s in ed["secciones"]}
    for e in eventos:
        s = secciones.get(e.get("seccion")) or {"nombre": "Actualidad", "color": "#14284B"}
        e["seccion_nombre"], e["color"] = s["nombre"], s["color"]
        e["relacionadas"] = _relacionadas(e, articulos)
    return eventos, actualizado


def construir_agenda(c, base_ctx: dict, ed: dict, articulos: list) -> list:
    eventos, actualizado = preparar_agenda(c, ed, articulos)
    dias: dict = {}
    for e in eventos:
        dias.setdefault(e["fecha"], []).append(e)
    act = None
    if actualizado:
        try:
            act = datetime.fromisoformat(actualizado)
        except ValueError:
            act = None
    hoy = c.ahora.date()
    c.escribir("/que-sera-noticia/", c.render("es/agenda.html", **base_ctx, dias=list(dias.items()), hoy=hoy,
                                              manana=hoy + timedelta(days=1), actualizado=act),
               sitemap=bool(eventos), prioridad="0.8", lastmod=act)
    return eventos
