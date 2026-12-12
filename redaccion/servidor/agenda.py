#!/usr/bin/env python3
"""«Qué será noticia»: mantiene content/es/agenda.yaml con las citas ya convocadas de los próximos 14 días.

Una vez al día (lo llama redactor.py --titulares en su primera ejecución desde las 7:00; también se puede
lanzar a mano). Con la búsqueda web de la API de Claude busca citas con fecha cerrada: sesiones
parlamentarias, Consejos, datos oficiales (INE, BCE, Eurostat), cumbres, elecciones, juicios, partidos
y estrenos importantes. Cada cita necesita una fuente legible que confirme la fecha; si la fuente no
se puede leer o no menciona el día, la cita se descarta. Las citas pasadas se borran y las que ya estaban
se conservan (la API solo añade o corrige).

Uso: python3 redaccion/servidor/agenda.py [--prueba] [--forzar]
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redactor as R  # noqa: E402
from curiosidades import claude_con_busqueda  # noqa: E402

AGENDA = R.RAIZ / "content" / "es" / "agenda.yaml"
DIAS = 14
SECCIONES = ["espana", "internacional", "economia", "sociedad", "ciencia-salud", "tecnologia", "cultura", "deportes"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
CABECERA = """# «Qué será noticia»: citas ya convocadas de los próximos días (página /que-sera-noticia/ y módulo de portada).
# La mantiene redaccion/servidor/agenda.py una vez al día; también se puede editar a mano.
# Cada evento: fecha (AAAA-MM-DD), hora (HH:MM, opcional, hora de Madrid), titulo, contexto (texto propio,
# 40-90 palabras: qué pasa y por qué importa), seccion (slug de config/site.yaml), lugar (opcional),
# etiquetas (para enlazar noticias previas) y fuente (medio + url que confirma la fecha).
"""


def cargar() -> dict:
    if not AGENDA.exists():
        return {"actualizado": "", "eventos": []}
    return yaml.safe_load(AGENDA.read_text(encoding="utf-8")) or {"eventos": []}


def toca(datos: dict, ahora: datetime) -> bool:
    """Una vez al día, desde las 7:00."""
    if ahora.hour < 7:
        return False
    try:
        return datetime.fromisoformat(str(datos.get("actualizado"))).date() < ahora.date()
    except ValueError:
        return True


MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]


def _menciona_fecha(texto: str, f: date) -> bool:
    """La fuente tiene que decir el día: «14 de diciembre», «14/12», «2026-12-14», «December 14» o «14 December»."""
    t = re.sub(r"\s+", " ", texto.lower())
    formas = [f"{f.day} de {MESES[f.month - 1]}", f"{f.day}/{f.month}/", f"{f.day:02d}/{f.month:02d}/", f.isoformat(),
              f"{MONTHS[f.month - 1]} {f.day}", f"{f.day} {MONTHS[f.month - 1]}"]
    return any(re.search(r"(?<![\d\w])" + re.escape(x) + r"(?!\d)", t) for x in formas)


def buscar(ahora: datetime, ya: list[dict]) -> list[dict]:
    hasta = ahora.date() + timedelta(days=DIAS)
    conocidas = "\n".join(f"- {e['fecha']}: {e['titulo']}" for e in ya) or "- (ninguna)"
    sistema = ("Eres el editor de agenda de NewTimes.news, un periódico español. Reúnes las citas ya convocadas "
               "que serán noticia. Respondes solo con JSON válido.")
    usuario = f"""Hoy es {ahora:%d/%m/%Y}. Busca en la web entre 8 y 12 citas con fecha ya fijada entre mañana y el {hasta:%d/%m/%Y}
que vayan a ser noticia en España: sesiones del Congreso o el Senado, Consejo de Ministros con asuntos anunciados,
publicaciones de datos oficiales (INE, paro, IPC, PIB, BCE, Eurostat), cumbres internacionales, elecciones en otros países,
juicios relevantes, huelgas convocadas, grandes partidos y competiciones, estrenos y premios culturales, lanzamientos científicos.
Reparte las secciones: {", ".join(SECCIONES)}. Prioriza lo que más interesa a un lector español.
Ya están en la agenda (no las repitas salvo para corregir su fecha u hora):
{conocidas}

Para cada cita: la fecha exacta, la hora si se conoce (hora peninsular española), y una fuente que hayas abierto y que diga esa fecha
(organismo oficial, agencia o medio de referencia). Nada de rumores ni de fechas «previstas» sin confirmar.
El contexto es texto propio de 40 a 90 palabras: qué pasará y por qué importa, sin opinión y sin copiar frases de la fuente.
Responde solo con este JSON:
{{"eventos": [{{"fecha": "AAAA-MM-DD", "hora": "HH:MM o vacío", "titulo": "frase informativa de 50 a 100 caracteres",
"contexto": "...", "seccion": "una de las secciones", "lugar": "ciudad o sede, o vacío", "etiquetas": ["2 a 4 temas"],
"fuente": {{"medio": "nombre", "url": "https://..."}}}}]}}"""
    datos = R.extraer_json(claude_con_busqueda(sistema, usuario, 10000))
    return datos.get("eventos") or []


def validar(e: dict, hoy: date) -> str:
    try:
        f = date.fromisoformat(str(e.get("fecha")))
    except ValueError:
        return "fecha no válida"
    if not (hoy <= f <= hoy + timedelta(days=DIAS)):
        return "fuera de plazo"
    if e.get("seccion") not in SECCIONES:
        return "sección no válida"
    if not (30 <= len(str(e.get("titulo", ""))) <= 120):
        return "titular de longitud no válida"
    if not (30 <= len(str(e.get("contexto", "")).split()) <= 110):
        return "contexto de longitud no válida"
    hora = str(e.get("hora") or "")
    if hora and not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", hora):
        e["hora"] = ""
    url = str((e.get("fuente") or {}).get("url", ""))
    if not url.startswith("https://"):
        return "fuente sin https"
    try:
        texto = R.texto_pagina(url)
    except Exception as ex:  # noqa: BLE001
        return f"fuente ilegible ({ex})"
    if not _menciona_fecha(texto or "", f):
        return "la fuente no menciona la fecha"
    return ""


def _clave(t: str) -> set:
    return set(re.findall(r"\w{5,}", t.lower()))


def fusionar(viejos: list[dict], nuevos: list[dict]) -> list[dict]:
    salida = list(viejos)
    for n in nuevos:
        igual = next((v for v in salida if v["fecha"] == n["fecha"]
                      and len(_clave(v["titulo"]) & _clave(n["titulo"])) >= 3), None)
        if igual:
            continue
        salida.append(n)
    return sorted(salida, key=lambda e: (str(e["fecha"]), str(e.get("hora") or "99:99")))


def actualizar(prueba: bool = False, forzar: bool = False) -> bool:
    ahora = datetime.now(R.TZ)
    datos = cargar()
    if not (forzar or toca(datos, ahora)):
        return False
    hoy = ahora.date()
    vigentes = [e for e in datos.get("eventos") or [] if str(e.get("fecha", "")) >= hoy.isoformat()]
    try:
        candidatos = buscar(ahora, vigentes)
    except (R.Reintentar, R.ErrorAPI, ValueError) as ex:
        R.log(f"agenda: fallo de la API: {ex}")
        return False
    buenos = []
    for e in candidatos:
        motivo = validar(e, hoy)
        if motivo:
            R.log(f"agenda: descartada «{e.get('titulo', '')[:60]}»: {motivo}")
            continue
        buenos.append({k: e.get(k) for k in ("fecha", "hora", "titulo", "contexto", "seccion", "lugar", "etiquetas", "fuente") if e.get(k)})
    eventos = fusionar(vigentes, buenos)
    salida = {"actualizado": ahora.isoformat(timespec="minutes"), "eventos": eventos}
    AGENDA.write_text(CABECERA + yaml.safe_dump(salida, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    R.log(f"agenda: {len(buenos)} citas nuevas, {len(eventos)} en total")
    if not prueba:
        R._publicar([], [str(AGENDA.relative_to(R.RAIZ))], f"Agenda {ahora:%Y-%m-%d}: {len(eventos)} citas")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prueba", action="store_true", help="no hace commit ni push")
    ap.add_argument("--forzar", action="store_true", help="aunque ya se haya actualizado hoy")
    a = ap.parse_args()
    actualizar(a.prueba, a.forzar)
    R.informar_gasto()


if __name__ == "__main__":
    main()
